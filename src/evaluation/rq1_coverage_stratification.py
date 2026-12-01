"""RQ1 esplorativo: l'effetto delle otto regole, per copertura della classe del guasto.

Domanda unica: nelle 295 run congelate di EVALUATION20, il vantaggio di A1_8R su A1
(e di A1 su A0) si concentra negli incidenti la cui classe e' coperta dalle otto
regole? E' un'analisi POST HOC di dati gia' congelati: nessuna chiamata a modelli,
nessuna modifica di record, regole o soglie; scrive solo un report create-only.

Due comandi:
  strata      legge i punteggi ufficiali GIA' CONGELATI di EVALUATION20 (scoring su
              raw_response, hash verificati), verifica di riprodurre la tabella gia'
              riportata (medie per modello e variante), poi divide i 20 incidenti in
              coperti / non coperti / misti. Non ri-punteggia: nessuno scorer da installare.
  separation  controlla, in forma aggregata (nessun case_id), che le quattro classi
              tenute fuori (RQ2) non compaiano nei gruppi development, evaluation
              e mixed_quarantine dello split.

ACCEDONO alla ground truth (query.csv e record.csv di Market.zip): vanno eseguiti
in un processo separato dall'inferenza e MAI importati da agente, tool o prompt.

Limiti dichiarati (anche nel report):
  * la classe di un incidente e' quella della riga di record.csv piu' le etichette
    note trovate in scoring_points; un guasto aggiuntivo di classe sconosciuta in un
    incidente multiguasto senza motivo nei punti di punteggio non e' visibile;
  * strati piccoli, una esecuzione per cella: confronti descrittivi, nessun intervallo;
  * la stratificazione e' decisa dopo aver visto i risultati complessivi.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from evaluation.ood_class_inventory import TARGETS, _normalized
from evaluation.rq2_a_offline_scoring import (
    OFFICIAL_COMMIT, OFFICIAL_EVALUATE_SHA256, QUERY_COLUMNS, RECORD_COLUMNS,
    ScoringError, _read_member, write_report_create_only,
)
from evaluation.v2_case_window_audit import (
    MANIFEST_COLUMNS, SPLIT_COLUMNS, _read_csv,
)
from harness.rule_batch import RULE_SPECS

# Come e' organizzato il file:
#   1. lettura   -> piano delle run, percorsi dei risultati, ground truth da Market.zip
#   2. classi    -> a che classe di guasto appartiene ogni incidente e quindi in quale "strato" cade
#   3. punteggi  -> punteggi ufficiali congelati, controllo che riproducano la tabella gia' riportata, medie e confronti
#   4. comandi   -> run_strata (comando "strata") e run_separation (comando "separation"), poi main
# Molte funzioni di questo modulo sono riusate da rq1_normalization (piano, punteggi, tabella riportata).

# Nome della campagna EVALUATION20: compare nei nomi dei file di piano e di risultati.
PROTOCOL = "openrca_harness_evaluation20_cross_model_v1"
# I tre modelli confrontati: i loro punteggi si leggono sempre separatamente.
MODELS = ("gemini", "sonnet", "haiku")
# Le cinque varianti, nell'ordine usato nelle tabelle. A0 e' il riferimento; qui si confrontano
# A1_8R contro A1 (effetto delle otto regole) e A1 contro A0.
VARIANTS = ("A0", "A1", "A1_8R", "A1_8R_Planning", "A1_PAVE")
COVERED = tuple(spec[4] for spec in RULE_SPECS)   # le otto classi con regola
HELD_OUT = tuple(TARGETS)                         # le quattro classi di RQ2
# Versione del formato dei report scritti da questo modulo.
VERSION = "rq1_coverage_stratification_v1"
# Gli "strati" degli incidenti: "coperta" = la classe di guasto ha una delle otto regole;
# "non_coperta" = non ne ha nessuna; "mista" = un po' e un po' (vedi case_classes).
STRATA = ("coperta", "non_coperta", "mista")

# Tabella gia' riportata (consolidamento, sez. 3.1): (run valutate, score medio).
REPORTED = {
    ("sonnet", "A0"): (20, 0.1165), ("sonnet", "A1"): (20, 0.3960),
    ("sonnet", "A1_8R"): (20, 0.4335), ("sonnet", "A1_8R_Planning"): (20, 0.3665),
    ("sonnet", "A1_PAVE"): (20, 0.5040),
    ("haiku", "A0"): (20, 0.1415), ("haiku", "A1"): (20, 0.2290),
    ("haiku", "A1_8R"): (20, 0.2750), ("haiku", "A1_8R_Planning"): (20, 0.2415),
    ("haiku", "A1_PAVE"): (20, 0.3210),
    ("gemini", "A0"): (19, 0.0789), ("gemini", "A1"): (19, 0.1668),
    ("gemini", "A1_8R"): (18, 0.1156), ("gemini", "A1_8R_Planning"): (20, 0.2205),
    ("gemini", "A1_PAVE"): (19, 0.2147),
}
TOLERANCE = 5.1e-5   # le medie riportate hanno quattro decimali


# ------------------------------------------------------------------ lettura

def _file_sha(path: Path) -> str:
    """SHA-256 del contenuto di un file: e' la sua "impronta digitale", cambia se cambia anche un solo byte."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def plan_path(data_dir: Path) -> Path:
    """Percorso del piano della campagna (l'elenco delle 300 run e dei 20 incidenti)."""
    return Path(data_dir) / "data/protocols/evaluation20" / (PROTOCOL + "_plan_v1.json")


