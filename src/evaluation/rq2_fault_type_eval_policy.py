"""RQ2-A: politica congelata che normalizza il tipo di guasto proposto da C e lo valuta OFFLINE.

Politica CANDIDATA congelata. Serve SOLO al processo di valutazione. MAI importarla in agente,
inferenza, prompt, runtime dei tool, costruzione degli stage C/K, discovery o trasporto verso un
provider. Le etichette di riferimento devono essere fornite da un valutatore separato, isolato dalla
ground truth. Il modulo non legge file, non usa la rete, non chiama modelli e non produce mappe
caso->etichetta.

La tassonomia viene dalle quattro scritture ufficiali del "reason" inventariate PRIMA di qualsiasi
inferenza OOD di RQ2. Niente fuzzy matching, equivalenze semantiche soggettive, alias aggiunti a
posteriori ne' uso delle predizioni dei modelli per tarare la politica.
"""
from __future__ import annotations

import re
from collections import Counter

# Come e' organizzato il file:
#   1. costanti       -> le quattro classi ufficiali e gli alias ammessi
#   2. normalizzazione -> da testo libero a classe ufficiale (o None)
#   3. controlli      -> validazione di riferimenti e predizioni
#   4. punteggio      -> conteggi per un arm (modello+harness) e confronto appaiato A1_8R contro A1
# Chi lo usa: rq2_a_offline_scoring (valutazione di C).

# Versione della politica: finisce nei report, cosi' si sa con quale politica sono stati calcolati.
VERSION = "rq2_fault_type_eval_policy_v1_candidate"
# Le quattro classi di guasto ufficiali di RQ2, con la scrittura esatta usata dal benchmark.
CANONICAL = (
    "node CPU spike",
    "container write I/O load",
    "container process termination",
    "container packet loss",
)
# Alias ammessi: solo normalizzazione LESSICALE (punteggiatura, maiuscole/minuscole, spazi e la
# scrittura "IO" al posto di "I/O"). NIENTE sinonimi semantici, sottostringhe approssimate o regole
# specifiche per un caso. Le chiavi sono gia' nella forma restituita da normalized_text.
_ALIASES = {
    "node cpu spike": CANONICAL[0],
    "container write i o load": CANONICAL[1],
    "container write io load": CANONICAL[1],
    "container process termination": CANONICAL[2],
    "container packet loss": CANONICAL[3],
}
# Gli unici stati ammessi per uno stage C: completato, output non valido, errore del provider, bloccato.
_VALID_STATUSES = frozenset((
    "RECORDED_COMPLETE", "INVALID_OUTPUT", "PROVIDER_ERROR",
    "BLOCKED_DEPENDENCY",
))


class RQ2FaultEvalError(ValueError):
    """Input di valutazione offline non verificabile: mai indovinare i riferimenti mancanti."""


def normalized_text(value: str) -> str:
    """Normalizza solo minuscole, punteggiatura e spazi: tutto minuscolo e ogni sequenza di caratteri
    che non sono lettere o cifre diventa un solo spazio. Rifiuta cio' che non e' una stringa o supera 2000 caratteri."""
    if type(value) is not str or len(value) > 2000:
        raise RQ2FaultEvalError("Invalid prediction label text")
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def canonical_fault_type(predicted_fault_type: str) -> str | None:
    """Restituisce la classe ufficiale se la scrittura proposta coincide con un alias preregistrato.

    None significa "non corrisponde a nessuna classe", NON "astensione" (sono due cose diverse).
    """
    return _ALIASES.get(normalized_text(predicted_fault_type))


def _validate_reference(case_ids: tuple[str, ...], reference_labels: dict[str, str]):
    """Controlla il riferimento: i casi sono una tupla non vuota di stringhe tutte diverse e ogni caso ha
    esattamente una etichetta, scelta tra le quattro classi ufficiali."""
    if (
        type(case_ids) is not tuple or not case_ids
        or any(type(x) is not str or not x.strip() for x in case_ids)
        or len(set(case_ids)) != len(case_ids)
        or type(reference_labels) is not dict
        or set(case_ids) != set(reference_labels)
        or any(type(label) is not str or label not in CANONICAL
               for label in reference_labels.values())
    ):
        raise RQ2FaultEvalError("Incomplete or noncanonical GT reference")


