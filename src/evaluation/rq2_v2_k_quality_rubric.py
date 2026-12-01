"""Rubrica K preregistrata RQ2-V2, SOLO analisi offline e GT-free.

Non modifica il ciclo D/C/K, non legge dataset, non avvia provider, non scrive
ledger, non esegue pseudocodice. E' un audit MECCANICO di una K gia' prodotta.
Le osservazioni dei tool restano dati non fidati: un match letterale di metrica
e unita' NON dimostra misura vera, causalita' o trasferibilita'.
La definizione scientifica e' congelata nel documento
docs/ood/RQ2_V2_K_QUALITY_RUBRIC_PREREG_2026-11-15.md.
"""
# Nota: il documento di preregistrazione citato sopra non e' incluso in questo repository. E' un documento di
# lavoro conservato dall'autore (vedi la "Nota sui riferimenti" in docs/INDICE_DOCUMENTAZIONE.md).
from __future__ import annotations

from collections import defaultdict
from collections.abc import Collection
import re

from evaluation.rq2_evidence_bundle import (
    EvidenceBundleError, FORBIDDEN, build_evidence_bundle, evidence_ids,
)
from evaluation.rq2_output_contracts import ContractError, validate_candidate_rule

# Versione della rubrica e stato dichiarato nel risultato: analisi offline, senza ground truth e solo meccanica.
VERSION = "rq2_v2_k_quality_rubric_v0"
STATUS = "K_QUALITY_OFFLINE_GT_FREE_MECHANICAL_ONLY"
# Caratteri "di parola": un termine conta come presente solo se non e' preceduto ne' seguito da questi caratteri.
_WORD_CHAR = r"A-Za-z0-9_"


class KQualityReviewBlocked(ValueError):
    """Traiettoria non affidabile o potenziale contaminazione GT: STOP."""


def _literal_occurs(term: str, observation: str) -> bool:
    """Coincidenza lessicale completa, non corrispondenza semantica."""
    if type(term) is not str or type(observation) is not str:
        return False
    return bool(re.search(
        rf"(?<![{_WORD_CHAR}]){re.escape(term)}(?![{_WORD_CHAR}])",
        observation,
        flags=re.IGNORECASE,
    ))


def _signature(condition: dict) -> tuple:
    """Firma del segnale di una condizione: (metrica, unita', aggregazione, finestra in secondi).

    Condizioni con la stessa firma riguardano lo stesso segnale e si possono confrontare tra loro.
    """
    return (
        condition["metric"], condition["unit"],
        condition["aggregation"], condition["window_seconds"],
    )


def _contradictory_all(conditions: list, combination: str) -> bool:
    """Rileva SOLO intersezioni numeriche vuote di vincoli su stesso segnale.

    Con combinazione "all" tutte le condizioni devono valere insieme. Per ogni segnale si tengono le uguaglianze, il
    limite inferiore piu' stretto (> o >=) e il limite superiore piu' stretto (< o <=); l'intersezione e' vuota se
    per esempio ci sono due uguaglianze diverse, oppure "> 5" insieme a "< 3". Con altre combinazioni restituisce
    False. Restituisce True se trova una contraddizione.
    """
    if combination != "all":
        return False
    by_signal = defaultdict(list)
    for condition in conditions:
        by_signal[_signature(condition)].append(condition)

    for group in by_signal.values():
        equalities = {c["threshold"] for c in group if c["operator"] == "=="}
        if len(equalities) > 1:
            return True
        # Limiti come coppie (valore, vero se il limite e' stretto); si tiene il piu' stretto: il valore piu'
        # alto per il limite inferiore, il piu' basso per quello superiore (a pari valore, quello stretto).
        lower = None
        upper = None
        for condition in group:
            value = condition["threshold"]
            operator = condition["operator"]
            if operator in (">", ">="):
                candidate = (value, operator == ">")
                if (lower is None or candidate[0] > lower[0]
                        or candidate[0] == lower[0] and candidate[1]):
                    lower = candidate
            if operator in ("<", "<="):
                candidate = (value, operator == "<")
                if (upper is None or candidate[0] < upper[0]
                        or candidate[0] == upper[0] and candidate[1]):
                    upper = candidate
        # Vuota se il limite inferiore supera quello superiore, o coincidono e almeno uno dei due e' stretto.
        if lower is not None and upper is not None:
            if lower[0] > upper[0] or (
                lower[0] == upper[0] and (lower[1] or upper[1])
            ):
                return True
        # Un'uguaglianza che cade fuori dai limiti rende l'intersezione vuota.
        if equalities:
            equality = next(iter(equalities))
            if lower is not None and (
                equality < lower[0]
                or (equality == lower[0] and lower[1])
            ):
                return True
            if upper is not None and (
                equality > upper[0]
                or (equality == upper[0] and upper[1])
            ):
                return True
    return False


