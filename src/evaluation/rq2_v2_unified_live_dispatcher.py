"""G4K — dispatcher RQ2-V2 unificato, LIVE disabilitato di default.

Per UN stage discovery: source G4H -> claim G4F -> RQ1 D / C/K
tool-free con RQ2-only factory -> normalizzazione G4J -> record G4F.
Al termine D/C invalido, figli BLOCKED_DEPENDENCY nel medesimo ledger.

Il codice reale e' disabilitato di default. Una futura invocazione richiede
l'opt-in esplicito del processo, release SHA e consenso allo stage, tutti
verificati indipendentemente. I test usano solo mock in TemporaryDirectory.
Un opt-in di ambiente NON e' un'autorizzazione dell'utente.

Il codice e' congelabile PRIMA della futura autorizzazione. Per un pilot
servono SHA di source freeze, release external SHA approvato, consenso
allo stage e controllo tariffa/lock su Google Drive. Non e' una protezione di spesa
hard-cap: il budget autorizzato e' un limite operativo, non di fattura.
Nessuna modifica a sorgenti o protocolli RQ1; nessun test OOD.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from unittest.mock import patch

import agent.graph_engine as react_graph
from agent.rq2_v2_graph_engine import esegui_grafo_rca_v2
from evaluation.experiment_config import ExperimentConfig
from evaluation.experiment_runner import run_experiment
from evaluation.rq2_model_factory import crea_modello_rq2
from evaluation.rq2_ck_provider_transport import _one_call as _call_ck_model
from evaluation.rq2_v2_unified_live_stage_preflight import preview_one_unified_stage
from evaluation.rq2_v2_unified_provider_result_adapter import (
    normalize_ck_call, normalize_d_run,
)
from evaluation.rq2_v2_unified_scientific_ledger import (
    UnifiedScientificLedger, _read,
)
from evaluation.rq2_v2_unified_scientific_ledger_preflight import RELEASE_FILE
from evaluation.rq2_v2_unified_single_stage_dispatcher import (
    _bound_probe, _blocked_descendants,
)

# Versione del dispatcher: compare nel risultato.
VERSION = "rq2_v2_unified_live_single_stage_dispatcher_blocked_v0"

# L'opt-in deve essere ESATTO e presente PRIMA dell'import in un processo
# separato. Di default e' sempre False; stringhe vicine / True / 1 non bastano.
# Questo selettore NON sostituisce release approvata o consenso pagato
# per esatto stage: _eligibility + G4E/G4F/G4H restano obbligatori.
# Non impostarlo in nessun notebook di preflight o nei test reali GT-free.
LIVE_OPT_IN_ENV = "OPENRCA_RQ2_V2_ENABLE_PAID_SINGLE_STAGE"
LIVE_OPT_IN_EXACT = "EXPLICIT_ONE_STAGE_ONLY_V1"


def runtime_live_optin() -> bool:
    """Controllo esatto di abilitazione, indipendente dal consenso umano."""
    return os.environ.get(LIVE_OPT_IN_ENV) == LIVE_OPT_IN_EXACT


# Calcolato UNA volta sola quando il modulo viene importato: cambiare la variabile d'ambiente dopo non ha effetto.
# I test lo sostituiscono con `patch.object`.
LIVE_API_ENABLED = runtime_live_optin()
# Riferimento di approvazione dei test sintetici: nel percorso live viene sempre rifiutato.
FAKE_APPROVAL = "SYNTHETIC_APPROVAL_NOT_REAL"
# Formati ammessi: hash SHA-256 della release (64 cifre esadecimali minuscole) e commit git (40 cifre).
SHA256 = re.compile(r"[0-9a-f]{64}\Z")
SHA1 = re.compile(r"[0-9a-f]{40}\Z")


class RQ2V2LiveDispatchBlocked(RuntimeError):
    """Protezione prima di ogni claim o creazione SDK."""


def _eligibility(
    *, confirm_paid_api: bool, approved_stage_id: str,
    approved_release_sha256: str, expected_commit: str,
    external_approval_reference: str,
) -> None:
    """Verifica che l'esecuzione a pagamento sia autorizzata; non restituisce nulla.

    Servono, insieme: l'opt-in del processo (`LIVE_API_ENABLED`), la conferma esplicita `confirm_paid_api=True`,
    l'ID dello stage approvato, l'hash SHA-256 della release approvata, il commit git atteso e un riferimento di
    approvazione esterno che non sia quello sintetico. Se manca qualcosa solleva `RQ2V2LiveDispatchBlocked`.
    """
    if LIVE_API_ENABLED is not True:
        raise RQ2V2LiveDispatchBlocked("Live RQ2-V2 API permanently disabled")
    if confirm_paid_api is not True:
        raise RQ2V2LiveDispatchBlocked("Explicit per-stage paid approval required")
    if (
        type(approved_stage_id) is not str
        or not approved_stage_id.strip()
        or type(approved_release_sha256) is not str
        or not SHA256.fullmatch(approved_release_sha256)
        or type(expected_commit) is not str
        or not SHA1.fullmatch(expected_commit)
        or type(external_approval_reference) is not str
        or not external_approval_reference.strip()
        or external_approval_reference == FAKE_APPROVAL
    ):
        raise RQ2V2LiveDispatchBlocked("Independently pinned stage/release required")


def _prepare(
    *, ledger: UnifiedScientificLedger, stage_id: str,
    approved_stage_id: str, approved_release_sha256: str,
    expected_commit: str, external_approval_reference: str,
) -> dict:
    """Controlli prima del claim: stage approvato, release reale e anteprima dello stage coerente.

    Passi: (1) lo stage richiesto e' quello approvato; (2) la release nel ledger e' reale (non sintetica), di
    discovery, con budget approvato e protocollo congelato, e porta il riferimento di approvazione esterno;
    (3) l'anteprima `preview_one_unified_stage` e' pronta e coerente con stage, commit e hash della release, e
    non abilita ne' claim scientifici, ne' API, ne' test OOD. Restituisce l'anteprima.
    Solleva `RQ2V2LiveDispatchBlocked` al primo controllo che fallisce.
    """
    if stage_id != approved_stage_id:
        raise RQ2V2LiveDispatchBlocked("Stage not independently approved")
    release = _read(ledger.data / RELEASE_FILE)
    if (
        release is None
        or release.get("approval_reference") != external_approval_reference
        or release.get("approval_reference") == FAKE_APPROVAL
        or release.get("phase") != "discovery"
        or release.get("api_budget_approved") is not True
        or release.get("scientific_protocol_frozen") is not True
    ):
        raise RQ2V2LiveDispatchBlocked("Real non-synthetic release not authorized")
    preview = preview_one_unified_stage(
        data_dir=ledger.data, repo_dir=ledger.repo,
        stage_id=stage_id, expected_commit=expected_commit,
        approved_release_sha256=approved_release_sha256,
    )
    if (
        preview.get("status") != "STAGE_SOURCE_PREVIEW_READY_BUT_NO_API"
        or preview.get("stage_id") != stage_id
        or preview.get("source_commit") != expected_commit
        or preview.get("release_sha256") != approved_release_sha256
        or preview.get("can_create_scientific_claim") is not False
        or preview.get("can_execute_api") is not False
        or preview.get("can_run_ood_test") is not False
    ):
        raise RQ2V2LiveDispatchBlocked("Stage authority/provenance mismatch")
    return preview


def _rq1_config(preview: dict, *, repo_dir: Path, data_dir: Path):
    """Configurazione RQ1 per lo stage D, costruita dai valori dell'anteprima (il codice RQ1 non cambia).

    Usa lo schema di varianti "current" e il contratto di output "v2_enforce".
    """
    return ExperimentConfig(
        variant=preview["harness"],
        case_id=preview["case_id"],
        model_name=preview["model_id"],
        model_provider=preview["model_provider"],
        max_tool_rounds=preview["d_config"]["max_tool_rounds"],
        max_verification_checks=preview["d_config"]["max_verification_checks"],
        recursion_limit=preview["d_config"]["recursion_limit"],
        variant_scheme="current",
        output_contract_mode="v2_enforce",
        repo_dir=repo_dir, data_dir=data_dir,
    )


def _known_pre_request_error() -> dict:
    """Ricevuta di errore per uno stage il cui client del modello non e' stato creato.

    Lo stato e' PROVIDER_ERROR con contatori a zero e costo UNKNOWN, perche' l'errore avviene PRIMA di ogni richiesta.
    """
    # SDK construction fallita PRIMA di model.invoke: nessuna API e'
    # stata deliberatamente invocata, costo comunque UNKNOWN.
    return {
        "status": "PROVIDER_ERROR",
        "artifact": {
            "provider_error": "SDK_CONSTRUCTION_ERROR",
            "stage_meter": {
                "schema": "rq2_v2_unified_stage_meter_v0",
                "observed_model_requests": 0,
                "input_tokens_observed": 0,
                "output_tokens_observed": 0,
                "usage_complete": False,
                "cost_estimate_usd_not_invoice": "UNKNOWN",
                "usd_hard_cap_guaranteed": False,
            },
        },
    }


def run_one_claimed_unified_stage(
    *, data_dir: Path, repo_dir: Path, stage_id: str,
    expected_commit: str, approved_release_sha256: str,
    external_approval_reference: str,
    approved_stage_id: str,
    confirm_paid_api: bool = False,
) -> dict:
    """Punto di ingresso che puo' lavorare con le API vere, **bloccato finche' non viene attivato esplicitamente**.

    Il chiamante deve fornire pin ESTERNI, legati a una reale approvazione del singolo pilot; il digest passato dal
    chiamante NON e' una firma. Non catturare e ritentare le eccezioni ambigue dopo il claim.

    Argomenti (per nome): `data_dir` e `repo_dir` cartelle dei dati e del repository; `stage_id` stage da eseguire e
    `approved_stage_id` stage approvato (devono coincidere); `expected_commit` commit git atteso;
    `approved_release_sha256` hash SHA-256 della release approvata; `external_approval_reference` riferimento di
    approvazione esterno; `confirm_paid_api` conferma esplicita della spesa (di default False).

    Esegue UN solo stage: controlli, claim nel ledger, una chiamata (D con il grafo RQ1, C/K con una sola chiamata
    senza tool), registrazione dell'esito e blocco degli stage figli se lo stage non e' completo. Restituisce un
    dizionario con stato, hash del record, consumi dichiarati e flag che escludono retry automatici e test OOD.
    Solleva `RQ2V2LiveDispatchBlocked` se un controllo fallisce.
    """
    # --- 1. Autorizzazioni: opt-in del processo, conferma a pagamento e pin indipendenti.
    _eligibility(
        confirm_paid_api=confirm_paid_api,
        approved_stage_id=approved_stage_id,
        approved_release_sha256=approved_release_sha256,
        expected_commit=expected_commit,
        external_approval_reference=external_approval_reference,
    )
    # --- 2. Ledger scientifico (create-only) legato a commit e release approvati.
    if stage_id != approved_stage_id:
        raise RQ2V2LiveDispatchBlocked("Not the approved discovery stage")
    ledger = UnifiedScientificLedger(
        data_dir=data_dir, repo_dir=repo_dir,
        expected_commit=expected_commit,
        approved_release_sha256=approved_release_sha256,
    )
    # --- 3. Controlli PRE-CLAIM: release reale e anteprima dello stage; per C/K anche il pacchetto di prompt.
    preview = _prepare(
        ledger=ledger, stage_id=stage_id,
        approved_stage_id=approved_stage_id,
        approved_release_sha256=approved_release_sha256,
        expected_commit=expected_commit,
        external_approval_reference=external_approval_reference,
    )
    package = (
        _bound_probe(ledger=ledger, preview=preview)
        if preview["stage"] in ("C", "K") else None
    )
    # --- 4. Claim dello stage: da qui in poi niente retry automatici.
    # Tutti i controlli PRE-CLAIM completati. Nessuna seconda
    # invocazione automatica: dopo un claim orfano serve audit manuale.
    ledger.claim_stage(stage_id=stage_id, model_id=preview["model_id"])

    # --- 5a. Stage D: si crea il modello e si esegue il grafo RQ1 con la configurazione dello stage.
    if preview["stage"] == "D":
        try:
            model = crea_modello_rq2(
                preview["model_provider"], preview["model_id"]
            )
        except Exception:
            receipt = _known_pre_request_error()
        else:
            config = _rq1_config(
                preview, repo_dir=ledger.repo, data_dir=ledger.data,
            )
            # Solo wrapper contestuale: il codice RQ1 rimane invariato.
            # Garantisce tool_call_id nativi nel D non-Planning/PAVE.
            with patch.object(
                react_graph, "esegui_grafo_rca", esegui_grafo_rca_v2,
            ):
                result = run_experiment(
                    config, llm=model, verbose=False, salva=False,
                )
            receipt = normalize_d_run(
                stage_id=stage_id,
                logical_model=preview["logical_model"], run=result,
            )
    # --- 5b. Stage C/K: un solo messaggio di sistema e uno utente, una sola chiamata, nessun tool.
    else:
        messages = package["messages"]
        if (
            type(messages) is not list or len(messages) != 2
            or [m.get("role") for m in messages] != ["system", "user"]
            or any(type(m.get("content")) is not str for m in messages)
        ):
            raise RQ2V2LiveDispatchBlocked("Untrusted bound CK messages")
        from langchain_core.messages import HumanMessage, SystemMessage
        payload = [
            SystemMessage(content=messages[0]["content"]),
            HumanMessage(content=messages[1]["content"]),
        ]
        # Un solo invoke logico tramite il trasporto RQ2-only
        # gia' testato. Nessun bind_tools, scorer o GT.
        call = _call_ck_model(
            preview["model_provider"], preview["model_id"], payload,
        )
        d_id = stage_id.rsplit(":", 1)[0] + ":D"
        d = ledger.load_record(stage_id=d_id)
        if d is None or d["status"] != "RECORDED_COMPLETE":
            raise RQ2V2LiveDispatchBlocked("Immutable parent D missing after claim")
        receipt = normalize_ck_call(
            stage_id=stage_id,
            logical_model=preview["logical_model"],
            call=call, diagnostic_run=d["artifact"]["diagnostic_run"],
        )

    # --- 6. Registrazione dell'esito nel ledger; se lo stage non e' completo si bloccano gli stage figli.
    saved = ledger.record_stage(
        stage_id=stage_id,
        model_id=preview["model_id"],
        status=receipt["status"],
        artifact=receipt["artifact"],
    )
    blocked = (
        _blocked_descendants(ledger=ledger, preview=preview)
        if saved["status"] != "RECORDED_COMPLETE" else []
    )
    audited = ledger.audit_restart()
    if audited["orphan_claims"]:
        raise RQ2V2LiveDispatchBlocked("Unresolved claims require manual audit")

    # --- 7. Esito sintetico: nessun retry automatico, test OOD ancora bloccati, nessun tetto di spesa garantito.
    return {
        "version": VERSION,
        "stage_id": stage_id,
        "status": saved["status"],
        "record_sha256": saved["record_sha256"],
        "downstream_blocked": blocked,
        "release_sha256": ledger.release_sha,
        "source_commit": ledger.expected_commit,
        "logical_model": preview["logical_model"],
        "model_id": preview["model_id"],
        "reported_usage": receipt["artifact"]["stage_meter"],
        "no_automatic_retry": True,
        "ood_test_locked": True,
        "usd_hard_cap_guaranteed": False,
        "api_spending_cap_enforced": False,
    }
