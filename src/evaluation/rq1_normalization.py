"""RQ1: risultati di EVALUATION20 normalizzati rispetto ad A0 (richiesta del relatore, 19 novembre).

Il relatore ha chiesto di presentare i risultati con un riferimento comune e gli altri come multipli,
per mostrare il vantaggio. Qui il riferimento e' A0 DELLO STESSO MODELLO: cosi' non si confrontano
provider diversi (i token non sono confrontabili tra provider, i punteggi dipendono dal modello).

E' un'analisi POST HOC di dati gia' congelati: nessuna chiamata a modelli, nessuna modifica di
record, regole o soglie, nessuna lettura della ground truth (non apre Market.zip, query.csv ne'
record.csv). Scrive solo un report create-only.

Per ogni modello e variante riporta, SEMPRE insieme:
  * il valore assoluto (punteggio medio, token medi, secondi medi) e il numero di run (n);
  * il rapporto rispetto ad A0 (multiplo) e la differenza rispetto ad A0;
  * un intervallo bootstrap al 95% (ricampionamento degli INCIDENTI, seme fisso).
Il rapporto non e' definito se la media di A0 e' zero: in quel caso resta il valore assoluto.
Un rapporto con riferimento basso ingigantisce le differenze piccole: va letto con l'intervallo.

Popolazione: le run con punteggio ufficiale congelato (stato "complete", quindi con conteggio dei
token completo). Le run con errore del modello, mai riprovate, restano fuori da punteggi, token e
tempi: l'n di ogni cella e' riportato accanto al valore.

Regola fissata prima di leggere i numeri: se le medie dei punteggi non riproducono la tabella gia'
riportata (stessa regola della stratificazione), il comando si ferma e nessun numero e' usabile.
Il confronto di token e tempo con le percentuali della relazione del 9 novembre e' INFORMATIVO:
si riportano tutte le definizioni provate (media/mediana, end_to_end/duration) e quale coincide.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

from evaluation.rq1_coverage_stratification import (
    MODELS, PROTOCOL, REPORTED, TOLERANCE, VARIANTS, ScoringError, _file_sha, load_plan,
    load_scoring_report, plan_path, result_paths, score_runs,
)
from evaluation.rq2_a_offline_scoring import write_report_create_only, write_text_create_only

# Come e' organizzato il file:
#   1. calcolo  -> medie, mediane, bootstrap e controllo che i numeri riproducano la tabella gia' riportata
#   2. uscita   -> testo per il terminale e tabelle Markdown per la tesi
#   3. main     -> la riga di comando (python -m evaluation.rq1_normalization ...)
# Il piano delle run, le regole di punteggio e la tabella "gia' riportata" arrivano da
# rq1_coverage_stratification (stessi dati e stesse regole). Da rq2_a_offline_scoring arrivano le
# funzioni che scrivono i file in modalita' create-only: se il file esiste gia', non lo sovrascrivono.

# Versione del formato del report: render_markdown rifiuta i file con un'altra versione.
VERSION = "rq1_normalization_v1"
# Variante di riferimento: ogni rapporto e' "rispetto ad A0" (dello stesso modello).
BASE = "A0"
# Seme e numero di ricampionamenti del bootstrap. Sono fissi: rieseguendo il comando
# si ottengono sempre gli stessi intervalli (risultato riproducibile).
SEED = 20261119
DRAWS = 10000
# Le quattro misure che si analizzano per ogni run: punteggio, token totali e due definizioni di tempo.
MEASURES = ("score", "total_tokens", "end_to_end_seconds", "duration_seconds")
# Le due definizioni di tempo: dall'inizio alla fine (end_to_end) oppure solo la durata della run.
TIME_KEYS = ("end_to_end_seconds", "duration_seconds")
# Relazione del 9 novembre (consolidamento, sez. 3.1): A1_8R -> A1_8R_Planning,
# (variazione % dei token, variazione % del tempo) per modello.
REPORTED_EFFICIENCY = {"sonnet": (-27.9, -22.1), "haiku": (17.0, 15.2), "gemini": (-27.8, -17.2)}
# Limiti dell'analisi: finiscono nel report e quindi nella tesi (cosi' non si possono "dimenticare").
LIMITS = (
    "Analisi post hoc di dati congelati; una esecuzione per cella (variabilita' tra esecuzioni non misurata).",
    "Il riferimento e' A0 dello stesso modello: nessun confronto tra modelli o provider.",
    "Il rapporto con un A0 basso ingigantisce le differenze piccole; leggerlo con l'intervallo.",
    "Intervalli bootstrap sugli incidenti, non corretti per confronti multipli.",
    "Le medie di cella sono sugli incidenti con punteggio: Gemini ha 5 run senza punteggio "
    "(errori del modello mai riprovati), quindi n diverso da 20 in alcune celle.",
)


# ------------------------------------------------------------------ calcolo
# Qui non c'e' nessuna chiamata a modelli: si leggono solo risultati gia' congelati e si fanno conti.

def _mean(values: list[float]) -> float | None:
    """Media aritmetica; None se la lista e' vuota (cosi' non si divide per zero)."""
    return sum(values) / len(values) if values else None


def _median(values: list[float]) -> float | None:
    """Mediana: il valore al centro della lista ordinata (con lunghezza pari, la media dei due centrali)."""
    if not values:
        return None
    s = sorted(values)
    mid = len(s) // 2
    return s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2


def _quantile(sorted_values: list[float], q: float) -> float:
    """Quantile q (tra 0 e 1) di una lista GIA' ORDINATA, con interpolazione tra i due valori vicini.

    Serve per gli estremi dell'intervallo al 95%: q=0,025 (estremo basso) e q=0,975 (estremo alto).
    """
    # posizione (anche con la virgola) del quantile nella lista
    pos = q * (len(sorted_values) - 1)
    # indici dei due valori tra cui cade la posizione
    low = int(pos)
    high = min(low + 1, len(sorted_values) - 1)
    # si parte dal valore basso e si avanza verso quello alto in proporzione alla parte decimale
    return sorted_values[low] + (sorted_values[high] - sorted_values[low]) * (pos - low)


def cell_values(rows: list[dict], key: str) -> dict:
    """{(modello, variante): {incidente: valore}}, solo run con punteggio; una run per cella e incidente."""
    out: dict = {}
    for row in rows:
        # le run senza punteggio (errore del modello) restano fuori da tutte le misure
        if row["score"] is None or row.get(key) is None:
            continue
        cell = out.setdefault((row["model"], row["variant"]), {})
        # una cella (modello+variante) deve avere UNA sola run per incidente: se ce ne sono due,
        # i dati sono incoerenti e ci si ferma invece di mediare in silenzio
        if row["case_id"] in cell:
            raise ScoringError("Piu' di una run per cella e incidente: " + str(row["run_id"]))
        cell[row["case_id"]] = float(row[key])
    return out


def summarize(values: dict) -> dict:
    """Per modello e variante: n, media, mediana, rapporto e differenza rispetto ad A0 (sulle medie)."""
    out: dict = {}
    for model in MODELS:
        # media di A0 dello STESSO modello: e' il denominatore dei rapporti
        base_mean = _mean(list(values.get((model, BASE), {}).values()))
        out[model] = {}
        for variant in VARIANTS:
            vals = list(values.get((model, variant), {}).values())
            mean = _mean(vals)
            out[model][variant] = {
                "n": len(vals), "mean": mean, "median": _median(vals),
                # rapporto = media variante / media A0; non definito (None) se A0 manca o vale zero
                "ratio_vs_A0": (mean / base_mean) if (mean is not None and base_mean) else None,
                # differenza = media variante - media A0
                "difference_vs_A0": None if (mean is None or base_mean is None) else mean - base_mean,
            }
    return out


def make_samples(cases: list[str], seed: int = SEED, draws: int = DRAWS) -> list[list[str]]:
    """Ricampionamenti degli incidenti con seme fisso (gli stessi per ogni misura)."""
    # Idea del bootstrap: si "rifa'" lo studio molte volte pescando gli incidenti A CASO CON REINSERIMENTO
    # (uno stesso incidente puo' uscire piu' volte, un altro mai). La variazione dei risultati tra un
    # ricampionamento e l'altro dice quanto e' stabile la media. Usare gli STESSI ricampionamenti per tutte
    # le misure e tutte le varianti rende gli intervalli confrontabili.
    rng = random.Random(seed)
    n = len(cases)
    return [[cases[rng.randrange(n)] for _ in range(n)] for _ in range(draws)]


def bootstrap(values: dict, samples: list[list[str]]) -> dict:
    """Intervalli al 95% di rapporto e differenza rispetto ad A0, per modello e variante.

    In ogni ricampionamento la media di cella e' calcolata sugli incidenti estratti che hanno
    un punteggio in quella cella. I ricampionamenti con A0 a zero non danno un rapporto e si contano.
    """
    out: dict = {}
    for model in MODELS:
        base = values.get((model, BASE), {})
        out[model] = {}
        for variant in VARIANTS:
            # A0 confrontato con se stesso non ha senso: nessun intervallo per il riferimento
            if variant == BASE:
                continue
            cell = values.get((model, variant), {})
            ratios, diffs, undefined = [], [], 0
            for sample in samples:
                # valori di A0 e della variante per gli incidenti estratti
                # (un incidente estratto due volte conta due volte)
                b = [base[c] for c in sample if c in base]
                v = [cell[c] for c in sample if c in cell]
                if not b or not v:
                    undefined += 1
                    continue
                b_mean, v_mean = sum(b) / len(b), sum(v) / len(v)
                diffs.append(v_mean - b_mean)
                # il rapporto esiste solo se la media di A0 e' positiva; altrimenti si conta come "non definito"
                if b_mean > 0:
                    ratios.append(v_mean / b_mean)
                else:
                    undefined += 1
            # Si ordinano i risultati dei ricampionamenti e si prendono il 2,5% e il 97,5%:
            # in mezzo resta il 95% dei casi, cioe' l'intervallo al 95%.
            ratios.sort()
            diffs.sort()
            out[model][variant] = {
                "ratio_ci95": [_quantile(ratios, 0.025), _quantile(ratios, 0.975)] if ratios else None,
                "difference_ci95": [_quantile(diffs, 0.025), _quantile(diffs, 0.975)] if diffs else None,
                "draws_ratio_defined": len(ratios), "draws_total": len(samples),
                "draws_ratio_undefined": undefined,
            }
    return out


def attach_metrics(data_dir: Path, rows: list[dict]) -> list[dict]:
    """Aggiunge token e tempi, letti dai risultati congelati, alle sole run con punteggio."""
    enriched = []
    for row in rows:
        # si lavora su una copia: le righe originali non vengono modificate
        item = dict(row)
        if row["score"] is not None:
            # il file del risultato di questa run (il secondo valore restituito non serve qui)
            output, _ = result_paths(data_dir, row["run_id"])
            if not output.is_file():
                raise ScoringError("Risultato mancante: " + row["run_id"])
            metrics = json.loads(output.read_text(encoding="utf-8")).get("metrics")
            # senza il conteggio token completo il totale sarebbe sottostimato: meglio fermarsi
            if not isinstance(metrics, dict) or metrics.get("token_usage_complete") is not True:
                raise ScoringError("Metriche mancanti o conteggio token incompleto: " + row["run_id"])
            for key in ("total_tokens",) + TIME_KEYS:
                value = metrics.get(key)
                # solo numeri non negativi; type() (e non isinstance) esclude anche True/False
                if type(value) not in (int, float) or value < 0:
                    raise ScoringError(f"Metrica {key} non valida: {row['run_id']}")
                item[key] = value
        enriched.append(item)
    return enriched


def reproduction(rows: list[dict], reported: dict) -> dict:
    """Le medie ricalcolate coincidono con la tabella gia' riportata (stessa regola della stratificazione)?"""
    cells, ok = {}, True
    # per ogni cella della tabella gia' riportata: n_rep = numero di run, mean_rep = punteggio medio
    for (model, variant), (n_rep, mean_rep) in reported.items():
        scored = [r["score"] for r in rows
                  if r["model"] == model and r["variant"] == variant and r["score"] is not None]
        mean = _mean(scored)
        # "coincide" = stesso numero di run e media uguale entro la tolleranza (la tabella ha 4 decimali)
        match = len(scored) == n_rep and mean is not None and abs(mean - mean_rep) <= TOLERANCE
        # basta UNA cella diversa perche' tutto il controllo risulti non superato
        ok = ok and match
        cells[f"{model}|{variant}"] = {"n": len(scored), "n_reported": n_rep, "mean": mean,
                                       "mean_reported": mean_rep, "match": match}
    return {"all_match": ok, "cells": cells}


