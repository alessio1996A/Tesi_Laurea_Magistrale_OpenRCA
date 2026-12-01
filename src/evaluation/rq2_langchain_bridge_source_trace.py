"""RQ2 pre-freeze: inspect exact installed LangChain/SDK bridge SOURCE only.

Read only source files whose SHA-256 was supplied by Colab. This *never*
imports a model integration, builds a client, uses credentials, reads Market,
or makes a provider request. Evidence for human code review, not a network
retry/timeout certification. RQ1 and all release gates remain unchanged.
"""
# GUIDA ALLA LETTURA (in italiano). La docstring qui sopra e' il testo mostrato da `--help` e resta in inglese.
#
# Che cosa fa
#   Legge come TESTO (senza importarli) i file sorgente dei quattro pacchetti installati in Colab che portano una
#   richiesta dal modello LangChain al provider: `langchain-google-genai`, `langchain-anthropic`, `google-genai` e
#   `anthropic`. Per ogni pacchetto controlla che l'hash SHA-256 del file sia quello atteso (versioni fissate) e che
#   il file sia Python valido, poi estrae poche righe che contengono parole chiave su retry e timeout (`TRACE_TERMS`),
#   con il numero di riga, perche' una persona le possa rivedere.
#
# Perche' serve
#   Prima di spendere soldi in RQ2 bisognava capire dove, nei pacchetti, si decidono i tentativi automatici (retry) e i
#   tempi massimi (timeout), per evitare ripetizioni nascoste delle chiamate a pagamento.
#
# Che cosa NON fa
#   Non importa le integrazioni dei modelli, non crea client, non usa credenziali, non legge Market e non chiama
#   provider. Il risultato e' materiale per una revisione umana del codice, NON una certificazione del comportamento di
#   retry e timeout in rete. RQ1 e i blocchi di release restano invariati.
#
# Contenuto
#   - `VERSION`, `TRACE_TERMS`: versione dell'ispezione e parole chiave da cercare in ogni pacchetto;
#   - `RQ2BridgeTraceBlocked`: errore "sorgente, versione o blocco di produzione cambiati";
#   - `_lines_for_review`: estrae, per ogni parola chiave, poche righe con il numero di riga;
#   - `trace_exact_bridge_sources`: l'ispezione completa;
#   - `main`: riga di comando che stampa il risultato in JSON.
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path

from evaluation.rq2_provider_policy_source_audit import (
    KNOWN_SOURCE_PATHS, preview_provider_policy,
)
from evaluation.rq2_sdk_retry_mock_probe import (
    EXPECTED_SOURCE_DIGESTS, validate_sdk_snapshot,
)

# Versione dell'ispezione: compare nel risultato.
VERSION = "rq2_langchain_bridge_source_trace_v0"
# Parole chiave da cercare nel sorgente di ogni pacchetto: impostazioni di retry e timeout e punti in cui parte la
# richiesta (generazione, streaming, creazione del client).
TRACE_TERMS = {
    "langchain-google-genai": (
        "max_retries", "retry_options", "http_options",
        "timeout", "def _generate(", "def _agenerate(",
        "def _stream(", "def _astream(", "generate_content(",
        "generate_content_stream(", "Client(",
    ),
    "langchain-anthropic": (
        "max_retries", "default_request_timeout", "timeout",
        "def _client(", "def _async_client(",
        "messages.with_raw_response.create(", "def _generate(",
        "def _agenerate(", "def _stream(", "def _astream(",
    ),
    "google-genai": (
        "def retry_args(", "def _request(", "def _async_request(",
        "retry_options", "implicit_retry", "timeout",
        "self._retry(", "self._async_retry(",
    ),
    "anthropic": (
        "def _should_retry(", "def _attempt_request(",
        "def _request(", "max_retries", "timeout",
        "retries_taken", "DEFAULT_TIMEOUT",
    ),
}


class RQ2BridgeTraceBlocked(ValueError):
    """Errore: il sorgente o la versione esatta dell'SDK, oppure il blocco di produzione, sono cambiati."""


def _lines_for_review(source: str, terms: tuple[str, ...]) -> dict:
    """Piccoli estratti di codice, stabili e con numero di riga, per ogni parola chiave (non il sorgente intero).

    Argomenti:
      source  testo del file sorgente;
      terms   parole chiave da cercare (le righe di commento si ignorano).

    Restituisce un dizionario con il numero di corrispondenze per parola chiave, al massimo 90 righe estratte
    (ognuna con numero di riga e testo, al massimo 200 caratteri) e un indicatore di troncamento.
    """
    lines = source.splitlines()
    selected = set()
    term_counts = {}
    for term in terms:
        indices = [
            idx for idx, line in enumerate(lines)
            if term in line and not line.lstrip().startswith("#")
        ]
        term_counts[term] = len(indices)
        # Si tengono le prime e le ultime corrispondenze: mostrano sia la configurazione sia il punto di chiamata.
        if indices:
            chosen = indices[:3] + indices[-2:]
            selected.update(chosen)
    excerpts = [
        {"line": idx + 1, "text": lines[idx].strip()[:200]}
        for idx in sorted(selected)
    ]
    return {
        "term_match_counts": term_counts,
        "matched_lines": excerpts[:90],
        "matched_lines_truncated": len(excerpts) > 90,
    }