def result_paths(data_dir: Path, run_id: str) -> tuple[Path, Path]:
    """Percorsi del file di risultato di una run e del suo file con l'hash (il "sidecar" .sha256.json)."""
    # il run_id finisce dentro un nome di file: sono ammessi solo lettere, cifre, punto, trattino e underscore,
    # cosi' non puo' contenere barre di cartella e non si esce dalla cartella dei risultati
    if not re.fullmatch(r"[A-Za-z0-9_.\-]+", run_id):
        raise ScoringError("run_id non sicuro")
    folder = Path(data_dir) / "data/results/evaluation20" / PROTOCOL
    return folder / (run_id + ".json"), folder / (run_id + ".sha256.json")


def load_plan(data_dir: Path, expected_runs: int = 300, expected_cases: int = 20) -> dict:
    """Legge il piano della campagna e controlla che sia quello atteso.

    Controlli: numero di run (300) e di incidenti (20), run_id tutti diversi, ogni run riferita
    a un incidente del piano. Se qualcosa non torna ci si ferma con ScoringError.
    """
    path = plan_path(data_dir)
    if not path.is_file():
        raise ScoringError("Piano EVALUATION20 non trovato: " + str(path))
    plan = json.loads(path.read_text(encoding="utf-8"))
    runs, cases = plan.get("runs"), plan.get("cases")
    if (not isinstance(runs, list) or len(runs) != expected_runs
            or not isinstance(cases, list) or len(cases) != expected_cases):
        raise ScoringError("Piano non conforme: run o casi diversi dall'atteso")
    if len({r["run_id"] for r in runs}) != len(runs):
        raise ScoringError("run_id duplicati nel piano")
    case_ids = {c["case_id"] for c in cases}
    if any(r["case_id"] not in case_ids for r in runs):
        raise ScoringError("Run su un caso fuori dal piano")
    return plan


def _row_of(case_id: str) -> tuple[str, int]:
    """Dal case_id (es. "cloudbed-1_q12") ricava l'ambiente ("cloudbed-1") e il numero di riga (12)."""
    match = re.fullmatch(r"(cloudbed-[12])_q(\d+)", case_id)
    if match is None:
        raise ScoringError("case_id malformato: " + case_id)
    return match.group(1), int(match.group(2))


def _archive_rows(zf: ZipFile) -> dict[str, tuple[list[dict], list[dict]]]:
    """Legge da Market.zip, per i due ambienti, query.csv (domande e punti di punteggio) e record.csv
    (il guasto iniettato). La riga i di un file corrisponde alla riga i dell'altro."""
    rows = {}
    for bed in ("cloudbed-1", "cloudbed-2"):
        base = f"Market/{bed}"
        query = _read_member(zf, base + "/query.csv", QUERY_COLUMNS)
        record = _read_member(zf, base + "/record.csv", RECORD_COLUMNS)
        if len(query) != len(record):
            raise ScoringError("query.csv e record.csv di righe diverse: " + bed)
        rows[bed] = (query, record)
    return rows


