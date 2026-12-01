"""Archivio RQ2-V2 separato, create-only, SOLO per prove sintetiche offline.

Non usa i moduli di persistenza V1, non accede a Market/GT, non invoca
provider e NON autorizza una campagna scientifica. Richiede un marker
sintetico esplicito e rifiuta directory di dati del benchmark.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from evaluation.rq2_evidence_bundle import build_evidence_bundle, evidence_ids
from evaluation.rq2_output_contracts import (
    validate_candidate_rule, validate_cause_probe,
)
from evaluation.rq2_stage_binding import ALLOWED_TOOLS
from evaluation.rq2_v2_isolation_policy import (
    ARTIFACTS_RELATIVE, CLAIMS_RELATIVE, DRAFT_PROTOCOL,
    ROOT_RELATIVE, RQ2V2IsolationError, preview_v2_destination,
)

# Versione dello schema dell'archivio: compare in ogni record salvato.
VERSION = "rq2_v2_synthetic_artifact_store_v0"
# File "marcatore" che deve stare nella radice dei dati e contenere ESATTAMENTE questi byte: dichiara che la
# radice e' una cartella di prova solo sintetica.
MARKER = ".rq2_v2_synthetic_only"
MARKER_BYTES = b"RQ2_V2_SYNTHETIC_ONLY_NO_API_V0\n"
# Stati ammessi di uno stage: completato, output non valido, errore del fornitore, bloccato per dipendenza.
STATUSES = frozenset((
    "RECORDED_COMPLETE", "INVALID_OUTPUT", "PROVIDER_ERROR",
    "BLOCKED_DEPENDENCY",
))
# Chiavi vietate dentro i record: etichette, ground truth e punteggi non devono mai finire nell'archivio.
FORBIDDEN_KEYS = frozenset((
    "ground_truth", "ground_truth_reason", "scoring_points",
    "reference_fault_types", "true_fault_type", "true_label",
    "expected_fault_type", "fault_label", "ood_labels",
))


class RQ2V2StoreError(ValueError):
    """Rifiuta path, schema, provenance o artefatti sintetici incoerenti."""


def canonical(value) -> bytes:
    """Serializza un valore in JSON canonico (chiavi ordinate, senza spazi, UTF-8) e restituisce i byte.

    Solleva `RQ2V2StoreError` se il valore non e' serializzabile (per esempio contiene NaN o infinito) o se il
    risultato supera 2.000.000 di byte.
    """
    try:
        encoded = json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError, OverflowError) as exc:
        raise RQ2V2StoreError("Noncanonical JSON") from exc
    if len(encoded) > 2_000_000:
        raise RQ2V2StoreError("Synthetic record exceeds safety budget")
    return encoded


def digest(value) -> str:
    """Impronta SHA-256 (in esadecimale) della forma canonica del valore."""
    return hashlib.sha256(canonical(value)).hexdigest()


def reject_gt_keys(value) -> None:
    """Rifiuta (con `RQ2V2StoreError`) chiavi vietate in dizionari e liste annidati.

    Una chiave e' vietata se non e' una stringa o se, in minuscolo, e' in `FORBIDDEN_KEYS` (ground truth,
    etichette, punteggi).
    """
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str or key.lower() in FORBIDDEN_KEYS:
                raise RQ2V2StoreError("Forbidden scoring/GT key")
            reject_gt_keys(item)
    elif type(value) is list:
        for item in value:
            reject_gt_keys(item)


def synthetic_guard(data_dir: Path) -> None:
    """Rifiuta esplicitamente root reali e fonti OpenRCA; nessuna scrittura."""
    if not isinstance(data_dir, Path) or not data_dir.is_absolute():
        raise RQ2V2StoreError("Absolute pathlib.Path root required")
    if ".." in data_dir.parts or not data_dir.is_dir() or data_dir.is_symlink():
        raise RQ2V2StoreError("Unsafe/nonexistent data root")
    marker = data_dir / MARKER
    if marker.is_symlink() or not marker.is_file() or (
        marker.read_bytes() != MARKER_BYTES
    ):
        raise RQ2V2StoreError("Synthetic-only marker required")
    for forbidden in (
        data_dir / "Market.zip",
        data_dir / "data/processed",
        data_dir / "data/rq2",
        data_dir / "data/results",
    ):
        if forbidden.exists() or forbidden.is_symlink():
            raise RQ2V2StoreError("Real benchmark or frozen V1 path forbidden")
    for location in (
        data_dir / "data", data_dir / ROOT_RELATIVE,
        data_dir / CLAIMS_RELATIVE, data_dir / ARTIFACTS_RELATIVE,
    ):
        if location.is_symlink():
            raise RQ2V2StoreError("Symlink in V2 namespace")
        if location.exists() and not location.is_dir():
            raise RQ2V2StoreError("Non-directory in V2 namespace")


def write_exclusive(path: Path, value: dict) -> None:
    """Scrittura create-only O_EXCL, mai replace, rename o retry."""
    payload = canonical(value)
    if path.is_symlink() or path.exists():
        raise RQ2V2StoreError("Create-only: existing path")
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except OSError as exc:
        raise RQ2V2StoreError("Exclusive create failed") from exc
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
    except OSError:
        # Conserva ogni file parziale: non cancellarlo, non fare retry.
        raise


def read_canonical(path: Path) -> dict:
    """Legge un file JSON e lo restituisce come dizionario, solo se e' scritto proprio in forma canonica.

    Rifiuta link simbolici, file mancanti o piu' grandi di 2.000.000 di byte, JSON illeggibile, valori che non
    sono un dizionario e file i cui byte differiscono dalla forma canonica.
    """
    if path.is_symlink() or not path.is_file():
        raise RQ2V2StoreError("Invalid/missing stored file")
    if path.stat().st_size > 2_000_000:
        raise RQ2V2StoreError("Oversized stored file")
    try:
        raw = path.read_bytes()
        value = json.loads(raw)
    except (OSError, ValueError, UnicodeError, RecursionError) as exc:
        raise RQ2V2StoreError("Unreadable JSON") from exc
    if type(value) is not dict or canonical(value) != raw:
        raise RQ2V2StoreError("Noncanonical stored JSON")
    return value


def _parent_ids(stage_id: str) -> list[str]:
    """ID degli stage genitori: D non ne ha, C dipende da D, K dipende da C. Altre lettere: errore."""
    stem, stage = stage_id.rsplit(":", 1)
    if stage == "D":
        return []
    if stage == "C":
        return [stem + ":D"]
    if stage == "K":
        return [stem + ":C"]
    raise RQ2V2StoreError("Unplanned stage")


class RQ2V2SyntheticArtifactStore:
    """Nuova radice V2, ma solo fixture e nessuna autorizzazione API."""

    def __init__(self, *, data_dir: Path):
        """Apre l'archivio sulla radice sintetica `data_dir` (percorso assoluto) e ne verifica il contenuto."""
        self.data_dir = data_dir
        synthetic_guard(data_dir)
        self.root = data_dir / ARTIFACTS_RELATIVE
        # Costruttore read-only: non creare directory.
        self.audit_restart()

    def _preview(self, stage_id: str) -> dict:
        """Anteprima della destinazione V2 di uno stage; uno stage non pianificato o bloccato e' un errore."""
        synthetic_guard(self.data_dir)
        try:
            return preview_v2_destination(
                data_dir=self.data_dir, stage_id=stage_id
            )
        except RQ2V2IsolationError as exc:
            raise RQ2V2StoreError("Unplanned/locked stage ID") from exc

    def _path(self, stage_id: str) -> Path:
        """Percorso del file di record dello stage (il nome deriva dall'hash dell'ID, mai da testo del modello)."""
        return Path(self._preview(stage_id)["artifact_path_preview"])

    def load(self, *, stage_id: str) -> dict | None:
        """Legge e convalida il record di uno stage; restituisce None se non e' ancora stato salvato.

        Controlla: chiavi esatte, impronta del record e dell'artefatto, identita' (schema, protocollo, ID, modello,
        stato), dipendenze coerenti con gli stage genitori, coerenza tra stato e presenza di claim e artefatto
        (uno stage bloccato non ha ne' claim ne' risultato), assenza di chiavi di ground truth.
        Solleva `RQ2V2StoreError` al primo controllo che fallisce.
        """
        path = self._path(stage_id)
        if not path.exists() and not path.is_symlink():
            return None
        record = read_canonical(path)
        keys = {
            "schema", "protocol", "stage_id", "model_id", "status",
            "artifact", "artifact_sha256", "dependencies",
            "claim_sha256", "authorization", "record_sha256",
        }
        if set(record) != keys:
            raise RQ2V2StoreError("Stage record keys mismatch")
        core = {key: val for key, val in record.items()
                if key != "record_sha256"}
        if record["record_sha256"] != digest(core):
            raise RQ2V2StoreError("Stage record SHA mismatch")
        if (
            record["schema"] != VERSION
            or record["protocol"] != DRAFT_PROTOCOL
            or record["stage_id"] != stage_id
            or record["authorization"] != "NO_API_AUTHORITY"
            or record["status"] not in STATUSES
            or type(record["model_id"]) is not str
            or stage_id.split(":")[2] not in record["model_id"].lower()
            or type(record["artifact"]) is not dict
            or record["artifact_sha256"] != digest(record["artifact"])
            or type(record["dependencies"]) is not dict
            or set(record["dependencies"]) != set(_parent_ids(stage_id))
            or any(type(val) is not str or len(val) != 64
                   for val in record["dependencies"].values())
        ):
            raise RQ2V2StoreError("Stage record identity mismatch")
        if record["status"] == "BLOCKED_DEPENDENCY":
            if record["artifact"] or record["claim_sha256"] is not None:
                raise RQ2V2StoreError("Blocked stage must not have claim/output")
        elif (
            not record["artifact"] or type(record["claim_sha256"]) is not str
            or len(record["claim_sha256"]) != 64
        ):
            raise RQ2V2StoreError("Attempted stage missing claim/output")
        reject_gt_keys(record["artifact"])
        return record

    def audit_restart(self) -> dict:
        """Rilegge e verifica TUTTI i record presenti (sola lettura); restituisce un riepilogo con i contatori.

        Rifiuta file estranei nella cartella, nomi di file non pianificati, riferimenti ai genitori spezzati
        (impronta o modello diversi) e stati "bloccato" incoerenti con l'esito dei genitori.
        """
        synthetic_guard(self.data_dir)
        count = 0
        if self.root.exists():
            if not self.root.is_dir():
                raise RQ2V2StoreError("Invalid artifact root")
            for path in self.root.iterdir():
                if not path.name.startswith("V2_STAGE_") or (
                    len(path.name) != len("V2_STAGE_") + 64 + len(".json")
                ) or not path.name.endswith(".json"):
                    raise RQ2V2StoreError("Foreign file in V2 artifact root")
                record = read_canonical(path)
                sid = record.get("stage_id")
                if type(sid) is not str or self._path(sid) != path:
                    raise RQ2V2StoreError("Unplanned artifact filename")
                verified = self.load(stage_id=sid)
                for parent_id in _parent_ids(sid):
                    parent = self.load(stage_id=parent_id)
                    if parent is None or (
                        verified["dependencies"][parent_id] != parent["record_sha256"]
                    ) or parent["model_id"] != verified["model_id"]:
                        raise RQ2V2StoreError("Broken dependency provenance")
                parents = [self.load(stage_id=s) for s in _parent_ids(sid)]
                failed = bool(parents) and any(
                    parent["status"] != "RECORDED_COMPLETE" for parent in parents
                )
                if (verified["status"] == "BLOCKED_DEPENDENCY") != failed:
                    raise RQ2V2StoreError("Blocked dependency status mismatch")
                count += 1
        return {
            "store_version": VERSION, "stored_records": count,
            "can_execute_api": False, "can_execute_test": False,
            "automatic_retry": False,
        }

    def save(self, *, stage_id: str, model_id: str,
             status: str, artifact: dict, claim_sha256: str | None) -> dict:
        """Salva il record di uno stage in modo create-only; restituisce un breve riepilogo.

        Argomenti (per nome): `stage_id` ID dello stage, `model_id` ID esatto del modello, `status` uno degli
        `STATUSES`, `artifact` contenuto da archiviare (vuoto solo per uno stage bloccato), `claim_sha256` impronta
        del claim (None solo per uno stage bloccato).

        Passi: (1) controlli su modello, stato e artefatto, e rifiuto se lo stage e' gia' salvato; (2) legame con i
        genitori (devono esistere ed essere dello stesso modello), claim e assenza di ground truth; (3) lo stato deve
        corrispondere al contenuto osservato, senza reinterpretazioni; (4) costruzione del record con le impronte e
        scrittura esclusiva. Solleva `RQ2V2StoreError` al primo controllo che fallisce.
        """
        # --- 1. Controlli sui parametri (modello, stato, artefatto) e rifiuto se lo stage e' gia' salvato.
        preview = self._preview(stage_id)
        if (
            type(model_id) is not str or not model_id.strip()
            or preview["model"] not in model_id.lower()
            or type(status) is not str or status not in STATUSES
            or type(artifact) is not dict
        ):
            raise RQ2V2StoreError("Invalid model/status/artifact")
        if self.load(stage_id=stage_id) is not None:
            raise RQ2V2StoreError("Create-only: stage already stored")
        self.audit_restart()

        # --- 2. Dipendenze e claim: ogni genitore deve esistere ed essere dello stesso modello (se ne registra
        # l'impronta); lo stato "bloccato" vale solo se un genitore e' fallito; niente ground truth nell'artefatto.
        dependencies = {}
        for pid in _parent_ids(stage_id):
            parent = self.load(stage_id=pid)
            if parent is None or parent["model_id"] != model_id:
                raise RQ2V2StoreError("Missing/incompatible parent stage")
            dependencies[pid] = parent["record_sha256"]
        failed = bool(dependencies) and any(
            self.load(stage_id=pid)["status"] != "RECORDED_COMPLETE"
            for pid in dependencies
        )
        if (status == "BLOCKED_DEPENDENCY") != failed:
            raise RQ2V2StoreError("Blocked status must match parent outcome")
        if status == "BLOCKED_DEPENDENCY":
            if artifact or claim_sha256 is not None:
                raise RQ2V2StoreError("Blocked stage may not have output/claim")
        elif (
            not artifact or type(claim_sha256) is not str
            or len(claim_sha256) != 64
        ):
            raise RQ2V2StoreError("Attempted stage needs claim and artifact")
        reject_gt_keys(artifact)

        # --- 3. Coerenza tra stato e contenuto: D (run diagnostica) e C/K (risposta grezza o errore).
        # Lo status tecnico deve corrispondere al contenuto osservato.
        # Niente risultati inventati ne' reinterpretazioni post-hoc.
        if preview["stage"] == "D" and status != "BLOCKED_DEPENDENCY":
            if set(artifact) != {"diagnostic_run"}:
                raise RQ2V2StoreError("D artifact schema mismatch")
            run = artifact["diagnostic_run"]
            if type(run) is not dict:
                raise RQ2V2StoreError("D requires a run dictionary")
            error = run.get("error")
            if status == "PROVIDER_ERROR":
                if type(error) is not str or not error.strip():
                    raise RQ2V2StoreError("Provider failure requires a real error")
            else:
                if error is not None:
                    raise RQ2V2StoreError("Unexpected error in D output")
                try:
                    build_evidence_bundle(
                        run["tool_trajectory"], allowed_tool_names=ALLOWED_TOOLS
                    )
                except (KeyError, TypeError, ValueError):
                    valid_provenance = False
                else:
                    valid_provenance = True
                if (status == "RECORDED_COMPLETE") != valid_provenance:
                    raise RQ2V2StoreError("D status/provenance mismatch")

        if preview["stage"] in ("C", "K") and status != "BLOCKED_DEPENDENCY":
            if set(artifact) - {"raw_response", "provider_error"}:
                raise RQ2V2StoreError("Unexpected C/K artifact fields")
            raw = artifact.get("raw_response")
            provider_error = artifact.get("provider_error")
            if status == "PROVIDER_ERROR":
                if (
                    raw is not None or type(provider_error) is not str
                    or not provider_error.strip()
                ):
                    raise RQ2V2StoreError("Provider failure receipt required")
            else:
                if type(raw) is not str or provider_error is not None:
                    raise RQ2V2StoreError("C/K output or error mismatch")
                d_id = stage_id.rsplit(":", 1)[0] + ":D"
                d = self.load(stage_id=d_id)
                if d is None or d["status"] != "RECORDED_COMPLETE":
                    raise RQ2V2StoreError("C/K needs complete D evidence")
                run = d["artifact"]["diagnostic_run"]
                bundle = build_evidence_bundle(
                    run["tool_trajectory"], allowed_tool_names=ALLOWED_TOOLS
                )
                validator = (
                    validate_cause_probe if preview["stage"] == "C"
                    else validate_candidate_rule
                )
                try:
                    validator(raw, allowed_evidence_ids=evidence_ids(bundle))
                except (TypeError, ValueError):
                    valid_contract = False
                else:
                    valid_contract = True
                if (status == "RECORDED_COMPLETE") != valid_contract:
                    raise RQ2V2StoreError("C/K status/contract mismatch")
        # --- 4. Record finale con impronte; scrittura esclusiva (create-only), mai sovrascrittura.
        core = {
            "schema": VERSION, "protocol": DRAFT_PROTOCOL,
            "stage_id": stage_id, "model_id": model_id,
            "status": status, "artifact": artifact,
            "artifact_sha256": digest(artifact),
            "dependencies": dependencies,
            "claim_sha256": claim_sha256,
            "authorization": "NO_API_AUTHORITY",
        }
        result = {**core, "record_sha256": digest(core)}
        synthetic_guard(self.data_dir)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        write_exclusive(self._path(stage_id), result)
        return {"stage_id": stage_id, "status": status,
                "record_sha256": result["record_sha256"],
                "can_execute_api": False}