def efficiency_check(summaries: dict) -> dict:
    """Variazione % A1_8R -> A1_8R_Planning con ogni definizione provata, contro la relazione."""
    # La relazione del 9 novembre non dice come erano stati calcolati token e tempo (media o mediana?
    # tempo end-to-end o durata?). Qui si provano tutte e quattro le combinazioni e si vede quale coincide:
    # e' un controllo INFORMATIVO, non blocca l'analisi.
    result = {}
    for time_key in TIME_KEYS:
        for stat in ("mean", "median"):
            tok, tim = summaries["total_tokens"], summaries[time_key]
            cells, tok_ok, tim_ok = {}, True, True
            for model, (rep_tok, rep_tim) in REPORTED_EFFICIENCY.items():
                # a_* = valore con A1_8R (prima), b_* = valore con A1_8R_Planning (dopo)
                a_t, b_t = tok[model]["A1_8R"][stat], tok[model]["A1_8R_Planning"][stat]
                a_s, b_s = tim[model]["A1_8R"][stat], tim[model]["A1_8R_Planning"][stat]
                # variazione percentuale = (dopo / prima - 1) * 100
                pct_tok = None if not a_t or b_t is None else (b_t / a_t - 1) * 100
                pct_tim = None if not a_s or b_s is None else (b_s / a_s - 1) * 100
                # la relazione riporta un decimale: si confronta il valore arrotondato a un decimale
                m_tok = pct_tok is not None and round(pct_tok, 1) == rep_tok
                m_tim = pct_tim is not None and round(pct_tim, 1) == rep_tim
                tok_ok, tim_ok = tok_ok and m_tok, tim_ok and m_tim
                cells[model] = {"tokens_pct": pct_tok, "tokens_pct_reported": rep_tok, "tokens_match": m_tok,
                                "time_pct": pct_tim, "time_pct_reported": rep_tim, "time_match": m_tim}
            result[f"{stat}|{time_key}"] = {"tokens_all_match": tok_ok, "time_all_match": tim_ok, "cells": cells}
    return result