def load_references(market_zip: Path, cases: list[dict]) -> dict[str, dict]:
    """Ground truth dei casi del piano (riga = numero nel case_id, task verificato)."""
    out: dict[str, dict] = {}
    with ZipFile(Path(market_zip), "r") as zf:
        rows = _archive_rows(zf)
    for case in cases:
        # il numero nel case_id e' la riga da leggere nell'archivio
        bed, idx = _row_of(case["case_id"])
        query, record = rows[bed]
        if not 0 <= idx < len(query):
            raise ScoringError("Riga fuori archivio: " + case["case_id"])
        # controllo di coerenza: il task dell'archivio deve essere quello scritto nel piano
        if query[idx]["task_index"] != case["task_index"]:
            raise ScoringError("Task diverso dal piano: " + case["case_id"])
        out[case["case_id"]] = {
            "task_index": query[idx]["task_index"],
            "scoring_points": query[idx]["scoring_points"],
            "row_reason": record[idx]["reason"].strip(),
        }
    return out


# ------------------------------------------------------------------ classi

def _known() -> dict[str, str]:
    """Le 12 classi note (otto con regola + quattro tenute fuori per RQ2): {nome normalizzato: nome ufficiale}."""
    # "normalizzato" = minuscolo e senza punteggiatura, cosi' le scritture diverse della stessa classe coincidono
    return {_normalized(label): label for label in COVERED + HELD_OUT}


def case_classes(reference: dict) -> dict:
    """Etichette note del caso e strato di copertura (vedi i limiti nel docstring)."""
    known = _known()
    # 1) la classe indicata nella riga di record.csv (se e' una delle classi note)
    row_norm = _normalized(reference["row_reason"])
    found: set[str] = set()
    if row_norm in known:
        found.add(known[row_norm])
    # 2) le classi nominate nei punti di punteggio: serve per i casi con piu' guasti.
    #    Il nome deve comparire come espressione intera, non dentro un'altra parola.
    text = _normalized(reference["scoring_points"])
    for norm, label in known.items():
        if re.search(r"(?<![a-z0-9])" + re.escape(norm) + r"(?![a-z0-9])", text):
            found.add(label)
    covered = {x for x in found if x in COVERED}
    row_unknown = row_norm not in known     # es. classi di rete senza regola
    # Come si sceglie lo strato:
    #   coperta     = c'e' almeno una classe con regola, nessun'altra classe e la classe della riga e' nota
    #   non_coperta = nessuna classe con regola
    #   mista       = tutti gli altri casi (classe con regola piu' una senza regola, o una delle quattro tenute fuori)
    if covered and not (found - covered) and not row_unknown:
        stratum = "coperta"
    elif not covered:
        stratum = "non_coperta"
    else:
        stratum = "mista"
    return {"labels": sorted(found), "row_class_known": not row_unknown,
            "held_out_classes_in_case": sorted(x for x in found if x in HELD_OUT),
            "stratum": stratum}


# ------------------------------------------------------------------ punteggi

def find_scoring_report(data_dir: Path) -> tuple[Path, Path]:
    """Report di scoring ufficiale congelato (su raw_response) e il suo sidecar."""
    name = PROTOCOL + "_official_raw_scoring_v1.json"
    matches = sorted((Path(data_dir) / "data").rglob(name))
    # deve esistere UN SOLO file con questo nome sotto data/: se sono zero o piu' di uno non si sceglie a caso
    if len(matches) != 1:
        raise ScoringError(f"Atteso un solo {name} sotto data/, trovati {len(matches)}")
    report = matches[0]
    return report, report.with_name(name[:-5] + ".sha256.json")


