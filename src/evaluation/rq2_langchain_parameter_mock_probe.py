"""Offline RQ2 LangChain-to-SDK configuration forwarding probe.

The exact, already verified Colab distributions are required. No dataset,
ground truth, real key, provider invoke, model output, or socket connection.
Unlike the previous source trace, this constructs *local* LangChain objects
with explicitly synthetic credentials, guarded by a deny-all socket context,
then inspects the SDK request configuration BEFORE dispatch.

This does NOT certify HTTP retry/timeout behavior or unlock any RQ2 calls.
"""
# GUIDA ALLA LETTURA (in italiano). La docstring qui sopra e' il testo mostrato da `--help` e resta in inglese.
#
# Che cosa fa
#   Costruisce in locale gli oggetti LangChain per Google e per Anthropic con chiavi SINTETICHE, dentro un blocco che
#   vieta qualunque socket, e ispeziona le impostazioni di retry e di timeout PRIMA che parta una richiesta.
#   Controlla che i valori scelti vengano inoltrati davvero all'SDK:
#     - Google: 1 tentativo (`max_retries=1`) e timeout di 300 secondi, che nell'SDK diventano 300000 millisecondi;
#     - Anthropic: nessun retry (`max_retries=0`) e timeout di 300 secondi.
#
# Che cosa NON fa
#   Non usa dati, ground truth, chiavi vere, risposte dei modelli o connessioni. NON certifica il comportamento HTTP
#   di retry e timeout e non sblocca nessuna chiamata di RQ2 (a quello servono `rq2_langchain_fake_http_invoke` e le
#   prove successive).
#
# Contenuto
#   - costanti: timeout di prova, tentativi attesi e chiavi sintetiche (riusate dalle altre prove);
#   - `RQ2BridgeMockBlocked`: errore "istantanea cambiata, accesso alla rete o configurazione inoltrata diversa";
#   - `validate_trace`: controlla l'esito dell'ispezione dei sorgenti e che i blocchi di produzione siano chiusi;
#   - `network_forbidden`: contesto che blocca tutti i socket (anche localhost);
#   - `probe_google_langchain_parameters`, `probe_anthropic_langchain_parameters`: le due prove;
#   - `_sdk_timeout_seconds`: legge un timeout che puo' essere un numero o una struttura;
#   - `run_mock_parameter_probe`: la prova completa; `main`: riga di comando.
from __future__ import annotations

import argparse
import contextlib
import json
import socket
from pathlib import Path
from unittest.mock import patch

from evaluation.rq2_langchain_bridge_source_trace import (
    trace_exact_bridge_sources,
)

# Versione della prova: compare nel risultato.
VERSION = "rq2_langchain_parameter_mock_probe_v0"
# Timeout di prova, in secondi, passato ai modelli costruiti in locale.
TEST_TIMEOUT_SECONDS = 300.0
# Valore passato come `max_retries` al modello Google e atteso come `attempts` nelle opzioni di retry dell'SDK.
GOOGLE_ATTEMPTS = 1
# Valore passato come `max_retries` al modello Anthropic e atteso nel client dell'SDK.
ANTHROPIC_RETRIES = 0
# Chiavi finte: servono solo a costruire gli oggetti e non sono mai valide.
SYNTHETIC_GOOGLE_KEY = "synthetic-google-never-authorized"
SYNTHETIC_ANTHROPIC_KEY = "sk-ant-synthetic-never-authorized"


class RQ2BridgeMockBlocked(RuntimeError):
    """Errore: istantanea cambiata, tentativo di accesso alla rete o configurazione inoltrata diversa dall'attesa."""