def run_normalization(data_dir: Path, expected_runs: int = 300, expected_cases: int = 20,
                      reported: dict | None = REPORTED, draws: int = DRAWS, seed: int = SEED) -> dict:
    """Esegue tutta l'analisi e restituisce il report (un dizionario che poi viene scritto in JSON).

    Passi: 1) legge piano e punteggi congelati; 2) controlla che le medie dei punteggi riproducano la
    tabella gia' riportata, altrimenti si ferma con ScoringError; 3) aggiunge token e tempi a ogni run;
    4) per ogni misura calcola medie, rapporti rispetto ad A0 e intervalli bootstrap.
    I parametri hanno i valori della campagna EVALUATION20 (300 run, 20 incidenti);
    reported=None salta il controllo del punto 2 ed e' pensato solo per i test.
    """
    data_dir = Path(data_dir)
    # 1) piano delle run e punteggi ufficiali gia' congelati (nessuna ground truth, nessun modello)
    plan = load_plan(data_dir, expected_runs, expected_cases)
    scoring = load_scoring_report(data_dir, plan)
    rows, hash_mismatches = score_runs(data_dir, plan, scoring)
    # 2) regola fissata PRIMA di guardare i numeri: se le medie ricalcolate non coincidono con quelle gia'
    #    riportate, qualcosa non torna e nessun numero di questa analisi e' affidabile
    if reported is not None:
        check = reproduction(rows, reported)
        if not check["all_match"]:
            bad = [k for k, v in check["cells"].items() if not v["match"]]
            raise ScoringError("Le medie dei punteggi non riproducono la tabella gia' riportata "
                               "(celle: " + ", ".join(bad) + "): nessun numero e' usabile")
    else:
        check = {"all_match": None, "note": "controllo saltato (solo test)"}
    # 3) token e tempi, letti dai file dei risultati
    rows = attach_metrics(data_dir, rows)
    # 4) lista degli incidenti, ricampionamenti (uguali per tutte le misure) e calcolo misura per misura
    cases = sorted({r["case_id"] for r in rows})
    samples = make_samples(cases, seed, draws)
    summaries, intervals = {}, {}
    for name in MEASURES:
        values = cell_values(rows, name)
        summaries[name] = summarize(values)
        intervals[name] = bootstrap(values, samples)
    # Il report contiene anche cio' che serve a verificarlo: hash del piano, controllo di riproduzione,
    # parametri del bootstrap e limiti dell'analisi.
    return {
        "version": VERSION, "protocol": PROTOCOL, "base": BASE, "provider_calls": 0,
        "ground_truth_accessed": False,
        "population": "run con punteggio ufficiale congelato (stato complete, token completi)",
        "plan_sha256": _file_sha(plan_path(data_dir)),
        "source_result_hash_mismatches": hash_mismatches,
        "runs_total": len(rows), "runs_scored": sum(r["score"] is not None for r in rows),
        "runs_not_scored": sum(r["score"] is None for r in rows),
        "cases": len(cases),
        "reproduction_of_reported_means": check,
        "summaries": summaries, "intervals": intervals,
        "efficiency_vs_report_of_9_nov": efficiency_check(summaries),
        "bootstrap": {"unit": "incidente", "seed": seed, "draws": draws, "confidence": 0.95},
        "limits": list(LIMITS),
    }