def load_scoring_report(data_dir: Path, plan: dict) -> dict:
    """Legge il report dei punteggi congelati e verifica che sia integro e coerente col piano.

    Si controlla che l'hash coincida con quello del file sidecar (nessuna modifica dopo il congelamento),
    che protocollo, scorer ufficiale e piano siano quelli attesi e che le run siano le stesse del piano.
    """
    path, sidecar = find_scoring_report(data_dir)
    if not sidecar.is_file():
        raise ScoringError("Manca lo sha256 del report di scoring")
    if json.loads(sidecar.read_text(encoding="utf-8")).get("scoring_report_sha256") != _file_sha(path):
        raise ScoringError("Report di scoring alterato (hash diverso)")
    report = json.loads(path.read_text(encoding="utf-8"))
    # i valori che il report deve avere: i punteggi sono calcolati su raw_response (la risposta grezza del modello)
    # con lo scorer ufficiale di OpenRCA, nella versione (commit e hash) fissata
    checks = {
        "protocol": PROTOCOL,
        "prediction_field": "raw_response",
        "official_scorer_commit": OFFICIAL_COMMIT,
        "official_scorer_source_sha256": OFFICIAL_EVALUATE_SHA256,
        "plan_sha256": _file_sha(plan_path(data_dir)),
    }
    for key, expected in checks.items():
        if report.get(key) != expected:
            raise ScoringError(f"Report di scoring: {key} diverso dall'atteso")
    if {r["run_id"] for r in report["runs"]} != {r["run_id"] for r in plan["runs"]}:
        raise ScoringError("Le run del report di scoring non coincidono con il piano")
    return report


def score_runs(data_dir: Path, plan: dict, scoring: dict) -> tuple[list[dict], int]:
    """Punteggi congelati, uno per run del piano. Ritorna anche le discordanze di hash sorgente.

    Una run senza punteggio (errore del modello, mai riprovata) resta fuori dalla media,
    come nella tabella gia' riportata; la discordanza dell'hash del risultato sorgente
    e' solo contata e riportata, perche' i punteggi sono gia' protetti dal loro hash.
    """
    frozen = {r["run_id"]: r for r in scoring["runs"]}
    rows, mismatches = [], 0
    for run in plan["runs"]:
        src = frozen[run["run_id"]]
        # la run del report deve riguardare lo stesso incidente, variante e modello della run del piano
        if (src["case_id"] != run["case_id"] or src["variant"] != run["variant"]
                or src["model_key"] != run["model_key"]):
            raise ScoringError("Run del report incoerente col piano: " + run["run_id"])
        # solo le run "complete" hanno un punteggio ufficiale; le altre (errore del modello) restano senza
        score = src.get("official_raw_score") if src["status"] == "complete" else None
        row = {"run_id": run["run_id"], "case_id": run["case_id"], "model": run["model_key"],
               "variant": run["variant"], "status": "scored" if score is not None else src["status"],
               "score": None if score is None else float(score)}
        if score is not None:
            # il file del risultato sorgente deve avere ancora l'hash registrato: se no si conta (non si blocca)
            output, _ = result_paths(data_dir, run["run_id"])
            if not output.is_file() or _file_sha(output) != src.get("source_result_sha256"):
                mismatches += 1
        rows.append(row)
    return rows, mismatches


def _mean(values: list[float]) -> float | None:
    """Media aritmetica; None se la lista e' vuota."""
    return sum(values) / len(values) if values else None


def reproduction_check(rows: list[dict]) -> dict:
    """Le medie ricalcolate coincidono con la tabella gia' riportata?"""
    cells, ok = {}, True
    # per ognuna delle 15 celle (3 modelli x 5 varianti): stesso numero di run e stessa media entro la tolleranza
    for (model, variant), (n_rep, mean_rep) in REPORTED.items():
        scored = [r["score"] for r in rows
                  if r["model"] == model and r["variant"] == variant and r["score"] is not None]
        mean = _mean(scored)
        match = (len(scored) == n_rep and mean is not None
                 and abs(mean - mean_rep) <= TOLERANCE)
        # basta una cella diversa perche' il controllo complessivo non sia superato
        ok = ok and match
        cells[f"{model}|{variant}"] = {"n": len(scored), "n_reported": n_rep,
                                       "mean": mean, "mean_reported": mean_rep, "match": match}
    return {"all_match": ok, "cells": cells,
            "note": "Se non coincide, i numeri per strato NON sono confrontabili con la tabella gia' riportata."}


