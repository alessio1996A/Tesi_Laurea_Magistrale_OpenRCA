# Dati sperimentali

Risultati finali degli esperimenti. I percorsi sono quelli che il codice legge e scrive (relativi alla radice del
progetto) e che citano le note tecniche. **Non vanno modificati né rinominati**: molti file sono a sola creazione e
hanno uno SHA-256 registrato accanto o nelle note.

I dati grezzi di OpenRCA (metriche, log, trace) non sono qui: `data/raw/` e `data/processed/` sono ignorati da git e
si riempiono scaricando il benchmark originale.

## RQ1: EVALUATION20

| Percorso | Contenuto | Prodotto da |
| --- | --- | --- |
| `results/evaluation20/openrca_harness_evaluation20_cross_model_v1/` | I 300 tentativi (20 incidenti × 3 modelli × 5 varianti). Per ogni tentativo tre file: `.json` (risposta, traiettoria dei tool, metriche), `.claim.json` (registrazione a sola creazione prima dell'esecuzione) e `.sha256.json` | `evaluation/evaluation20_campaign.py` |
| `results/scoring/evaluation20/` | Punteggio ufficiale OpenRCA dei 300 tentativi (scorer Microsoft, commit `2a481ae63cb045c3eadbeca9eddaa10ec1151979`) e relativo SHA-256 | scorer esterno |
| `rq1_normalization_v1/` | Risultati normalizzati rispetto ad A0: medie di cella, multipli, intervalli di confidenza (`normalization.json`, `normalization_tables.md`) | `evaluation/rq1_normalization.py` |
| `rq1_coverage_v1/` | Effetto delle regole per copertura della classe di guasto (`strata.json`, `strata_v2.json`, `separation.json`) | `evaluation/rq1_coverage_stratification.py` |

## RQ2: dalla diagnosi alla regola

| Percorso | Contenuto | Prodotto da |
| --- | --- | --- |
| `rq2/` | Release dei dati di discovery (4 incidenti, 4 classi di guasto) | |
| `rq2_v5_format_fair_v1/` | Run D→C→K: `manifest_v1.json`, `records/` (un record per stadio) e `claims/` | `evaluation/rq2_v5_run_cli.py` |
| `rq2_a_offline_v1/` | Punteggio offline degli stadi D e C e testi liberi di C (`report.json`, `testo_libero_D_C.csv`) | `evaluation/rq2_a_offline_scoring.py` |
| `rq2_k_testo_v1/` | Testi degli stadi K in forma tabellare | |
| `rq2_k_catalog_v1/` | Catalogo dei KPI misurato sui soli incidenti di discovery | `evaluation/rq2_k_catalog.py` |
| `rq2_k_freeze_v1/` | Protocollo L1/L2 congelato prima della verifica (`freeze.json`) e addendum L2 (`l2_addendum.json`) | `evaluation/rq2_k_l1_protocol.py`, `evaluation/rq2_k_l2_execute.py` |
| `rq2_k_l1_v1/` | Verifica L1 (senza ground truth) delle 8 candidate (`l1_report.json`) | `evaluation/rq2_k_l1_protocol.py` |
| `rq2_k_l2_v1/` | Verifica L2: decisioni (`l2a_decisions.json`) e valutazione con ground truth (`l2b_evaluation.json`) | `evaluation/rq2_k_l2_execute.py`, `rq2_k_l2_scoring.py` |
| `rq2_dk_ablation_v1/` | Ablazione D→K (K senza il passo C): `manifest_dk_v1.json`, `records/`, `claims/` | `evaluation/rq2_dk_run_cli.py` |
| `rq2_dk_l1_l2_v1/` | Verifica L1 delle 8 candidate dell'ablazione (`l1_report_dk.json`) | `evaluation/rq2_dk_l1_l2.py` |

I risultati commentati sono nella [sintesi del progetto](../docs/Sintesi_progetto_OpenRCA.pdf) e nelle
[note tecniche](../docs/note_tecniche/INDICE_DOCUMENTAZIONE.md).
