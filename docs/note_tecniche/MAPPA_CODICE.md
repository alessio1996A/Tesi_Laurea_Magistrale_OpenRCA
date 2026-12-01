# Mappa del codice

Generata da `tools/refactoring/genera_mappa_codice.py` a partire da `tools/refactoring/elenco_moduli.md`.
Non modificare a mano: si rigenera con lo stesso comando.

## Come leggere questa mappa

- I moduli sono divisi in **gruppi** secondo il grafo degli import dai punti d'ingresso che hanno prodotto i risultati.
  Il gruppo A e' il nucleo. Il gruppo B raccoglie i moduli che nessun punto d'ingresso raggiunge, ma che un test del nucleo,
  un altro modulo rimasto o il preflight di release (che ne calcola l'hash) richiedono: per questo restano.
  Il codice delle campagne storiche, degli audit e delle prove preliminari e' stato rimosso dallo stato finale e si recupera
  dalla cronologia git (commit 386ba18). I percorsi dei moduli rimasti non sono stati spostati ne' rinominati: compaiono nei record e negli hash.
- **Protezione**: alcuni file sono verificati da un hash (SHA-256 congelati in `tools/refactoring/controlla_solo_commenti.py`; hash git dei sorgenti RQ1 in
  `evaluation/rq2_protocol_identity_preflight.py`). Cambiare anche un solo carattere, commenti compresi, fa fallire quei controlli:
  restano com'erano, anche se i loro commenti sono in inglese o in italiano misto.
- **Commenti**: "completo" = commenti e docstring in italiano e nessuna funzione senza docstring; "da fare" = c'e' ancora
  almeno un blocco probabilmente inglese o una funzione senza docstring (la lingua e' stimata con un'euristica).
  Le classi Pydantic e le funzioni `@tool` non hanno docstring di proposito: la docstring verrebbe inviata al modello.
- Verifica del refactoring: `python tools/refactoring/controlla_solo_commenti.py --base <riferimento git>` dimostra che, rispetto
  al riferimento, sono cambiati solo commenti e docstring (albero sintattico identico) e che nessun file protetto e' stato toccato.

## Riepilogo

| Gruppo | Moduli | Bloccati da hash | Commenti completi | Da fare |
|---|---:|---:|---:|---:|
| A. Nucleo del codice finale | 104 | 25 | 74 | 5 |
| B. Fuori dal nucleo, conservati perche' richiesti da test o preflight | 14 | 0 | 0 | 14 |

## A. Nucleo del codice finale (da mantenere e documentare)

**Agente (grafi, prompt, tool)**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `agent/graph_engine.py` | 410 | Grafo LangGraph ReAct-style per A0 e varianti con harness senza planner. | hash git RQ1 | bloccato |
| `agent/model_factory.py` | 69 | Factory isolata dei provider LLM per OpenRCA. | hash git RQ1 | bloccato |
| `agent/prompts.py` | 170 | (nessuna docstring di modulo) | hash git RQ1 | bloccato |
| `agent/rq2_v2_graph_engine.py` | 182 | Esecutore diagnostico sperimentale RQ2-V2: sola provenance dei tool. | - | completo |
| `agent/tool_factory.py` | 207 | (nessuna docstring di modulo) | hash git RQ1 | bloccato |
| `agent/tools.py` | 918 | (nessuna docstring di modulo) | SHA-256 congelato + hash git RQ1 | bloccato |
| `agent/variant_names.py` | 102 | Nomenclatura delle varianti OpenRCA e lettura degli esperimenti storici. | - | completo |
| `agent/verify_graph.py` | 559 | Variante LangGraph A1_VERIFY: esplorazione, verifiche mirate, finale. | - | completo |

**Contratti di output**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `output/openrca_contract.py` | 192 | Contratto canonico di diagnosi RCA, indipendente dal provider LLM. | - | completo |
| `output/structured_finalizer.py` | 286 | Finalizzazione OpenRCA strutturata, indipendente dal provider. | - | completo |
| `output/v2_contract.py` | 209 | Contratto di output OpenRCA V2 — SOLO validazione, mai riparazione. | - | completo |
| `output/v2_task_contract.py` | 234 | Validazione OpenRCA V2.4 task-aware, SENZA lettura di etichette. | hash git RQ1 | bloccato |

**Harness (evidenze, regole, planner, verificatori)**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `harness/anomaly_detector.py` | 426 | Rilevatori deterministici di anomalie sulle serie temporali delle metriche (mediana e MAD). | - | completo |
| `harness/evidence_builder.py` | 803 | (nessuna docstring di modulo) | hash git RQ1 | bloccato |
| `harness/evidence_selector.py` | 387 | Annotazione della qualità delle evidenze A1-v2 (passo intermedio tra rilevatori e riepilogo). | - | completo |
| `harness/evidence_summarizer.py` | 536 | Riepilogo compatto delle evidenze annotate: aggregazione e selezione con un budget massimo. | - | completo |
| `harness/investigation_planner.py` | 293 | Pianificatore deterministico delle verifiche mirate prima della diagnosi. | - | completo |
| `harness/mesh_runtime_detector.py` | 1115 | Rilevatore preliminare di evidenze Mesh/Runtime per A1. | - | completo |
| `harness/metric_quality.py` | 109 | Controllo di qualità delle serie temporali (metriche) di OpenRCA. | - | completo |
| `harness/observational_verifier.py` | 235 | Primo gate osservativo per la verifica PAVE-inspired. | - | completo |
| `harness/preprocessor.py` | 123 | Statistiche descrittive delle metriche OpenRCA in una finestra temporale. | - | completo |
| `harness/rule_batch.py` | 238 | Adattatore delle otto regole diagnostiche deterministiche R01–R11. | - | completo |
| `harness/rules/_node_rule_common.py` | 198 | Rilevatore comune, deterministico e offline, di anomalie sulla telemetria dei NODI (OpenRCA Market). | - | completo |
| `harness/rules/rule_container_cpu.py` | 187 | R01 - ipotesi preliminare di 'container CPU load' (OpenRCA Market). | hash git RQ1 | bloccato |
| `harness/rules/rule_container_memory.py` | 252 | R02 - ipotesi esplorativa di 'container memory load' (OpenRCA Market). | - | completo |
| `harness/rules/rule_container_read_io.py` | 230 | R06 - candidato 'container read I/O load' per OpenRCA Market. | - | completo |
| `harness/rules/rule_node_cpu_load.py` | 30 | R07 - carico di CPU del nodo (classe candidata "node CPU load"). | - | completo |
| `harness/rules/rule_node_disk_space.py` | 27 | R11 - consumo di SPAZIO su disco del nodo (classe "node disk space consumption"), NON I/O di lettura/scrittur... | - | completo |
| `harness/rules/rule_node_memory.py` | 26 | R08 - consumo di memoria del nodo (classe candidata "node memory consumption"). | - | completo |
| `harness/rules/rule_node_read_io.py` | 63 | R09 - Consumo di I/O di lettura del disco di un nodo (classe "node disk read I/O consumption"). | - | completo |
| `harness/rules/rule_node_write_io.py` | 60 | R10 - Consumo di I/O di scrittura del disco di un nodo (classe "node disk write I/O consumption"). | - | completo |
| `harness/signal_catalog.py` | 522 | (nessuna docstring di modulo) | hash git RQ1 | bloccato |
| `harness/structural_patterns.py` | 125 | Raggruppamento di anomalie vicine nel tempo sullo stesso componente. | - | completo |
| `harness/structural_temporal_verifier.py` | 405 | Controlli strutturali e temporali sulle evidenze RCA (PAVE-inspired v1). | - | completo |
| `harness/topology.py` | 89 | Topologia nodo -> container ricavata dai nomi dei componenti ('cmdb_id') di OpenRCA. | - | completo |
| `harness/unified_report.py` | 887 | Report unificato delle evidenze: un unico elenco compatto, con un budget globale, da dare all'agente. | - | completo |

**RQ1 e EVALUATION20 (runner, preregistrazione, coorti, audit finestre, OOD)**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/evaluation20_campaign.py` | 478 | Safe evaluation20 campaign runner (300 planned runs). | hash git RQ1 | bloccato |
| `evaluation/evaluation20_preflight.py` | 337 | OpenRCA Market: audit GT-free per 20 nuovi incidenti EVALUATION. | - | completo |
| `evaluation/evaluation20_preregister.py` | 265 | Preregistrazione create-only delle 300 run EVALUATION20, senza API. | hash git RQ1 | bloccato |
| `evaluation/experiment_config.py` | 218 | (nessuna docstring di modulo) | hash git RQ1 | bloccato |
| `evaluation/experiment_runner.py` | 1145 | (nessuna docstring di modulo) | hash git RQ1 | bloccato |
| `evaluation/ood_class_inventory.py` | 256 | Controlled label inventory for phase-2 OOD cases. Evaluation-only, NOT agent code. | SHA-256 congelato | bloccato |
| `evaluation/ood_holdout_preflight.py` | 169 | Inventario OOD preliminare, GT-free, in sola lettura. | SHA-256 congelato | bloccato |
| `evaluation/rq1_coverage_stratification.py` | 435 | RQ1 esplorativo: l'effetto delle otto regole, per copertura della classe del guasto. | - | da fare (EN 0, senza docstring 13) |
| `evaluation/rq1_normalization.py` | 411 | RQ1: risultati di EVALUATION20 normalizzati rispetto ad A0 (richiesta del relatore, 19 novembre). | - | da fare (EN 0, senza docstring 9) |
| `evaluation/v2_case_window_audit.py` | 218 | Audit in sola lettura delle finestre degli esperimenti V1. | SHA-256 congelato | bloccato |
| `evaluation/v2_cohort_selector.py` | 452 | V2.5: proposta riproducibile di una NUOVA coorte GT-free, solo development. | - | completo |
| `evaluation/v2_preregister.py` | 266 | V2.6: prepara un piano preregistrato per 40 run, nessuna chiamata LLM. | - | completo |

**RQ2 K (esecutore, L1/L2, audit)**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/rq2_k_catalog.py` | 269 | RQ2-K: catalogo dei KPI misurato sui SOLI incidenti discovery (sola lettura). | SHA-256 congelato | bloccato |
| `evaluation/rq2_k_l1_preflight.py` | 465 | RQ2-K: preflight L1 delle regole candidate (GT-FREE, solo lettura). | SHA-256 congelato | bloccato |
| `evaluation/rq2_k_l1_protocol.py` | 457 | RQ2-K: congelamento del protocollo L1/L2 e run L1 sui 4 incidenti di discovery. | SHA-256 congelato | bloccato |
| `evaluation/rq2_k_l2_execute.py` | 441 | RQ2-K L2a: esecuzione della regola congelata sui gruppi temporali dei sigillati, SENZA ground truth. | SHA-256 congelato | bloccato |
| `evaluation/rq2_k_l2_scoring.py` | 280 | RQ2-K L2b: valutazione CON ground truth delle decisioni L2a. Processo SEPARATO da L2a. | SHA-256 congelato | bloccato |
| `evaluation/rq2_k_records.py` | 92 | RQ2-K: lettura delle regole K dai record V5 (sola lettura, nessuna etichetta). | SHA-256 congelato | bloccato |
| `evaluation/rq2_k_rule_evaluation.py` | 227 | RQ2-K: valutazione CON riferimento di una regola K gia' eseguita (processo GT-only). | SHA-256 congelato | bloccato |
| `evaluation/rq2_k_rule_executor.py` | 301 | RQ2-K: esecutore deterministico delle regole candidate (GT-free). | SHA-256 congelato | bloccato |
| `evaluation/rq2_k_rule_inventory.py` | 107 | RQ2-K: inventario delle regole candidate rispetto al catalogo dei KPI (solo lettura). | - | completo |
| `evaluation/rq2_k_run_audit.py` | 174 | RQ2: audit di sola lettura del run V5 (registro delle decisioni, riga 10). | - | completo |
| `evaluation/rq2_k_run_integrity.py` | 380 | RQ2: verifica di integrita' e provenance dei record del run V5 (SOLA LETTURA). | - | completo |

**RQ2 V5 (run di discovery)**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/rq2_v5_matrix_runner.py` | 705 | RQ2-V5: runner a matrice, magro e riprendibile (solo libreria standard). | - | completo |
| `evaluation/rq2_v5_response_normalization.py` | 202 | RQ2-V5.1: normalizzazione del formato della risposta, UGUALE per tutti i modelli. | - | completo |
| `evaluation/rq2_v5_retry.py` | 94 | RQ2-V5: politica di retry unica, dichiarata PRIMA del run scientifico. | - | completo |
| `evaluation/rq2_v5_run_cli.py` | 334 | RQ2-V5: riga di comando per Colab (check, run, summary). | - | completo |
| `evaluation/rq2_v5_stage_executor.py` | 348 | RQ2-V5: esecutore reale di D, C e K per il runner a matrice. | - | completo |

**RQ2 catena V2 (piano unificato, ledger, release)**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/rq2_v2_ck_provider_transport_candidate.py` | 142 | CANDIDATO versionato di trasporto C/K per RQ2 (NON collegato al live scientifico). | - | completo |
| `evaluation/rq2_v2_ck_text_extraction_candidate.py` | 84 | Politica CANDIDATA di estrazione uniforme del testo C/K; OFFLINE, non collegata al live. | - | completo |
| `evaluation/rq2_v2_unified_discovery_plan.py` | 273 | Piano OFFLINE e NON eseguibile per RQ2-V2: 5 harness x 3 modelli. | - | completo |
| `evaluation/rq2_v2_unified_live_stage_preflight.py` | 220 | G4H — source-bound preview di UN SOLO stage scientifico Opzione A. | - | completo |
| `evaluation/rq2_v2_unified_provenance_gate.py` | 130 | Gate OFFLINE per la provenance D nella RQ2-V2 comune ai cinque agenti. | - | completo |
| `evaluation/rq2_v2_unified_provider_result_adapter.py` | 313 | G4J: normalizza SOLO ricevute D/C/K verso il ledger RQ2-V2 unificato. | - | completo |
| `evaluation/rq2_v2_unified_release_blueprint.py` | 259 | RQ2-V2 UNIFICATA — descrizione offline della futura release G4B. | - | completo |
| `evaluation/rq2_v2_unified_release_preflight.py` | 240 | G4A RQ2-V2 unificata: preview source-bound GT-free, NON una release. | - | completo |
| `evaluation/rq2_v2_unified_scientific_ledger.py` | 961 | RQ2-V2 Opzione A: ledger scientifico comune create-only, NO MODEL API. | - | completo |
| `evaluation/rq2_v2_unified_scientific_ledger_preflight.py` | 241 | G4D: guardia READ-ONLY del FUTURO ledger scientifico RQ2-V2. | - | completo |
| `evaluation/rq2_v2_unified_scientific_release_contract.py` | 249 | G4E RQ2 V2: contratto della FUTURA release scientifica, solo dati. | - | completo |

**RQ2 catena V3 (piano, ponte D, ricevute)**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/rq2_v3_ck_provenance_receipt_candidate.py` | 202 | Contratto di ricevuta C/K PROPOSTO (solo successore) con provenienza verificabile del testo. | - | completo |
| `evaluation/rq2_v3_d_final_stream_candidate.py` | 198 | Candidato RQ2 V3: estrazione esatta del testo visibile per le risposte FINALI di D. | - | completo |
| `evaluation/rq2_v3_d_runner_capture_candidate.py` | 167 | Candidato V3 di strumentazione del runner D, SOLO OFFLINE; nessun dispatch a pagamento. | - | completo |
| `evaluation/rq2_v3_scientific_receipt_adapter_candidate.py` | 422 | Adattatore PROPOSTO, puro, delle ricevute scientifiche V3 D/C/K (SOLO OFFLINE). | - | completo |
| `evaluation/rq2_v3_unified_gtfree_discovery_plan.py` | 231 | Piano di discovery RQ2 V3 GT-free, successore del V2; PRE-RELEASE, NESSUNA API/CLAIM. | - | completo |

**RQ2 catena V4 (piano, contratti, ricevute)**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/rq2_v4_d_task_aware_contract.py` | 221 | RQ2-V4: validazione D task-aware, GT-free, senza API né scritture. | - | completo |
| `evaluation/rq2_v4_scientific_receipt_adapter_candidate.py` | 285 | Adattatore RQ2-V4 delle ricevute scientifiche: D task-aware; C/K con semantica congelata. | - | completo |
| `evaluation/rq2_v4_unified_gtfree_discovery_plan.py` | 150 | Piano successore RQ2-V4 solo OFFLINE: nuova identita, nessuna API. | - | completo |

**RQ2 moduli comuni (budget, contratti, bundle, probe, store)**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/rq2_budget_preflight.py` | 297 | Preflight RQ2 di modelli e costi: GT-free, offline e NON AUTORIZZANTE. | - | completo |
| `evaluation/rq2_ck_provider_transport.py` | 358 | Percorso REALE verso il provider per C/K, BLOCCATO finche' non c'e' la release del protocollo. | - | completo |
| `evaluation/rq2_discovery_claim_journal.py` | 292 | Claim durevoli e create-only, solo offline, contro le chiamate RQ2 duplicate. | - | completo |
| `evaluation/rq2_discovery_stage_recorder.py` | 466 | Registrazione offline degli stage D/C/K di discovery, da output forniti dal chiamante. | - | completo |
| `evaluation/rq2_dryrun_plan.py` | 345 | RQ2 non-executable, GT-free stage-plan preview. | - | completo |
| `evaluation/rq2_evidence_bundle.py` | 306 | Pacchetto (bundle) RQ2 in sola lettura delle osservazioni dei tool gia' catturate dai runner RQ1. | - | completo |
| `evaluation/rq2_kpi_formalizability_preflight.py` | 228 | Inventario dei KPI e preflight di formalizzabilita' di RQ2-K: GT-free e solo offline. | - | completo |
| `evaluation/rq2_model_factory.py` | 108 | Factory dei modelli candidata, solo per RQ2, con trasporto sincrono esplicito a versioni fissate. | - | completo |
| `evaluation/rq2_output_contracts.py` | 297 | Contratti JSON rigorosi di RQ2 per la validazione offline dell'output C/K prodotto dal LLM. | - | completo |
| `evaluation/rq2_probe_adapter.py` | 231 | Assemblaggio SOLO OFFLINE dei prompt RQ2 per C (cause) e K (regola candidata). | - | completo |
| `evaluation/rq2_protocol_identity_preflight.py` | 223 | Impronte RQ2 offline prima del congelamento, con parita' rispetto ai sorgenti RQ1 congelati. | - | completo |
| `evaluation/rq2_provider_policy_source_audit.py` | 236 | RQ2 read-only provider retry/timeout *source* inventory, NOT network verification. | - | completo |
| `evaluation/rq2_rule_group_scorer.py` | 188 | RQ2-C offline-only GROUP-LEVEL rule outcome scorer (proposal V0). | SHA-256 congelato | bloccato |
| `evaluation/rq2_sdk_retry_mock_probe.py` | 275 | RQ2: sandboxed SDK retry-behavior probe, no external HTTP, no model invocations. | - | completo |
| `evaluation/rq2_stage_artifact_store.py` | 462 | RQ2: archivio di ARTEFATTI DI STADIO legato al sorgente, a sola creazione (nessuna esecuzione). | - | completo |
| `evaluation/rq2_stage_binding.py` | 325 | Collegamento (binding) SOLO OFFLINE dei pacchetti di prompt C/K di RQ2 agli stadi della bozza di workflow. | - | completo |
| `evaluation/rq2_toolfree_fake_transport.py` | 282 | Messaggi LangChain di C/K di RQ2, eseguiti ESCLUSIVAMENTE contro un modello finto e rigoroso. | - | completo |

**RQ2 D→K (ablazione) e scoring offline di A**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/rq2_a_offline_scoring.py` | 498 | RQ2-A: valutazione OFFLINE delle diagnosi D e C sui 4 incidenti di discovery. | - | da fare (EN 0, senza docstring 9) |
| `evaluation/rq2_dk_ablation.py` | 439 | RQ2 - ablazione D->K: lo stadio K SENZA il passo C (nessun file congelato modificato). | - | da fare (EN 0, senza docstring 2) |
| `evaluation/rq2_dk_l1_l2.py` | 678 | RQ2 - ablazione D->K: L1 e L2 applicati alle candidate di K senza causa (esplorativo, post hoc). | - | da fare (EN 0, senza docstring 14) |
| `evaluation/rq2_dk_run_cli.py` | 212 | RQ2 - ablazione D->K: riga di comando per PowerShell e Colab (check, run, summary, compare). | - | completo |

## B. Fuori dal nucleo, conservati perche' richiesti da test o preflight

**Politica di valutazione per tipo di guasto e preflight D**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/rq2_fault_type_eval_policy.py` | 199 | RQ2-A frozen-CANDIDATE class normalization and offline-only scoring. | - | da fare (EN 5, senza docstring 3) |
| `evaluation/rq2_source_bound_d_preflight.py` | 223 | Read-only, GT-free RQ2 discovery D preflight on the ORIGINAL manifest. | - | da fare (EN 4, senza docstring 2) |

**Dispatcher V2 e sonde LangChain**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/rq2_langchain_bridge_source_trace.py` | 154 | RQ2 pre-freeze: inspect exact installed LangChain/SDK bridge SOURCE only. | - | da fare (EN 4, senza docstring 1) |
| `evaluation/rq2_langchain_fake_http_invoke.py` | 231 | RQ2 prefreeze FINAL targeted offline invoke: real LangChain+SDK, fake HTTP 503. | - | da fare (EN 5, senza docstring 7) |
| `evaluation/rq2_langchain_parameter_mock_probe.py` | 197 | Offline RQ2 LangChain-to-SDK configuration forwarding probe. | - | da fare (EN 6, senza docstring 3) |
| `evaluation/rq2_v2_unified_dispatcher_offline.py` | 327 | G4G: orchestratore D→C→K con vero ledger scientifico, SOLO FAKE. | - | da fare (EN 0, senza docstring 9) |
| `evaluation/rq2_v2_unified_live_dispatcher.py` | 284 | G4K — dispatcher RQ2-V2 unificato, LIVE disabilitato di default. | - | da fare (EN 0, senza docstring 4) |
| `evaluation/rq2_v2_unified_single_stage_dispatcher.py` | 297 | G4I: dispatcher unico RQ2-V2 per UN SOLO stage, per ora FAKE-ONLY. | - | da fare (EN 0, senza docstring 4) |

**Giornale sintetico V2 e archivio degli artefatti**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/rq2_v2_artifact_store.py` | 353 | Archivio RQ2-V2 separato, create-only, SOLO per prove sintetiche offline. | - | da fare (EN 0, senza docstring 11) |
| `evaluation/rq2_v2_isolation_policy.py` | 100 | Bozza RQ2-V2: verifica OFFLINE di identita' e destinazioni disgiunte. | - | da fare (EN 0, senza docstring 1) |
| `evaluation/rq2_v2_unified_synthetic_journal.py` | 498 | Journal UNIFICATO G3 (5 harness x 3 modelli), SOLO fixture sintetiche. | - | da fare (EN 0, senza docstring 13) |

**Rubrica K e ledger del pilot Sonnet C**

| Modulo | Righe | Scopo (prima riga della docstring) | Protezione | Commenti |
|---|---:|---|---|---|
| `evaluation/rq2_v2_k_quality_rubric.py` | 198 | Rubrica K preregistrata RQ2-V2, SOLO analisi offline e GT-free. | - | da fare (EN 1, senza docstring 1) |
| `evaluation/rq2_v2_sonnet_c_contentblocks_v2.py` | 509 | RQ2 V2 — C Content Blocks V2: protocollo tecnico successore sul discovery q050. | - | da fare (EN 0, senza docstring 9) |
| `evaluation/rq2_v2_sonnet_pilot_ledger.py` | 436 | Ledger scientifico V2 per UN solo pilot Sonnet D reale, separato da V1. | - | da fare (EN 0, senza docstring 15) |