def stratum_means(rows: list[dict], strata: dict[str, str]) -> dict:
    """Punteggio medio (e n) per ogni modello, strato e variante. Lo strato "tutti" comprende tutti gli incidenti.

    Le chiavi del risultato hanno la forma "modello|strato|variante", per esempio "sonnet|coperta|A1".
    """
    out = {}
    for model in MODELS:
        for stratum in STRATA + ("tutti",):
            for variant in VARIANTS:
                vals = [r["score"] for r in rows
                        if r["model"] == model and r["variant"] == variant
                        and r["score"] is not None
                        and (stratum == "tutti" or strata[r["case_id"]] == stratum)]
                out[f"{model}|{stratum}|{variant}"] = {"n": len(vals), "mean": _mean(vals)}
    return out


def paired(rows: list[dict], strata: dict[str, str], base: str, other: str) -> dict:
    """other - base, appaiato per incidente; solo le coppie con entrambe le run valutate."""
    # "appaiato" = si confronta lo STESSO incidente con le due varianti, poi si fa la media delle differenze
    # punteggio di ogni run valutata, trovato per (modello, incidente, variante)
    by = {(r["model"], r["case_id"], r["variant"]): r["score"] for r in rows
          if r["score"] is not None}
    out, pooled = {}, {s: Counter() for s in STRATA + ("tutti",)}
    for model in MODELS:
        for stratum in STRATA + ("tutti",):
            diffs = []
            for case, st in strata.items():
                if stratum != "tutti" and st != stratum:
                    continue
                a, b = by.get((model, case, base)), by.get((model, case, other))
                # se manca il punteggio di una delle due run, la coppia non si usa
                if a is None or b is None:
                    continue
                diffs.append(b - a)
            # vittorie = la variante "other" fa meglio di "base"; pareggi = stesso punteggio; sconfitte = fa peggio
            wins = sum(d > 0 for d in diffs)
            losses = sum(d < 0 for d in diffs)
            ties = sum(d == 0 for d in diffs)
            pooled[stratum].update(win=wins, tie=ties, loss=losses)
            out[f"{model}|{stratum}"] = {"pairs": len(diffs), "mean_difference": _mean(diffs),
                                         "win": wins, "tie": ties, "loss": losses}
    out["tutti_i_modelli"] = {s: dict(c) for s, c in pooled.items()}
    out["nota"] = ("Il totale su piu' modelli conta lo stesso incidente tre volte: descrittivo, "
                   "non indipendente.")
    return out


