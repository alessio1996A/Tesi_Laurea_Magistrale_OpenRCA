# Elenco dei moduli per gruppo

Input di `genera_mappa_codice.py`: da qui il generatore ricava i gruppi e i percorsi dei moduli di `src/`.
Origine: grafo degli import (`ast`) calcolato sul codice finale; lo stesso elenco compare nell appendice A del documento di
consolidamento del 16 novembre 2026, conservato nell archivio dell autore.

## Appendice A — Moduli per gruppo

Fonte: grafo degli import (`ast`), 156 moduli non di test sotto `src/`. Colonne: righe di codice, numero di moduli che lo
importano, presenza di un blocco `__main__`, numero di file di test che citano il nome del modulo. I moduli con importato-da 0 e senza
`__main__` non sono per questo inutili (le otto regole vengono caricate con `import_module`).

### A.1 Nucleo del codice finale (gruppo A, 98 moduli)

**Agente (grafi, prompt, tool)** (8 moduli, 2.479 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `agent/graph_engine.py` | 410 | 10 |  | 19 |
| `agent/model_factory.py` | 69 | 6 |  | 12 |
| `agent/prompts.py` | 170 | 3 | sì | 3 |
| `agent/rq2_v2_graph_engine.py` | 158 | 3 |  | 10 |
| `agent/tool_factory.py` | 207 | 1 |  | 0 |
| `agent/tools.py` | 918 | 4 |  | 23 |
| `agent/variant_names.py` | 82 | 4 |  | 2 |
| `agent/verify_graph.py` | 465 | 4 |  | 10 |

**Contratti di output** (4 moduli, 783 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `output/openrca_contract.py` | 150 | 10 |  | 5 |
| `output/structured_finalizer.py` | 232 | 2 |  | 2 |
| `output/v2_contract.py` | 167 | 5 |  | 3 |
| `output/v2_task_contract.py` | 234 | 5 |  | 6 |

**Harness (evidenze, regole, planner, verificatori)** (24 moduli, 6.557 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `harness/anomaly_detector.py` | 385 | 1 |  | 0 |
| `harness/evidence_builder.py` | 803 | 1 |  | 0 |
| `harness/evidence_selector.py` | 347 | 1 |  | 0 |
| `harness/evidence_summarizer.py` | 496 | 1 |  | 0 |
| `harness/investigation_planner.py` | 251 | 1 |  | 1 |
| `harness/mesh_runtime_detector.py` | 972 | 1 |  | 0 |
| `harness/metric_quality.py` | 84 | 1 |  | 0 |
| `harness/observational_verifier.py` | 201 | 2 |  | 1 |
| `harness/preprocessor.py` | 101 | 1 |  | 0 |
| `harness/rule_batch.py` | 204 | 3 |  | 1 |
| `harness/rules/_node_rule_common.py` | 124 | 0 |  | 0 |
| `harness/rules/rule_container_cpu.py` | 187 | 0 |  | 1 |
| `harness/rules/rule_container_memory.py` | 214 | 0 |  | 1 |
| `harness/rules/rule_container_read_io.py` | 192 | 0 |  | 1 |
| `harness/rules/rule_node_cpu_load.py` | 12 | 0 |  | 1 |
| `harness/rules/rule_node_disk_space.py` | 16 | 0 |  | 1 |
| `harness/rules/rule_node_memory.py` | 12 | 0 |  | 1 |
| `harness/rules/rule_node_read_io.py` | 56 | 0 |  | 1 |
| `harness/rules/rule_node_write_io.py` | 52 | 0 |  | 1 |
| `harness/signal_catalog.py` | 522 | 3 |  | 0 |
| `harness/structural_patterns.py` | 99 | 1 |  | 0 |
| `harness/structural_temporal_verifier.py` | 354 | 2 |  | 8 |
| `harness/topology.py` | 67 | 1 |  | 0 |
| `harness/unified_report.py` | 806 | 1 |  | 0 |

**RQ1 e EVALUATION20 (runner, preregistrazione, coorti, audit finestre, OOD)** (10 moduli, 3.515 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/evaluation20_campaign.py` | 478 | 0 | sì | 1 |
| `evaluation/evaluation20_preflight.py` | 247 | 1 | sì | 2 |
| `evaluation/evaluation20_preregister.py` | 265 | 1 | sì | 3 |
| `evaluation/experiment_config.py` | 218 | 17 | sì | 16 |
| `evaluation/experiment_runner.py` | 1145 | 12 |  | 18 |
| `evaluation/ood_class_inventory.py` | 256 | 4 | sì | 2 |
| `evaluation/ood_holdout_preflight.py` | 169 | 4 | sì | 1 |
| `evaluation/v2_case_window_audit.py` | 218 | 14 | sì | 3 |
| `evaluation/v2_cohort_selector.py` | 329 | 3 | sì | 2 |
| `evaluation/v2_preregister.py` | 190 | 3 | sì | 2 |

**RQ2 K (esecutore, L1/L2, audit)** (11 moduli, 3.023 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_k_catalog.py` | 269 | 4 | sì | 4 |
| `evaluation/rq2_k_l1_preflight.py` | 465 | 2 | sì | 2 |
| `evaluation/rq2_k_l1_protocol.py` | 457 | 2 | sì | 2 |
| `evaluation/rq2_k_l2_execute.py` | 441 | 1 | sì | 1 |
| `evaluation/rq2_k_l2_scoring.py` | 280 | 0 | sì | 1 |
| `evaluation/rq2_k_records.py` | 92 | 3 |  | 1 |
| `evaluation/rq2_k_rule_evaluation.py` | 227 | 1 |  | 3 |
| `evaluation/rq2_k_rule_executor.py` | 301 | 3 |  | 3 |
| `evaluation/rq2_k_rule_inventory.py` | 70 | 0 | sì | 1 |
| `evaluation/rq2_k_run_audit.py` | 124 | 0 | sì | 1 |
| `evaluation/rq2_k_run_integrity.py` | 297 | 1 | sì | 2 |

**RQ2 V5 (run di discovery)** (5 moduli, 1.331 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_v5_matrix_runner.py` | 545 | 3 |  | 6 |
| `evaluation/rq2_v5_response_normalization.py` | 161 | 2 |  | 2 |
| `evaluation/rq2_v5_retry.py` | 94 | 2 |  | 2 |
| `evaluation/rq2_v5_run_cli.py` | 259 | 2 | sì | 3 |
| `evaluation/rq2_v5_stage_executor.py` | 272 | 1 |  | 3 |

**RQ2 catena V2 (piano unificato, ledger, release)** (11 moduli, 2.590 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_v2_ck_provider_transport_candidate.py` | 107 | 3 |  | 5 |
| `evaluation/rq2_v2_ck_text_extraction_candidate.py` | 61 | 6 |  | 10 |
| `evaluation/rq2_v2_unified_discovery_plan.py` | 229 | 12 |  | 16 |
| `evaluation/rq2_v2_unified_live_stage_preflight.py` | 220 | 5 |  | 2 |
| `evaluation/rq2_v2_unified_provenance_gate.py` | 130 | 6 |  | 4 |
| `evaluation/rq2_v2_unified_provider_result_adapter.py` | 250 | 5 |  | 5 |
| `evaluation/rq2_v2_unified_release_blueprint.py` | 211 | 3 |  | 13 |
| `evaluation/rq2_v2_unified_release_preflight.py` | 208 | 5 |  | 6 |
| `evaluation/rq2_v2_unified_scientific_ledger.py` | 783 | 17 |  | 17 |
| `evaluation/rq2_v2_unified_scientific_ledger_preflight.py` | 188 | 12 |  | 2 |
| `evaluation/rq2_v2_unified_scientific_release_contract.py` | 203 | 1 |  | 11 |

**RQ2 catena V3 (piano, ponte D, ricevute)** (5 moduli, 999 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_v3_ck_provenance_receipt_candidate.py` | 164 | 2 |  | 2 |
| `evaluation/rq2_v3_d_final_stream_candidate.py` | 162 | 3 |  | 3 |
| `evaluation/rq2_v3_d_runner_capture_candidate.py` | 134 | 5 |  | 4 |
| `evaluation/rq2_v3_scientific_receipt_adapter_candidate.py` | 345 | 3 |  | 3 |
| `evaluation/rq2_v3_unified_gtfree_discovery_plan.py` | 194 | 8 |  | 8 |

**RQ2 catena V4 (piano, contratti, ricevute)** (3 moduli, 533 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_v4_d_task_aware_contract.py` | 181 | 4 |  | 3 |
| `evaluation/rq2_v4_scientific_receipt_adapter_candidate.py` | 234 | 3 |  | 1 |
| `evaluation/rq2_v4_unified_gtfree_discovery_plan.py` | 118 | 6 |  | 5 |

**RQ2 moduli comuni (budget, contratti, bundle, probe, store)** (17 moduli, 4.058 righe)

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_budget_preflight.py` | 244 | 9 |  | 18 |
| `evaluation/rq2_ck_provider_transport.py` | 295 | 5 |  | 6 |
| `evaluation/rq2_discovery_claim_journal.py` | 251 | 4 |  | 5 |
| `evaluation/rq2_discovery_stage_recorder.py` | 390 | 3 |  | 2 |
| `evaluation/rq2_dryrun_plan.py` | 283 | 17 | sì | 8 |
| `evaluation/rq2_evidence_bundle.py` | 255 | 14 |  | 10 |
| `evaluation/rq2_kpi_formalizability_preflight.py` | 188 | 4 |  | 1 |
| `evaluation/rq2_model_factory.py` | 81 | 14 |  | 7 |
| `evaluation/rq2_output_contracts.py` | 239 | 14 |  | 10 |
| `evaluation/rq2_probe_adapter.py` | 194 | 14 |  | 12 |
| `evaluation/rq2_protocol_identity_preflight.py` | 181 | 4 | sì | 1 |
| `evaluation/rq2_provider_policy_source_audit.py` | 185 | 10 | sì | 11 |
| `evaluation/rq2_rule_group_scorer.py` | 188 | 1 |  | 3 |
| `evaluation/rq2_sdk_retry_mock_probe.py` | 207 | 3 | sì | 2 |
| `evaluation/rq2_stage_artifact_store.py` | 387 | 2 |  | 4 |
| `evaluation/rq2_stage_binding.py` | 260 | 20 |  | 5 |
| `evaluation/rq2_toolfree_fake_transport.py` | 230 | 1 |  | 2 |

### A.2 Campagne e audit RQ1 storici (gruppo B1)

9 moduli, 2.852 righe.

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/claude_development_campaign.py` | 602 | 1 | sì | 1 |
| `evaluation/claude_development_freeze.py` | 97 | 0 | sì | 1 |
| `evaluation/paired_cohort.py` | 179 | 2 |  | 2 |
| `evaluation/paired_runner.py` | 417 | 1 |  | 1 |
| `evaluation/paired_st_cohort.py` | 180 | 1 | sì | 1 |
| `evaluation/paired_st_runner.py` | 428 | 1 |  | 0 |
| `evaluation/v2_campaign_runner.py` | 416 | 0 | sì | 1 |
| `evaluation/v2_frozen_prediction_audit.py` | 343 | 0 | sì | 1 |
| `harness/hypothesis_coverage_audit.py` | 190 | 1 |  | 1 |

### A.3 Audit e preflight in sola lettura (gruppo B2)

12 moduli, 2.379 righe.

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/ood_dependency_sensitivity.py` | 161 | 0 | sì | 1 |
| `evaluation/ood_source_schema_audit.py` | 98 | 0 | sì | 1 |
| `evaluation/rq2_development_kpi_audit.py` | 307 | 1 | sì | 1 |
| `evaluation/rq2_discovery_prereg_readiness.py` | 198 | 0 | sì | 0 |
| `evaluation/rq2_fault_type_eval_policy.py` | 199 | 0 |  | 4 |
| `evaluation/rq2_historical_trajectory_audit.py` | 138 | 0 | sì | 1 |
| `evaluation/rq2_partition_preview.py` | 158 | 0 | sì | 1 |
| `evaluation/rq2_partition_preview_v1.py` | 256 | 0 | sì | 1 |
| `evaluation/rq2_q045_development_log_audit.py` | 269 | 0 | sì | 1 |
| `evaluation/rq2_source_bound_d_preflight.py` | 223 | 2 | sì | 2 |
| `evaluation/rq2_v1_gemini_readonly_audit.py` | 206 | 0 | sì | 1 |
| `evaluation/rq2_v5_fence_audit_readonly.py` | 166 | 0 | sì | 0 |

### A.4 Script manuali una tantum (gruppo C1)

5 moduli, 414 righe.

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/manual_offline_real_evidence_audit.py` | 141 | 0 |  | 0 |
| `evaluation/manual_paired_batch.py` | 73 | 0 | sì | 0 |
| `evaluation/manual_paired_st_batch.py` | 73 | 0 | sì | 0 |
| `evaluation/manual_preregister_dev.py` | 69 | 0 | sì | 0 |
| `evaluation/manual_smoke_structured_gemini.py` | 58 | 0 | sì | 0 |

### A.5 RQ2 pre-V5: ledger, dispatcher, pilot, sonde, prototipi (gruppo C2)

32 moduli, 9.707 righe.

| Modulo | Righe | Importato da | `__main__` | File di test |
|---|---:|---:|:-:|---:|
| `evaluation/rq2_discovery_d_provider_transport.py` | 173 | 0 |  | 1 |
| `evaluation/rq2_fake_discovery_driver.py` | 190 | 0 |  | 2 |
| `evaluation/rq2_langchain_bridge_source_trace.py` | 154 | 2 | sì | 0 |
| `evaluation/rq2_langchain_fake_http_invoke.py` | 231 | 0 | sì | 3 |
| `evaluation/rq2_langchain_parameter_mock_probe.py` | 197 | 2 | sì | 4 |
| `evaluation/rq2_mock_journal.py` | 326 | 1 |  | 2 |
| `evaluation/rq2_mock_pipeline_integration.py` | 175 | 0 |  | 1 |
| `evaluation/rq2_q045_warning_detector_synthetic.py` | 164 | 1 |  | 1 |
| `evaluation/rq2_v2_artifact_store.py` | 353 | 2 |  | 5 |
| `evaluation/rq2_v2_claim_journal.py` | 207 | 0 |  | 2 |
| `evaluation/rq2_v2_isolation_policy.py` | 100 | 2 |  | 3 |
| `evaluation/rq2_v2_k_quality_rubric.py` | 198 | 0 |  | 2 |
| `evaluation/rq2_v2_sonnet_c_contentblocks_v2.py` | 509 | 2 |  | 2 |
| `evaluation/rq2_v2_sonnet_c_sourcebound.py` | 459 | 0 |  | 1 |
| `evaluation/rq2_v2_sonnet_k_single_live.py` | 399 | 0 |  | 1 |
| `evaluation/rq2_v2_sonnet_k_sourcebound_preview.py` | 199 | 1 |  | 1 |
| `evaluation/rq2_v2_sonnet_pilot_driver.py` | 201 | 0 |  | 1 |
| `evaluation/rq2_v2_sonnet_pilot_ledger.py` | 436 | 5 |  | 1 |
| `evaluation/rq2_v2_unified_dispatcher_offline.py` | 327 | 1 |  | 1 |
| `evaluation/rq2_v2_unified_live_dispatcher.py` | 284 | 0 |  | 7 |
| `evaluation/rq2_v2_unified_single_stage_dispatcher.py` | 297 | 1 |  | 2 |
| `evaluation/rq2_v2_unified_synthetic_journal.py` | 498 | 0 |  | 4 |
| `evaluation/rq2_v3_offline_provenance_journal_prototype.py` | 302 | 0 |  | 1 |
| `evaluation/rq2_v3_scientific_ledger.py` | 559 | 1 |  | 2 |
| `evaluation/rq2_v3_scientific_live_stage_preflight.py` | 479 | 2 |  | 1 |
| `evaluation/rq2_v3_scientific_single_stage_dispatcher.py` | 372 | 0 |  | 1 |
| `evaluation/rq2_v3_scientific_source_inventory.py` | 272 | 3 |  | 2 |
| `evaluation/rq2_v3_scientific_source_release_gate.py` | 294 | 2 |  | 1 |
| `evaluation/rq2_v4_scientific_ledger.py` | 561 | 1 |  | 2 |
| `evaluation/rq2_v4_scientific_single_stage_dispatcher.py` | 373 | 0 |  | 1 |
| `evaluation/rq2_v4_scientific_source_inventory.py` | 133 | 1 |  | 1 |
| `evaluation/rq2_v4_scientific_source_release_gate.py` | 285 | 1 |  | 2 |