def _validate_predictions(case_ids: tuple[str, ...], predictions: list[dict]):
    """Controlla le predizioni di un arm; se qualcosa non torna si ferma, non si ripara in silenzio.

    Regole: ogni predizione ha esattamente i quattro campi attesi; il caso e' noto e non duplicato;
    lo stato e' tra quelli ammessi; uno stage non completato non puo' contenere una predizione;
    un'astensione non puo' indicare una classe; una diagnosi deve indicare un tipo di guasto.
    """
    if type(predictions) is not list:
        raise RQ2FaultEvalError("Expected prediction list")
    allowed = set(case_ids)
    seen = set()
    for item in predictions:
        # schema esatto: ne' campi in piu' ne' campi in meno
        if type(item) is not dict or set(item) != {
            "case_id", "stage_status", "decision", "predicted_fault_type"
        }:
            raise RQ2FaultEvalError("Unexpected prediction schema")
        case_id, status = item["case_id"], item["stage_status"]
        # il caso deve essere del piano e comparire una volta sola
        if type(case_id) is not str or case_id not in allowed or case_id in seen:
            raise RQ2FaultEvalError("Unknown or duplicate case in predictions")
        seen.add(case_id)
        if type(status) is not str or status not in _VALID_STATUSES:
            raise RQ2FaultEvalError("Unexpected stage status")
        decision = item["decision"]
        label = item["predicted_fault_type"]
        if status != "RECORDED_COMPLETE":
            # stage fallito o bloccato: nessuna decisione e nessuna classe
            if decision is not None or label is not None:
                raise RQ2FaultEvalError("Failed stage cannot contain parsed prediction")
        elif decision == "abstain":
            # astensione: l'agente non propone nessuna classe
            if label is not None:
                raise RQ2FaultEvalError("Abstention asserted a class")
        elif decision == "diagnosis":
            # diagnosi: deve esserci un testo per il tipo di guasto
            if type(label) is not str or not label.strip():
                raise RQ2FaultEvalError("Diagnosis without a fault type")
        else:
            raise RQ2FaultEvalError("Invalid C probe decision")


def _classify(case_id: str, prediction: dict | None, reference: dict[str, str]):
    """Mette la predizione di un caso in una delle otto categorie dei conteggi.

    Restituisce (categoria, corretta): "corretta" e' True solo se la classe proposta coincide con quella ufficiale.
    """
    # nessuna predizione per questo caso: resta nel denominatore come "missing"
    if prediction is None:
        return "missing", False
    status = prediction["stage_status"]
    # stage non completato: la categoria e' lo stato stesso (output non valido, errore, bloccato)
    if status != "RECORDED_COMPLETE":
        return {
            "INVALID_OUTPUT": "invalid_output",
            "PROVIDER_ERROR": "provider_error",
            "BLOCKED_DEPENDENCY": "blocked_dependency",
        }[status], False
    if prediction["decision"] == "abstain":
        return "abstain", False
    # diagnosi: si traduce il testo in una classe ufficiale; se non corrisponde a nessuna e' "unmatched"
    mapped = canonical_fault_type(prediction["predicted_fault_type"])
    if mapped is None:
        return "unmatched_diagnosis", False
    # classe riconosciuta: giusta se e' quella ufficiale del caso, sbagliata altrimenti
    return ("correct" if mapped == reference[case_id] else "wrong_known_class"), (
        mapped == reference[case_id]
    )