def run_strata(data_dir: Path, market_zip: Path,
               expected_runs: int = 300, expected_cases: int = 20) -> dict:
    """Comando "strata": divide i 20 incidenti in coperti / non coperti / misti e confronta le varianti per strato.

    Passi: piano -> ground truth (Market.zip) -> classe e strato di ogni incidente -> punteggi congelati
    -> controllo di riproduzione della tabella gia' riportata -> medie e confronti appaiati per strato.
    Restituisce il report (un dizionario). Accede alla ground truth: va eseguito fuori dall'inferenza.
    """
    plan = load_plan(data_dir, expected_runs, expected_cases)
    references = load_references(market_zip, plan["cases"])
    classes = {c: case_classes(ref) for c, ref in references.items()}
    strata = {c: v["stratum"] for c, v in classes.items()}
    scoring = load_scoring_report(data_dir, plan)
    rows, hash_mismatches = score_runs(data_dir, plan, scoring)
    # incidenti con due o piu' guasti richiesti
    multi = sum(1 for c in plan["cases"] if int(c.get("requested_fault_count", 1)) >= 2)
    return {
        "version": VERSION, "provider_calls": 0,
        "scope": "EVALUATION20, analisi post hoc esplorativa dei dati congelati.",
        "official_scorer_commit": OFFICIAL_COMMIT,
        "official_evaluate_sha256": OFFICIAL_EVALUATE_SHA256,
        "plan_sha256": _file_sha(plan_path(data_dir)),
        "scoring_source": "punteggi ufficiali congelati su raw_response (nessun nuovo scoring)",
        "source_result_hash_mismatches": hash_mismatches,
        "covered_classes": list(COVERED), "held_out_classes": list(HELD_OUT),
        "reproduction_check": reproduction_check(rows),
        "cases_per_stratum": dict(Counter(strata.values())),
        "multi_fault_cases": multi,
        "held_out_classes_found_in_evaluation_cases": sum(
            1 for v in classes.values() if v["held_out_classes_in_case"]),
        "cases_with_unknown_row_class": sum(
            1 for v in classes.values() if not v["row_class_known"]),
        "case_strata": {c: {"stratum": v["stratum"], "labels": v["labels"]}
                        for c, v in sorted(classes.items())},
        "runs_not_scored": dict(Counter(r["status"] for r in rows if r["score"] is None)),
        "means": stratum_means(rows, strata),
        "paired_A1_8R_minus_A1": paired(rows, strata, "A1", "A1_8R"),
        "paired_A1_minus_A0": paired(rows, strata, "A0", "A1"),
        "limits": ["Post hoc: strati decisi dopo aver visto i risultati complessivi.",
                   "Strati piccoli, una esecuzione per cella: nessun intervallo.",
                   "Un guasto aggiuntivo di classe sconosciuta, in un incidente multiguasto senza motivo "
                   "nei punti di punteggio, non e' visibile."],
    }


# ------------------------------------------------------------------ separazione

def run_separation(data_dir: Path, market_zip: Path) -> dict:
    """Quante righe delle quattro classi cadono in ciascun gruppo dello split (solo conteggi)."""
    # Scopo: dimostrare che le quattro classi di RQ2 sono rimaste fuori da RQ1.
    # Si guarda ogni incidente del manifest, si legge la sua classe in record.csv e si contano
    # le righe delle quattro classi in ciascun gruppo dello split (development, evaluation, ...).
    root = Path(data_dir)
    split = _read_csv(root / "data/processed/split_market_v1.csv", SPLIT_COLUMNS)
    manifest = _read_csv(root / "data/processed/benchmark_inputs_market.csv", MANIFEST_COLUMNS)
    if set(split) != set(manifest):
        raise ScoringError("Split e manifest con case_id diversi")
    with ZipFile(Path(market_zip), "r") as zf:
        rows = _archive_rows(zf)
    target = {_normalized(x): x for x in HELD_OUT}
    per_split: dict[str, Counter] = {}
    for case_id, entry in manifest.items():
        bed, idx = _row_of(case_id)
        # controlli di coerenza tra manifest e archivio: stesso ambiente, stesso indice, stesso task e testo
        if entry["cloudbed"] != bed or int(entry["query_index"]) != idx:
            raise ScoringError("Indice o cloudbed incoerenti: " + case_id)
        query, record = rows[bed]
        if not 0 <= idx < len(query):
            raise ScoringError("Riga fuori archivio: " + case_id)
        if (query[idx]["task_index"] != entry["task_index"]
                or query[idx]["instruction"] != entry["instruction"]):
            raise ScoringError("Task o istruzione diversi dall'archivio: " + case_id)
        counter = per_split.setdefault(split[case_id]["split"], Counter())
        counter["cases"] += 1
        # label e' il nome della classe se questo incidente e' di una delle quattro classi, altrimenti None
        label = target.get(_normalized(record[idx]["reason"]))
        if label is not None:
            counter["in_four_classes"] += 1
            counter["class:" + label] += 1
    # righe delle quattro classi fuori dal gruppo "ood_holdout" (quello riservato a RQ2)
    outside = sum(c["in_four_classes"] for s, c in per_split.items() if s != "ood_holdout")
    # RQ1 ha usato solo development ed evaluation: e' li' che le quattro classi non devono stare.
    # La quarantena (finestre sovrapposte all'OOD) puo' contenerle per costruzione.
    in_rq1 = sum(per_split.get(s, Counter())["in_four_classes"]
                 for s in ("development", "evaluation"))
    return {
        "version": VERSION + "_separation", "provider_calls": 0,
        "per_split": {s: dict(c) for s, c in sorted(per_split.items())},
        "four_classes_in_rq1_groups": in_rq1,
        "four_classes_outside_ood_holdout": outside,
        # la separazione "tiene" se nessuna riga delle quattro classi sta nei gruppi usati da RQ1
        "separation_holds": in_rq1 == 0,
        "note": ("Solo la riga di record.csv del caso (non i guasti aggiuntivi dei multiguasto); "
                 "conteggi aggregati, nessun case_id."),
    }


