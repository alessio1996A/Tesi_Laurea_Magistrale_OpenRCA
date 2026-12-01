# Guida al codice (`src/`)

Come orientarsi tra i moduli. Per l'elenco completo, con lo scopo di ogni file, la protezione da hash e lo
protezione da hash: [../docs/MAPPA_CODICE.md](../docs/MAPPA_CODICE.md). Il flusso di RQ1 e RQ2, passo per passo: [../docs/COME_FUNZIONA_IL_CODICE.md](../docs/COME_FUNZIONA_IL_CODICE.md).

I percorsi dei moduli compaiono nei record sperimentali e negli hash congelati: per questo non sono stati
rinominati né spostati, anche dove il nome è storico (`v2_*`, `rq2_v3_*`).

## Il flusso di un'esecuzione RQ1

1. **Configurazione**: `evaluation/experiment_config.py` definisce la variante (A0, A1, A1_8R,
   A1_8R_Planning, A1_PAVE), il caso e lo schema dei nomi. La conversione tra nomi attuali e ID storici è in
   `agent/variant_names.py`.
2. **Runner**: `evaluation/experiment_runner.py` legge il manifest dell'incidente *senza ground truth*,
   crea i cinque tool vincolati alla finestra ufficiale (`agent/tool_factory.py`, `agent/tools.py`) e lancia il
   grafo dell'agente.
3. **Harness** (tutte le varianti tranne A0), nella cartella `harness/`:
   - `anomaly_detector.py`, `metric_quality.py`, `preprocessor.py`: rilevatori deterministici di anomalie sulle
     metriche (mediana e MAD) e controllo di qualità delle serie;
   - `evidence_builder.py`, `evidence_selector.py`, `evidence_summarizer.py`, `unified_report.py`: costruzione,
     annotazione e riepilogo compatto delle evidenze, con un budget massimo di token;
   - `mesh_runtime_detector.py`, `signal_catalog.py`, `topology.py`: segnali di mesh/runtime e topologia nodo→container;
   - `rule_batch.py` e `rules/`: le otto regole diagnostiche (R01, R02, R06–R11);
   - `investigation_planner.py`: pianificatore deterministico delle verifiche mirate (A1_8R_Planning);
   - `structural_patterns.py`, `structural_temporal_verifier.py`, `observational_verifier.py`: contesto
     strutturale e temporale ispirato a PAVE (A1_PAVE).
4. **Agente**: `agent/graph_engine.py` (grafo ReAct-style di LangGraph per A0 e varianti senza planner) e
   `agent/verify_graph.py` (grafo con planner e verifica). Prompt in `agent/prompts.py`, modelli in
   `agent/model_factory.py`.
5. **Output**: `output/` contiene il contratto di diagnosi e la validazione dell'output per task. L'output non
   conforme viene rifiutato, mai riparato.
6. **Campagna e scoring**: `evaluation/evaluation20_preregister.py` (piano delle 300 esecuzioni),
   `evaluation/evaluation20_campaign.py` (esecuzione), poi lo scorer ufficiale OpenRCA fuori da questo
   repository. Le analisi finali sono in `evaluation/rq1_normalization.py` (risultati rispetto ad A0) e
   `evaluation/rq1_coverage_stratification.py` (effetto delle regole per copertura della classe di guasto).

## Il flusso RQ2 (dalla diagnosi alla regola)

| Passo | Moduli principali |
| --- | --- |
| Run D→C→K (180 stadi) | `rq2_v5_run_cli.py` (riga di comando), `rq2_v5_matrix_runner.py`, `rq2_v5_stage_executor.py`, `rq2_v5_retry.py`, `rq2_v5_response_normalization.py` |
| Contratti e prompt di C e K | `rq2_output_contracts.py`, `rq2_probe_adapter.py`, `rq2_stage_binding.py` |
| Controlli sul run | `rq2_k_run_audit.py`, `rq2_k_run_integrity.py`, `rq2_a_offline_scoring.py` |
| Lettura e catalogo delle regole candidate | `rq2_k_records.py`, `rq2_k_catalog.py`, `rq2_k_rule_inventory.py` |
| Verifica L1 (senza ground truth) | `rq2_k_l1_preflight.py`, `rq2_k_l1_protocol.py`, `rq2_k_rule_executor.py` |
| Verifica L2: L2a esegue la regola senza ground truth, L2b valuta con ground truth, in processi separati | `rq2_k_l2_execute.py`, `rq2_k_l2_scoring.py`, `rq2_k_rule_evaluation.py`, `rq2_rule_group_scorer.py` |
| Ablazione D→K (K senza il passo C) | `rq2_dk_ablation.py`, `rq2_dk_run_cli.py`, `rq2_dk_l1_l2.py` |

I moduli `rq2_v2_*`, `rq2_v3_*` e `rq2_v4_*` sono la preparazione del run: piani, registri a sola creazione
(*ledger*) e dispatcher disattivati di default. Sono conservati perché documentano le decisioni di protocollo e
perché i controlli del nucleo li richiedono; non fanno parte del percorso che produce i risultati finali.

Dallo stato finale sono stati rimossi 44 moduli che nessun risultato richiede (campagne RQ1 storiche, audit in
sola lettura, script manuali, prototipi e sonde RQ2 precedenti a V5) e i 36 file di test che li riguardavano. Il
codice resta nella cronologia git: per esempio `git show 386ba18:src/evaluation/paired_runner.py`.

## Test

`src/tests/` contiene i test offline dei moduli, compresi quelli di EVALUATION20, e tre script di supporto ai test
(`rq2_v2_sync_*_probe.py`, `rq2_v2_unified_release_dossier_offline.py`). Nessun test chiama un modello.
Comandi in [../README.md](../README.md), sezione 6.

## Regole da rispettare quando si modifica il codice

- **25 file sono protetti da un hash** e non vanno toccati nemmeno nei commenti (tra questi `agent/tools.py`,
  `agent/prompts.py`, `evaluation/experiment_runner.py`, i moduli `rq2_k_*`). L'elenco e gli SHA-256 sono in
  [../docs/COME_FUNZIONA_IL_CODICE.md](../docs/COME_FUNZIONA_IL_CODICE.md#5-i-file-bloccati-da-hash).
- Le classi Pydantic e le funzioni `@tool` non hanno docstring di proposito: la docstring verrebbe inviata
  al modello come descrizione dello schema o del tool.
- Dopo qualsiasi modifica: `python -m pytest` (i test controllano anche gli hash git dei file RQ1 bloccati).