def score_cause_cases(
    *, case_ids: tuple[str, ...], reference_labels: dict[str, str],
    predictions: list[dict],
) -> dict:
    """Aggrega UN solo arm (modello + harness): non restituisce ne' la ground truth ne' i case_id.

    La mappa dei riferimenti autorevole va creata e usata SOLO in un processo di valutazione offline
    separato, dopo che gli output di test sono immutabili. Gli artefatti di stage mancanti
    restano nel denominatore pianificato.
    """
    _validate_reference(case_ids, reference_labels)
    _validate_predictions(case_ids, predictions)
    by_case = {item["case_id"]: item for item in predictions}
    # contatore delle otto categorie possibili, tutte inizialmente a zero
    tally = Counter({
        "correct": 0, "wrong_known_class": 0, "unmatched_diagnosis": 0,
        "abstain": 0, "invalid_output": 0, "provider_error": 0,
        "blocked_dependency": 0, "missing": 0,
    })
    for case_id in case_ids:
        category, _ = _classify(case_id, by_case.get(case_id), reference_labels)
        tally[category] += 1
    # planned = tutti i casi del piano; diagnosed = quelli per cui l'agente ha proposto un tipo di guasto;
    # valid = diagnosed + astensioni (risposte valide rispetto al contratto di output)
    planned = len(case_ids)
    diagnosed = sum(tally[k] for k in (
        "correct", "wrong_known_class", "unmatched_diagnosis"
    ))
    valid = diagnosed + tally["abstain"]
    # le accuratezze "sul piano" dividono per tutti i casi (anche errori e assenti);
    # quelle "tra le diagnosi" o "tra i contratti validi" dividono solo per i casi che hanno risposto
    return {
        "policy_version": VERSION,
        "evaluation_only": True,
        "total_planned": planned,
        "counts": dict(sorted(tally.items())),
        "accuracy_planned": tally["correct"] / planned,
        "diagnostic_coverage_planned": diagnosed / planned,
        "valid_contract_coverage_planned": valid / planned,
        "accuracy_among_diagnoses": (
            tally["correct"] / diagnosed if diagnosed else None
        ),
        "accuracy_among_valid_contracts": (
            tally["correct"] / valid if valid else None
        ),
        "reference_labels_exported": False,
        "case_label_mapping_exported": False,
        "reads_files": False,
        "provider_calls": 0,
        "caveat": (
            "Small cohort; stages, cases and independent fault injections "
            "are not equivalent. Missing/error/abstain stay in planned denominator."
        ),
    }


def paired_harness_outcomes(
    *, case_ids: tuple[str, ...], reference_labels: dict[str, str],
    a1: list[dict], a1_8r: list[dict],
) -> dict:
    """Vittorie/pareggi/sconfitte di A1_8R contro A1: C ha indovinato la classe sullo stesso caso e modello?

    E' solo un conteggio descrittivo (non e' un intervallo di confidenza).
    """
    _validate_reference(case_ids, reference_labels)
    for predictions in (a1, a1_8r):
        _validate_predictions(case_ids, predictions)
    p1 = {v["case_id"]: v for v in a1}
    p8 = {v["case_id"]: v for v in a1_8r}
    counts = Counter({"win_A1_8R": 0, "tie": 0, "loss_A1_8R": 0})
    for case_id in case_ids:
        # hit = la classe proposta e' quella ufficiale
        _, hit1 = _classify(case_id, p1.get(case_id), reference_labels)
        _, hit8 = _classify(case_id, p8.get(case_id), reference_labels)
        # vittoria: solo A1_8R indovina; sconfitta: solo A1 indovina; pareggio: entrambi o nessuno
        counts[
            "win_A1_8R" if hit8 and not hit1
            else "loss_A1_8R" if hit1 and not hit8
            else "tie"
        ] += 1
    return {
        "policy_version": VERSION,
        "paired_cases": len(case_ids),
        "counts": dict(sorted(counts.items())),
        "reference_labels_exported": False,
        "provider_calls": 0,
        "note": (
            "Descriptive paired counts only. Correlated windows must be "
            "clustered if uncertainty intervals are later calculated."
        ),
    }