# ------------------------------------------------------------------ uscita
# Questa parte non calcola nulla di nuovo: trasforma il report in testo (terminale) o in tabelle Markdown.

def _it(value: float | None, digits: int, sign: bool = False) -> str:
    """Numero scritto all'italiana (virgola decimale); "n.d." se manca. Con sign=True mostra sempre +/-."""
    if value is None:
        return "n.d."
    text = f"{value:+.{digits}f}" if sign else f"{value:.{digits}f}"
    return text.replace(".", ",")


def _table(report: dict, name: str, label: str, digits: int) -> list[str]:
    """Righe di testo di una tabella per il terminale: per ogni modello e variante la media, n e rapporto
    rispetto ad A0; sotto, gli intervalli al 95% del rapporto. `name` e' la misura (es. "score")."""
    lines = [label, "  " + f"{'':8s}" + "".join(f"{v:>28s}" for v in VARIANTS)]
    for model in MODELS:
        cells = []
        for variant in VARIANTS:
            s = report["summaries"][name][model][variant]
            # A0 e' il riferimento: al posto del rapporto si scrive "rif."
            if variant == BASE:
                ratio = "rif."
            else:
                ratio = "n.d." if s["ratio_vs_A0"] is None else _it(s["ratio_vs_A0"], 2) + "x"
            cells.append(f"{_it(s['mean'], digits)} (n={s['n']}) {ratio}")
        lines.append("  " + f"{model:8s}" + "".join(f"{c:>28s}" for c in cells))
    lines.append("  intervalli 95% del rapporto rispetto ad A0:")
    for model in MODELS:
        parts = []
        # VARIANTS[1:] = tutte le varianti tranne la prima (A0), che non ha intervallo
        for variant in VARIANTS[1:]:
            ci = report["intervals"][name][model][variant]["ratio_ci95"]
            parts.append(f"{variant}: " + ("n.d." if ci is None else f"[{_it(ci[0], 2)}; {_it(ci[1], 2)}]"))
        lines.append(f"    {model:8s} " + "  ".join(parts))
    return lines