def trace_exact_bridge_sources(*, repo_dir: Path) -> dict:
    """Ispeziona i sorgenti esatti dei pacchetti: istantanea rigorosa di Colab, solo testo, si ferma al primo problema.

    Argomento (per nome): `repo_dir`, cartella del repository (vi si leggono i due file di blocco della release).

    Restituisce un dizionario con, per ogni pacchetto, file, hash e righe da rivedere, piu' i flag di stato. Solleva
    `RQ2BridgeTraceBlocked` se versioni, hash o blocchi di produzione non coincidono con quelli attesi.
    """
    # --- 1. Controlli preliminari: versioni installate e hash dei sorgenti devono coincidere con quelli fissati.
    repo_dir = Path(repo_dir)
    preflight = preview_provider_policy(repo_dir=repo_dir)
    validate_sdk_snapshot(preflight)
    # --- 2. I blocchi di produzione devono essere ancora chiusi: nessun hash di release fissato
    # (`RELEASE_SHA256 = None`) e piano ancora in bozza non eseguibile.
    release = repo_dir / "src/evaluation/rq2_ck_provider_transport.py"
    plan = repo_dir / "src/evaluation/rq2_dryrun_plan.py"
    if (
        release.is_symlink() or plan.is_symlink()
        or not release.is_file() or not plan.is_file()
        or "RELEASE_SHA256 = None" not in release.read_text(encoding="utf-8")
        or 'PLAN_STATUS = "DRAFT_NOT_EXECUTABLE"' not in plan.read_text(encoding="utf-8")
    ):
        raise RQ2BridgeTraceBlocked("Production or OOD gate no longer locked")

    # --- 3. Per ogni pacchetto: si trova il file sorgente, si controllano dimensione, hash e validita' del Python
    # e si estraggono le righe da rivedere.
    sources = {}
    for package, expected_sha in EXPECTED_SOURCE_DIGESTS.items():
        relative = KNOWN_SOURCE_PATHS[package]
        # Come in `_package_evidence`, si usa solo importlib.metadata: nessun import dell'SDK.
        dist = metadata.distribution(package)
        file = Path(dist.locate_file(relative))
        if file.is_symlink() or not file.is_file() or file.stat().st_size > 4_000_000:
            raise RQ2BridgeTraceBlocked("Source missing/too large/symlink: " + package)
        source_bytes = file.read_bytes()
        sha = hashlib.sha256(source_bytes).hexdigest()
        if sha != expected_sha:
            raise RQ2BridgeTraceBlocked("Source SHA changed: " + package)
        try:
            source_text = source_bytes.decode("utf-8")
            ast.parse(source_text)
        except (UnicodeDecodeError, SyntaxError) as exc:
            raise RQ2BridgeTraceBlocked("Unparseable installed source: " + package) from exc
        sources[package] = {
            "source_file": relative,
            "sha256": sha,
            "python_ast_parse_ok": True,
            **_lines_for_review(source_text, TRACE_TERMS[package]),
        }
    # Risultato: tutte le verifiche di comportamento (inoltro dei retry, timeout) restano False e nessuna esecuzione
    # e' abilitata; `next_gate` indica il passo successivo.
    return {
        "version": VERSION,
        "status": "EXACT_SOURCE_BRIDGE_INSPECTED_FOR_REVIEW_NOT_SDK_HTTP_CERTIFIED",
        "colab_package_versions_match": True,
        "rq1_factory_unchanged": True,
        "rq2_release_sha_unpinned": True,
        "scientific_discovery_release_signed": False,
        "source_trace": sources,
        "google_langchain_retry_forwarding_verified": False,
        "anthropic_langchain_retry_forwarding_verified": False,
        "google_async_streaming_no_hidden_retry_verified": False,
        "request_timeout_enforcement_verified": False,
        "provider_api_calls": 0,
        "read_ground_truth": False,
        "read_market": False,
        "read_predictions": False,
        "files_written": False,
        "can_execute_D": False,
        "can_execute_CK": False,
        "can_execute_test": False,
        "next_gate": "Human review of exact installed bridging code, then narrowly scoped no-network integration tests and RQ2-only timeout/retry enforcement; do not alter frozen RQ1.",
    }


def main() -> None:
    """Riga di comando: esegue l'ispezione e stampa il risultato in JSON (chiavi ordinate)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-dir", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(
        trace_exact_bridge_sources(repo_dir=args.repo_dir),
        ensure_ascii=False, indent=2, sort_keys=True,
    ))


if __name__ == "__main__":
    main()