def evaluate_k_quality(
    raw_json: str, *,
    tool_trajectory: list[dict],
    allowed_tool_names: Collection[str],
) -> dict:
    """Valuta una K gia' prodotta; tutte le misure sono SOLO strutturali.

    Categorie di ledger BLOCKED_DEPENDENCY e PROVIDER_ERROR si contano nel
    report esterno, NON si inventa un raw JSON per farle passare qui.

    Argomenti: `raw_json` testo JSON grezzo della K; `tool_trajectory` traiettoria dei tool della run D da cui la K
    nasce (per ricavare le evidenze citabili); `allowed_tool_names` nomi dei tool ammessi.

    Restituisce un dizionario con l'esito (`k_outcome`: INVALID_OUTPUT, INSUFFICIENT_EVIDENCE o CANDIDATE), i
    conteggi (evidenze citate, osservazioni non vuote e troncate, segnali, condizioni, corrispondenze letterali di
    metrica e unita') e il verdetto sulla formalizzabilita' (da verificare, oppure contraddittoria). I campi che
    dicono "verificato" (unita' fisiche, soglie, correttezza diagnostica, trasferimento causale, test OOD) restano
    sempre False. Solleva `KQualityReviewBlocked` se la risposta non e' testo, se contiene possibile contaminazione
    da ground truth o se la provenienza di D non e' verificabile.
    """
    # --- 1. Controlli iniziali: testo, assenza di parole da ground truth, traiettoria D con provenienza valida.
    if type(raw_json) is not str:
        raise KQualityReviewBlocked("Raw K response required")
    if FORBIDDEN.search(raw_json):
        raise KQualityReviewBlocked("Potential scoring/GT contamination")
    try:
        bundle = build_evidence_bundle(
            tool_trajectory, allowed_tool_names=allowed_tool_names,
        )
        ids = evidence_ids(bundle)
    except EvidenceBundleError as exc:
        raise KQualityReviewBlocked("Source D provenance is not auditable") from exc

    # Risultato di base: tutto cio' che richiederebbe una verifica vera resta False o zero.
    base = {
        "version": VERSION,
        "status": STATUS,
        "evidence_bundle_sha256": bundle["bundle_sha256"],
        "k_outcome": None,
        "formalizability_review": "NOT_APPLICABLE",
        "cited_evidence_count": 0,
        "cited_nonempty_observations": 0,
        "cited_truncated_observations": 0,
        "required_signal_count": 0,
        "condition_count": 0,
        "signal_metric_literal_matches": 0,
        "signal_metric_unit_literal_matches": 0,
        "contradictory_all_conditions": False,
        "physical_units_verified": False,
        "thresholds_empirically_validated": False,
        "diagnostic_correctness_verified": False,
        "causal_transfer_verified": False,
        "ood_test_performed": False,
        "api_calls_sent": 0,
        "record_or_files_written": False,
    }

    # --- 2. Contratto: se la K non lo rispetta, l'esito e' INVALID_OUTPUT.
    try:
        rule = validate_candidate_rule(raw_json, allowed_evidence_ids=ids)
    except ContractError:
        return {**base, "k_outcome": "INVALID_OUTPUT"}

    # --- 3. Evidenze citate dalla K: quante, quante non vuote e quante troncate.
    refs = set(rule["evidence_ids"])
    selected = [
        item for item in bundle["evidence"]
        if item["evidence_id"] in refs
    ]
    nonempty = sum(not item["observation_is_empty"] for item in selected)
    truncated = sum(item["truncated"] for item in selected)
    common = {
        **base,
        "cited_evidence_count": len(refs),
        "cited_nonempty_observations": nonempty,
        "cited_truncated_observations": truncated,
    }

    if rule["status"] == "insufficient_evidence":
        return {**common, "k_outcome": "INSUFFICIENT_EVIDENCE"}

    if rule["status"] != "candidate":
        # Difensivo: il validatore rigoroso esistente dovrebbe gia' rifiutare questo stato.
        raise KQualityReviewBlocked("Unexpected candidate status")

    # --- 4. Corrispondenze letterali: la metrica (e metrica + unita') di ogni segnale richiesto compare come parola
    # intera in almeno una delle osservazioni citate? E' solo una coincidenza di testo, non una prova di misura.
    texts = [
        item["observation_text"] for item in selected
        if not item["observation_is_empty"]
    ]
    metric_hits = 0
    metric_unit_hits = 0
    for signal in rule["required_signals"]:
        metric = signal["metric"]
        unit = signal["unit"]
        if any(_literal_occurs(metric, text) for text in texts):
            metric_hits += 1
        if any(
            _literal_occurs(metric, text) and _literal_occurs(unit, text)
            for text in texts
        ):
            metric_unit_hits += 1

    # --- 5. Condizioni contraddittorie: la K non e' formalizzabile se le condizioni "all" non possono valere insieme.
    contradiction = _contradictory_all(
        rule["conditions"], rule["combination"],
    )
    return {
        **common,
        "k_outcome": "CANDIDATE",
        "formalizability_review": (
            "NOT_FORMALIZABLE_CONTRADICTION"
            if contradiction else "REQUIRES_VERIFICATION"
        ),
        "required_signal_count": len(rule["required_signals"]),
        "condition_count": len(rule["conditions"]),
        "signal_metric_literal_matches": metric_hits,
        "signal_metric_unit_literal_matches": metric_unit_hits,
        "contradictory_all_conditions": contradiction,
    }