def format_report(report: dict) -> str:
    """Il report in forma di testo leggibile (e' quello che `main` stampa a schermo)."""
    rep = report["reproduction_of_reported_means"]
    lines = [f"Riproduzione delle 15 medie gia' riportate: {'OK' if rep['all_match'] else rep['all_match']}",
             f"Run: {report['runs_total']}  con punteggio: {report['runs_scored']}  "
             f"senza: {report['runs_not_scored']}  incidenti: {report['cases']}  "
             f"discordanze hash risultati sorgente: {report['source_result_hash_mismatches']}",
             f"Riferimento: {report['base']} dello stesso modello. Bootstrap: {report['bootstrap']['draws']} "
             f"ricampionamenti degli incidenti, seme {report['bootstrap']['seed']}.", ""]
    lines += _table(report, "score", "PUNTEGGIO medio (rapporto rispetto ad A0)", 3) + [""]
    lines += _table(report, "total_tokens", "TOKEN totali medi per run (rapporto rispetto ad A0)", 0) + [""]
    lines += _table(report, "end_to_end_seconds", "TEMPO end-to-end medio, secondi (rapporto rispetto ad A0)", 1) + [""]
    lines.append("Confronto con la relazione del 9 novembre (A1_8R -> A1_8R_Planning), variazione %:")
    for key, entry in report["efficiency_vs_report_of_9_nov"].items():
        lines.append(f"  definizione {key}: token {'coincidono' if entry['tokens_all_match'] else 'NON coincidono'}, "
                     f"tempo {'coincide' if entry['time_all_match'] else 'NON coincide'}")
        for model, c in entry["cells"].items():
            lines.append(f"     {model:7s} token {_it(c['tokens_pct'], 1, True)}% (relazione {_it(c['tokens_pct_reported'], 1, True)}%)  "
                         f"tempo {_it(c['time_pct'], 1, True)}% (relazione {_it(c['time_pct_reported'], 1, True)}%)")
    lines += ["", "Limiti:"] + ["  - " + text for text in report["limits"]]
    return "\n".join(lines)


