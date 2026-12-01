# Elenco dei moduli per gruppo

Input di `genera_mappa_codice.py`: da qui il generatore ricava i gruppi e i percorsi dei moduli di `src/`.
Origine: grafo degli import (`ast`) calcolato sul codice. L'elenco compare nell'appendice A del documento di consolidamento del
16 novembre 2026, conservato nell'archivio dell'autore; qui e' aggiornato dopo la pulizia del codice (44 moduli fuori dal nucleo
e 36 file di test rimossi, recuperabili dalla cronologia git: commit 386ba18).

## Appendice A — Moduli per gruppo

Fonte: grafo degli import (`ast`), 118 moduli non di test sotto `src/`. Colonne: righe, numero di moduli che lo
importano, presenza di un blocco `__main__`, numero di file di test che citano il nome del modulo. I moduli con importato-da 0 e senza
`__main__` non sono per questo inutili (le otto regole vengono caricate con `import_module`).

### A.1 Nucleo del codice finale (gruppo A, 104 moduli)

**Agente (grafi, prompt, tool)** (8 moduli, 2.617 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `agent/graph_engine.py` | 410 | 8 |  | 17 |
| `agent/model_factory.py` | 69 | 4 |  | 11 |
| `agent/prompts.py` | 170 | 2 | sì | 3 |
| `agent/rq2_v2_graph_engine.py` | 182 | 2 |  | 8 |
| `agent/tool_factory.py` | 207 | 1 |  | 0 |
| `agent/tools.py` | 918 | 4 |  | 20 |
| `agent/variant_names.py` | 102 | 3 |  | 2 |
| `agent/verify_graph.py` | 559 | 3 |  | 10 |

**Contratti di output** (4 moduli, 921 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `output/openrca_contract.py` | 192 | 7 |  | 4 |
| `output/structured_finalizer.py` | 286 | 1 |  | 2 |
| `output/v2_contract.py` | 209 | 3 |  | 2 |
| `output/v2_task_contract.py` | 234 | 3 |  | 5 |

**Harness (evidenze, regole, planner, verificatori)** (24 moduli, 7.366 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `harness/anomaly_detector.py` | 426 | 1 |  | 0 |
| `harness/evidence_builder.py` | 803 | 1 |  | 0 |
| `harness/evidence_selector.py` | 387 | 1 |  | 0 |
| `harness/evidence_summarizer.py` | 536 | 1 |  | 0 |
| `harness/investigation_planner.py` | 293 | 1 |  | 1 |
| `harness/mesh_runtime_detector.py` | 1115 | 1 |  | 0 |
| `harness/metric_quality.py` | 109 | 1 |  | 0 |
| `harness/observational_verifier.py` | 235 | 1 |  | 1 |
| `harness/preprocessor.py` | 123 | 1 |  | 0 |
| `harness/rule_batch.py` | 238 | 3 |  | 1 |
| `harness/rules/_node_rule_common.py` | 198 | 0 |  | 0 |
| `harness/rules/rule_container_cpu.py` | 187 | 0 |  | 1 |
| `harness/rules/rule_container_memory.py` | 252 | 0 |  | 1 |
| `harness/rules/rule_container_read_io.py` | 230 | 0 |  | 1 |
| `harness/rules/rule_node_cpu_load.py` | 30 | 0 |  | 1 |
| `harness/rules/rule_node_disk_space.py` | 27 | 0 |  | 1 |
| `harness/rules/rule_node_memory.py` | 26 | 0 |  | 1 |
| `harness/rules/rule_node_read_io.py` | 63 | 0 |  | 1 |
| `harness/rules/rule_node_write_io.py` | 60 | 0 |  | 1 |
| `harness/signal_catalog.py` | 522 | 3 |  | 0 |
| `harness/structural_patterns.py` | 125 | 1 |  | 0 |
| `harness/structural_temporal_verifier.py` | 405 | 1 |  | 8 |
| `harness/topology.py` | 89 | 1 |  | 0 |
| `harness/unified_report.py` | 887 | 1 |  | 0 |

**RQ1 e EVALUATION20 (runner, preregistrazione, coorti, audit finestre, OOD)** (12 moduli, 4.650 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/evaluation20_campaign.py` | 478 | 0 | sì | 1 |
| `evaluation/evaluation20_preflight.py` | 337 | 1 | sì | 2 |
| `evaluation/evaluation20_preregister.py` | 265 | 1 | sì | 3 |
| `evaluation/experiment_config.py` | 218 | 8 | sì | 15 |
| `evaluation/experiment_runner.py` | 1145 | 3 |  | 14 |
| `evaluation/ood_class_inventory.py` | 256 | 2 | sì | 2 |
| `evaluation/ood_holdout_preflight.py` | 169 | 2 | sì | 1 |
| `evaluation/rq1_coverage_stratification.py` | 435 | 1 | sì | 2 |
| `evaluation/rq1_normalization.py` | 411 | 0 | sì | 1 |
| `evaluation/v2_case_window_audit.py` | 218 | 9 | sì | 3 |
| `evaluation/v2_cohort_selector.py` | 452 | 1 | sì | 2 |
| `evaluation/v2_preregister.py` | 266 | 1 | sì | 1 |

**RQ2 K (esecutore, L1/L2, audit)** (11 moduli, 3.193 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_k_catalog.py` | 269 | 5 | sì | 5 |
| `evaluation/rq2_k_l1_preflight.py` | 465 | 3 | sì | 3 |
| `evaluation/rq2_k_l1_protocol.py` | 457 | 3 | sì | 3 |
| `evaluation/rq2_k_l2_execute.py` | 441 | 2 | sì | 2 |
| `evaluation/rq2_k_l2_scoring.py` | 280 | 1 | sì | 2 |
| `evaluation/rq2_k_records.py` | 92 | 5 |  | 1 |
| `evaluation/rq2_k_rule_evaluation.py` | 227 | 1 |  | 3 |
| `evaluation/rq2_k_rule_executor.py` | 301 | 3 |  | 4 |
| `evaluation/rq2_k_rule_inventory.py` | 107 | 1 | sì | 1 |
| `evaluation/rq2_k_run_audit.py` | 174 | 0 | sì | 1 |
| `evaluation/rq2_k_run_integrity.py` | 380 | 2 | sì | 2 |

**RQ2 V5 (run di discovery)** (5 moduli, 1.683 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_v5_matrix_runner.py` | 705 | 6 |  | 9 |
| `evaluation/rq2_v5_response_normalization.py` | 202 | 4 |  | 2 |
| `evaluation/rq2_v5_retry.py` | 94 | 4 |  | 2 |
| `evaluation/rq2_v5_run_cli.py` | 334 | 3 | sì | 3 |
| `evaluation/rq2_v5_stage_executor.py` | 348 | 1 |  | 3 |

**RQ2 catena V2 (piano unificato, ledger, release)** (11 moduli, 3.112 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_v2_ck_provider_transport_candidate.py` | 142 | 2 |  | 4 |
| `evaluation/rq2_v2_ck_text_extraction_candidate.py` | 84 | 5 |  | 9 |
| `evaluation/rq2_v2_unified_discovery_plan.py` | 273 | 10 |  | 14 |
| `evaluation/rq2_v2_unified_live_stage_preflight.py` | 220 | 4 |  | 2 |
| `evaluation/rq2_v2_unified_provenance_gate.py` | 130 | 6 |  | 4 |
| `evaluation/rq2_v2_unified_provider_result_adapter.py` | 313 | 4 |  | 4 |
| `evaluation/rq2_v2_unified_release_blueprint.py` | 259 | 3 |  | 13 |
| `evaluation/rq2_v2_unified_release_preflight.py` | 240 | 4 |  | 5 |
| `evaluation/rq2_v2_unified_scientific_ledger.py` | 961 | 8 |  | 11 |
| `evaluation/rq2_v2_unified_scientific_ledger_preflight.py` | 241 | 5 |  | 2 |
| `evaluation/rq2_v2_unified_scientific_release_contract.py` | 249 | 1 |  | 11 |

**RQ2 catena V3 (piano, ponte D, ricevute)** (5 moduli, 1.220 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_v3_ck_provenance_receipt_candidate.py` | 202 | 1 |  | 1 |
| `evaluation/rq2_v3_d_final_stream_candidate.py` | 198 | 3 |  | 2 |
| `evaluation/rq2_v3_d_runner_capture_candidate.py` | 167 | 3 |  | 3 |
| `evaluation/rq2_v3_scientific_receipt_adapter_candidate.py` | 422 | 1 |  | 1 |
| `evaluation/rq2_v3_unified_gtfree_discovery_plan.py` | 231 | 3 |  | 3 |

**RQ2 catena V4 (piano, contratti, ricevute)** (3 moduli, 656 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_v4_d_task_aware_contract.py` | 221 | 2 |  | 1 |
| `evaluation/rq2_v4_scientific_receipt_adapter_candidate.py` | 285 | 2 |  | 0 |
| `evaluation/rq2_v4_unified_gtfree_discovery_plan.py` | 150 | 3 |  | 2 |

**RQ2 moduli comuni (budget, contratti, bundle, probe, store)** (17 moduli, 4.919 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_budget_preflight.py` | 297 | 6 |  | 17 |
| `evaluation/rq2_ck_provider_transport.py` | 358 | 3 |  | 5 |
| `evaluation/rq2_discovery_claim_journal.py` | 292 | 1 |  | 2 |
| `evaluation/rq2_discovery_stage_recorder.py` | 466 | 1 |  | 2 |
| `evaluation/rq2_dryrun_plan.py` | 345 | 11 | sì | 7 |
| `evaluation/rq2_evidence_bundle.py` | 306 | 10 |  | 6 |
| `evaluation/rq2_kpi_formalizability_preflight.py` | 228 | 1 |  | 1 |
| `evaluation/rq2_model_factory.py` | 108 | 8 |  | 7 |
| `evaluation/rq2_output_contracts.py` | 297 | 10 |  | 9 |
| `evaluation/rq2_probe_adapter.py` | 231 | 10 |  | 10 |
| `evaluation/rq2_protocol_identity_preflight.py` | 223 | 2 | sì | 1 |
| `evaluation/rq2_provider_policy_source_audit.py` | 236 | 5 | sì | 7 |
| `evaluation/rq2_rule_group_scorer.py` | 188 | 1 |  | 3 |
| `evaluation/rq2_sdk_retry_mock_probe.py` | 275 | 2 | sì | 2 |
| `evaluation/rq2_stage_artifact_store.py` | 462 | 2 |  | 4 |
| `evaluation/rq2_stage_binding.py` | 325 | 16 |  | 4 |
| `evaluation/rq2_toolfree_fake_transport.py` | 282 | 1 |  | 2 |

**RQ2 D→K (ablazione) e scoring offline di A** (4 moduli, 1.827 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_a_offline_scoring.py` | 498 | 2 | sì | 1 |
| `evaluation/rq2_dk_ablation.py` | 439 | 2 |  | 3 |
| `evaluation/rq2_dk_l1_l2.py` | 678 | 0 | sì | 1 |
| `evaluation/rq2_dk_run_cli.py` | 212 | 0 | sì | 1 |

### A.2 Fuori dal nucleo, conservati (gruppo B, 14 moduli)

Nessun punto d'ingresso dei risultati finali li raggiunge, ma restano perche' un test dei moduli del nucleo li importa, un altro
modulo rimasto li importa, oppure il preflight di release (`SOURCE_PATHS`) ne calcola l'hash.

**Politica di valutazione per tipo di guasto e preflight D** (2 moduli, 422 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_fault_type_eval_policy.py` | 199 | 1 |  | 4 |
| `evaluation/rq2_source_bound_d_preflight.py` | 223 | 1 | sì | 1 |

**Dispatcher V2 e sonde LangChain** (6 moduli, 1.490 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_langchain_bridge_source_trace.py` | 154 | 2 | sì | 0 |
| `evaluation/rq2_langchain_fake_http_invoke.py` | 231 | 0 | sì | 3 |
| `evaluation/rq2_langchain_parameter_mock_probe.py` | 197 | 2 | sì | 4 |
| `evaluation/rq2_v2_unified_dispatcher_offline.py` | 327 | 1 |  | 1 |
| `evaluation/rq2_v2_unified_live_dispatcher.py` | 284 | 0 |  | 7 |
| `evaluation/rq2_v2_unified_single_stage_dispatcher.py` | 297 | 1 |  | 2 |

**Giornale sintetico V2 e archivio degli artefatti** (3 moduli, 951 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_v2_artifact_store.py` | 353 | 1 |  | 3 |
| `evaluation/rq2_v2_isolation_policy.py` | 100 | 1 |  | 1 |
| `evaluation/rq2_v2_unified_synthetic_journal.py` | 498 | 0 |  | 4 |

**Rubrica K e ledger del pilot Sonnet C** (3 moduli, 1.143 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_v2_k_quality_rubric.py` | 198 | 0 |  | 2 |
| `evaluation/rq2_v2_sonnet_c_contentblocks_v2.py` | 509 | 0 |  | 2 |
| `evaluation/rq2_v2_sonnet_pilot_ledger.py` | 436 | 1 |  | 0 |