def validate_trace(trace: dict) -> None:
    """Richiede l'esito dell'ispezione dei sorgenti fissati e la release ancora chiusa.

    Il controllo avviene prima di importare qualunque SDK.

    Argomento: `trace`, il dizionario restituito da `trace_exact_bridge_sources`.
    Solleva `RQ2BridgeMockBlocked` se lo stato non e' quello atteso, se un prerequisito e' cambiato, se un blocco di
    produzione risulta aperto o se l'ispezione dichiara richieste ai provider.
    """
    if not isinstance(trace, dict) or trace.get("status") != (
        "EXACT_SOURCE_BRIDGE_INSPECTED_FOR_REVIEW_NOT_SDK_HTTP_CERTIFIED"
    ):
        raise RQ2BridgeMockBlocked("Pinned bridge source trace absent")
    for key in (
        "colab_package_versions_match", "rq1_factory_unchanged",
        "rq2_release_sha_unpinned",
    ):
        if trace.get(key) is not True:
            raise RQ2BridgeMockBlocked("Bridge source prerequisite changed: " + key)
    for key in (
        "scientific_discovery_release_signed", "can_execute_D",
        "can_execute_CK", "can_execute_test",
    ):
        if trace.get(key) is not False:
            raise RQ2BridgeMockBlocked("Production gate unexpectedly open: " + key)
    if trace.get("provider_api_calls") != 0:
        raise RQ2BridgeMockBlocked("Source trace reports API requests")


@contextlib.contextmanager
def network_forbidden():
    """Contesto che blocca tutti i socket (anche verso localhost): sono ammessi solo oggetti sintetici."""
    def forbid(*_args, **_kwargs):
        """Sostituisce le funzioni di connessione: qualunque tentativo solleva `RQ2BridgeMockBlocked`."""
        raise RQ2BridgeMockBlocked("Network access forbidden during offline probe")
    with patch.object(socket.socket, "connect", forbid), patch.object(
        socket.socket, "connect_ex", forbid
    ), patch.object(socket, "create_connection", forbid):
        yield


def probe_google_langchain_parameters() -> dict:
    """Costruisce un client Google con chiave finta e ispeziona la configurazione di richiesta generata per l'SDK.

    Controlla che i tentativi (`attempts`) e il timeout in millisecondi arrivino alle opzioni HTTP dell'SDK, senza
    invocare `generate_content`. Il client viene sempre chiuso. Restituisce i valori letti.
    """
    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.messages import HumanMessage

    model = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        api_key=SYNTHETIC_GOOGLE_KEY,
        max_retries=GOOGLE_ATTEMPTS,
        timeout=TEST_TIMEOUT_SECONDS,
    )
    try:
        request = model._prepare_request(
            [HumanMessage(content="OFFLINE PARAMETER AUDIT ONLY")]
        )
        if not isinstance(request, dict):
            raise RQ2BridgeMockBlocked("Google request must be a dict")
        config = request.get("config")
        http_options = getattr(config, "http_options", None)
        retries = getattr(http_options, "retry_options", None)
        attempts = getattr(retries, "attempts", None)
        timeout_ms = getattr(http_options, "timeout", None)
        if attempts != GOOGLE_ATTEMPTS:
            raise RQ2BridgeMockBlocked("Google SDK request retry option not forwarded")
        if timeout_ms != int(TEST_TIMEOUT_SECONDS * 1000):
            raise RQ2BridgeMockBlocked("Google SDK request timeout not forwarded")
        return {
            "langchain_model_id": model.model,
            "configured_max_retries": model.max_retries,
            "sdk_http_retry_attempts": attempts,
            "configured_timeout_seconds": TEST_TIMEOUT_SECONDS,
            "sdk_http_timeout_milliseconds": timeout_ms,
            "generate_content_invoked": False,
            "client_network_calls": 0,
        }
    finally:
        client = getattr(model, "client", None)
        if client is not None:
            client.close()


def _sdk_timeout_seconds(value: object) -> float | None:
    """Timeout in secondi: per Anthropic/httpx2 puo' essere un numero oppure una struttura con il campo `read`.

    Restituisce il valore come numero decimale, oppure None se il formato non e' riconosciuto.
    """
    if type(value) in (int, float):
        return float(value)
    read = getattr(value, "read", None)
    return float(read) if type(read) in (int, float) else None