# Le tabelle Markdown per la tesi. Ogni voce: (misura nel report, titolo, cifre decimali, unita' della differenza).
TABLE_SPECS = (
    ("score", "Punteggio medio (scala 0-1)", 3, "punti"),
    ("total_tokens", "Token totali medi per run", 0, "token"),
    ("end_to_end_seconds", "Tempo end-to-end medio per run", 1, "secondi"),
)


def _bounds(pair, digits: int, sign: bool = False) -> str:
    """Intervallo scritto come "[minimo; massimo]" all'italiana; "n.d." se non c'e'."""
    if pair is None:
        return "n.d."
    return f"[{_it(pair[0], digits, sign)}; {_it(pair[1], digits, sign)}]"


def render_markdown(report: dict) -> str:
    """Tabelle per la tesi, generate dal report congelato: nessun numero ricopiato a mano.

    Ogni riga affianca il valore ORIGINALE (media assoluta, n) a quello normalizzato rispetto ad A0
    dello stesso modello. Rifiuta un report che non ha riprodotto le medie gia' riportate.
    """
    # due controlli di sicurezza: deve essere un report di questo tipo, e deve aver superato la riproduzione
    if report.get("version") != VERSION or report.get("base") != BASE:
        raise ScoringError("Il file non e' un report di normalizzazione rq1_normalization_v1 con base A0")
    if report["reproduction_of_reported_means"].get("all_match") is not True:
        raise ScoringError("Il report non ha riprodotto le medie gia' riportate: nessuna tabella")
    boot = report["bootstrap"]
    lines = [f"Fonte: report `{VERSION}`, protocollo `{report['protocol']}`. "
             f"Riferimento: A0 dello stesso modello. Run con punteggio: {report['runs_scored']} su "
             f"{report['runs_total']} ({report['cases']} incidenti). Intervalli al "
             f"{int(boot['confidence'] * 100)}% per ricampionamento degli incidenti "
             f"({boot['draws']} estrazioni, seme {boot['seed']}), non corretti per confronti multipli.", ""]
    # tabelle 1-3: punteggio, token, tempo; una riga per ogni modello e variante
    for number, (name, label, digits, unit) in enumerate(TABLE_SPECS, start=1):
        lines += [f"**Tabella {number}. {label}**", "",
                  f"| Modello | Variante | n | Media | x A0 | Differenza da A0 ({unit}) | "
                  f"IC95% della differenza | IC95% di x A0 | IC della differenza esclude 0 |",
                  "|---|---|---:|---:|---:|---:|---|---|---|"]
        for model in MODELS:
            for variant in VARIANTS:
                s = report["summaries"][name][model][variant]
                if variant == BASE:
                    lines.append(f"| {model} | {variant} | {s['n']} | {_it(s['mean'], digits)} "
                                 f"| rif. | rif. | n.a. | n.a. | n.a. |")
                    continue
                iv = report["intervals"][name][model][variant]
                diff_ci = iv["difference_ci95"]
                # "si'" se l'intero intervallo sta sopra zero o sotto zero (lo zero e' escluso):
                # e' un'indicazione che la differenza rispetto ad A0 non sia solo effetto del caso
                excludes = "n.d." if diff_ci is None else ("si'" if diff_ci[0] > 0 or diff_ci[1] < 0 else "no")
                ratio = "n.d." if s["ratio_vs_A0"] is None else _it(s["ratio_vs_A0"], 2)
                lines.append(
                    f"| {model} | {variant} | {s['n']} | {_it(s['mean'], digits)} | {ratio} "
                    f"| {_it(s['difference_vs_A0'], digits, True)} | {_bounds(diff_ci, digits, True)} "
                    f"| {_bounds(iv['ratio_ci95'], 2)} | {excludes} |")
        lines.append("")
    # nota sotto le tabelle: quanti ricampionamenti non hanno un rapporto (A0 a zero) per la variante A1
    undefined = {m: report["intervals"]["score"][m]["A1"]["draws_ratio_undefined"] for m in MODELS}
    lines += ["Nota sul punteggio: nei ricampionamenti in cui la media di A0 e' zero il rapporto non e' "
              "definito e quei ricampionamenti sono esclusi dall'intervallo del rapporto "
              "(per A1: " + ", ".join(f"{m} {undefined[m]} su {boot['draws']}" for m in MODELS) + "). "
              "Il rapporto con A0 basso ingigantisce le differenze piccole: l'intervallo della differenza "
              "e' il riferimento piu' stabile.", ""]
    # tabella 4: confronto con la relazione del 9 novembre, usando la definizione "media + tempo end-to-end"
    entry = report["efficiency_vs_report_of_9_nov"]["mean|end_to_end_seconds"]
    lines += ["**Tabella 4. Variazione A1_8R -> A1_8R_Planning: ricalcolo e relazione del 9 novembre "
              "(media, tempo end-to-end)**", "",
              "| Modello | Token ricalcolati | Token relazione | Tempo ricalcolato | Tempo relazione |",
              "|---|---:|---:|---:|---:|"]
    for model in ("sonnet", "haiku", "gemini"):
        c = entry["cells"][model]
        lines.append(f"| {model} | {_it(c['tokens_pct'], 1, True)}% | {_it(c['tokens_pct_reported'], 1, True)}% "
                     f"| {_it(c['time_pct'], 1, True)}% | {_it(c['time_pct_reported'], 1, True)}% |")
    lines.append("")
    return "\n".join(lines)