# ------------------------------------------------------------------ uscita

def format_strata(report: dict) -> str:
    """Il report di "strata" in forma di testo leggibile (e' quello che `main` stampa a schermo)."""
    lines = ["Riproduzione della tabella gia' riportata: "
             + ("OK" if report["reproduction_check"]["all_match"] else "NON COINCIDE"),
             f"Casi per strato: {report['cases_per_stratum']}  multiguasto: {report['multi_fault_cases']}",
             f"Run non valutate: {report['runs_not_scored']}  "
             f"discordanze hash risultati sorgente: {report['source_result_hash_mismatches']}",
             f"Casi con una delle 4 classi di RQ2: {report['held_out_classes_found_in_evaluation_cases']}",
             "", "Differenza media A1_8R - A1 (coppie; vittorie/pareggi/sconfitte)"]
    # una riga per ogni strato e modello: n coppie, differenza media e conteggio vittorie/pareggi/sconfitte
    for stratum in STRATA + ("tutti",):
        for model in MODELS:
            p = report["paired_A1_8R_minus_A1"][f"{model}|{stratum}"]
            md = "-" if p["mean_difference"] is None else f"{p['mean_difference']:+.3f}"
            lines.append(f"  {stratum:12s} {model:7s} n={p['pairs']:2d} {md:>7s}  "
                         f"{p['win']}/{p['tie']}/{p['loss']}")
    lines += ["", "Differenza media A1 - A0"]
    for stratum in STRATA + ("tutti",):
        for model in MODELS:
            p = report["paired_A1_minus_A0"][f"{model}|{stratum}"]
            md = "-" if p["mean_difference"] is None else f"{p['mean_difference']:+.3f}"
            lines.append(f"  {stratum:12s} {model:7s} n={p['pairs']:2d} {md:>7s}  "
                         f"{p['win']}/{p['tie']}/{p['loss']}")
    return "\n".join(lines)


def main(argv=None) -> int:
    """Riga di comando con due sotto-comandi: "strata" e "separation" (descritti nel docstring del modulo).

    Entrambi richiedono --data-dir e --out; --market-zip e' facoltativo (di default: Market.zip dentro la cartella dati).
    Ritorna 0 se va bene, 2 se si ferma con "STOP" (dati non coerenti o file di uscita gia' esistente).
    """
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    s1 = sub.add_parser("strata")
    s1.add_argument("--data-dir", required=True, type=Path)
    s1.add_argument("--market-zip", type=Path)
    s1.add_argument("--out", required=True, type=Path)
    s2 = sub.add_parser("separation")
    s2.add_argument("--data-dir", required=True, type=Path)
    s2.add_argument("--market-zip", type=Path)
    s2.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    zip_path = args.market_zip or (args.data_dir / "Market.zip")
    try:
        # il report viene scritto in modalita' create-only: se il file esiste gia', non lo sovrascrive
        if args.cmd == "strata":
            report = run_strata(args.data_dir, zip_path)
            text = format_strata(report)
        else:
            report = run_separation(args.data_dir, zip_path)
            text = json.dumps(report, indent=2, ensure_ascii=False)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        digest = write_report_create_only(report, args.out)
    except (ScoringError, FileExistsError) as exc:
        print("STOP: " + str(exc), file=sys.stderr)
        return 2
    print(text)
    print(f"\nReport scritto (create-only): {args.out}\nSHA-256: {digest}")
    return 0


# eseguito da riga di comando: il valore restituito da main diventa il codice di uscita del programma
if __name__ == "__main__":
    raise SystemExit(main())