def probe_anthropic_langchain_parameters() -> dict:
    """Ispeziona i parametri del client LangChain per Anthropic e l'oggetto SDK, senza chiamare `messages.create`.

    Controlla che retry e timeout arrivino sia ai parametri del client sia all'oggetto SDK locale, che viene sempre
    chiuso. Restituisce i valori letti.
    """
    from langchain_anthropic import ChatAnthropic

    model = ChatAnthropic(
        model="claude-sonnet-5-5",
        api_key=SYNTHETIC_ANTHROPIC_KEY,
        max_retries=ANTHROPIC_RETRIES,
        timeout=TEST_TIMEOUT_SECONDS,
        max_tokens=4096,
    )
    params = model._client_params
    # Non si mette mai `client_params` nell'output: quell'oggetto contiene la chiave finta.
    if params.get("max_retries") != ANTHROPIC_RETRIES:
        raise RQ2BridgeMockBlocked("Anthropic max_retries not forwarded")
    if params.get("timeout") != TEST_TIMEOUT_SECONDS:
        raise RQ2BridgeMockBlocked("Anthropic timeout not forwarded")
    sdk_client = model._client  # costruzione solo locale
    try:
        sdk_retries = getattr(sdk_client, "max_retries", None)
        sdk_timeout = _sdk_timeout_seconds(getattr(sdk_client, "timeout", None))
        if sdk_retries != ANTHROPIC_RETRIES:
            raise RQ2BridgeMockBlocked("Anthropic SDK retry parameter mismatch")
        if sdk_timeout != TEST_TIMEOUT_SECONDS:
            raise RQ2BridgeMockBlocked("Anthropic SDK timeout parameter mismatch")
        return {
            "configured_max_retries": model.max_retries,
            "sdk_max_retries": sdk_retries,
            "configured_timeout_seconds": TEST_TIMEOUT_SECONDS,
            "sdk_timeout_seconds": sdk_timeout,
            "messages_create_invoked": False,
            "client_network_calls": 0,
        }
    finally:
        sdk_client.close()


def run_mock_parameter_probe(*, repo_dir: Path) -> dict:
    """Esegue la prova completa per Google e Anthropic e restituisce il risultato (nessuna chiamata di rete).

    Passi: (1) ispeziona i sorgenti esatti e ne convalida l'esito; (2) esegue le due prove dentro il blocco dei
    socket. Argomento (per nome): `repo_dir`, cartella del repository.
    """
    trace = trace_exact_bridge_sources(repo_dir=Path(repo_dir))
    validate_trace(trace)
    # Il blocco dei socket e' attivo PRIMA di importare i wrapper LangChain dei provider.
    with network_forbidden():
        google = probe_google_langchain_parameters()
        anthropic = probe_anthropic_langchain_parameters()
    return {
        "version": VERSION,
        "status": "LANGCHAIN_LOCAL_FORWARDING_CHECKED_NETWORK_HTTP_NOT_CERTIFIED",
        "google": google,
        "anthropic": anthropic,
        "external_provider_requests": 0,
        "real_credentials_used": False,
        "sdk_http_transport_exercised": False,
        "read_market": False,
        "read_ground_truth": False,
        "read_predictions": False,
        "files_written": False,
        "scientific_release_signed": False,
        "can_execute_D": False,
        "can_execute_CK": False,
        "can_execute_test": False,
        "next_gate": (
            "Choose and document RQ2-only retry/timeout policy, verify a "
            "fake-HTTP model.invoke for C and D with source-bound tools, "
            "and complete independent scientific preregistration gates."
        ),
    }


def main() -> None:
    """Riga di comando: esegue la prova e stampa il risultato in JSON (chiavi ordinate)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-dir", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(
        run_mock_parameter_probe(repo_dir=args.repo_dir),
        ensure_ascii=False, indent=2, sort_keys=True,
    ))


if __name__ == "__main__":
    main()