def main(argv=None) -> int:
    """Riga di comando. Due modi d'uso:
    1) --data-dir e --out: esegue l'analisi, stampa il testo e scrive il report JSON (create-only);
    2) --tables-from e --md-out: legge un report gia' scritto e ne ricava le tabelle Markdown, senza ricalcolare.
    Ritorna 0 se tutto va bene, 2 se si ferma con "STOP" (dati non coerenti o file gia' esistente).
    """
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--tables-from", type=Path,
                        help="report gia' scritto: ne ricava le tabelle Markdown, senza ricalcolare")
    parser.add_argument("--md-out", type=Path, help="file Markdown (create-only) per --tables-from")
    args = parser.parse_args(argv)
    # modo 2: solo tabelle Markdown da un report gia' esistente
    if args.tables_from is not None:
        try:
            if args.md_out is None:
                parser.error("--tables-from richiede --md-out")
            text = render_markdown(json.loads(args.tables_from.read_text(encoding="utf-8")))
            args.md_out.parent.mkdir(parents=True, exist_ok=True)
            write_text_create_only(text, args.md_out)
        except (ScoringError, FileExistsError, OSError, ValueError, KeyError) as exc:
            print("STOP: " + str(exc), file=sys.stderr)
            return 2
        print(text)
        print(f"\nTabelle scritte (create-only): {args.md_out}")
        return 0
    # modo 1: analisi completa
    if args.data_dir is None or args.out is None:
        parser.error("servono --data-dir e --out (oppure --tables-from e --md-out)")
    try:
        report = run_normalization(args.data_dir)
        text = format_report(report)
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
