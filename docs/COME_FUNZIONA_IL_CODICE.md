# Come funziona il codice: il flusso di RQ1 e di RQ2

Questa guida spiega, in parole semplici, **che cosa fa il codice di `src/` e in che ordine**, per le due domande di ricerca
della tesi. Non sostituisce i commenti nei moduli né la tesi: serve a orientarsi, per esempio prima di una discussione.

- Per l'elenco completo dei moduli (scopo e protezione da hash): [MAPPA_CODICE.md](MAPPA_CODICE.md).
- Per i numeri dei risultati: [RQ1_risultati.md](RQ1_risultati.md), [RQ2_esito_L2.md](RQ2_esito_L2.md) e la
  [sintesi del progetto](Sintesi_progetto_OpenRCA.pdf).
- I termini tecnici (ground truth, claim, L1, ...) sono nel [glossario](#2-parole-da-conoscere).

I nomi dei file sono sempre relativi a `src/`. Un file segnato **(bloccato)** è protetto da un hash: non si può modificare,
nemmeno nei commenti (vedi la [sezione 5](#5-i-file-bloccati-da-hash)).

---

## 1. Panoramica

Il progetto studia come un **harness** (codice deterministico, senza LLM) aiuti un agente LLM a trovare la causa di un guasto
in un sistema a microservizi (OpenRCA, sistema Market).

```mermaid
flowchart LR
    caso["Caso OpenRCA<br/>istruzione + finestra di tempo"] --> harness["Harness deterministico<br/>evidenze, regole, verifiche"]
    harness --> agente["Agente LLM<br/>5 tool + prompt"]
    agente --> diagnosi["Diagnosi in JSON<br/>quando, dove, perche'"]
    diagnosi --> scorer["Punteggio ufficiale OpenRCA"]
```

- **RQ1.** L'harness rende l'agente più accurato ed efficiente? Si confrontano cinque varianti, ognuna con un pezzo
  di harness in più.
- **RQ2.** Quello che l'LLM "capisce" su guasti che l'harness non conosce può diventare una nuova regola dell'harness? L'LLM
  propone regole candidate, un protocollo di verifica le mette alla prova, e solo quelle che passano potrebbero entrare.

| Cartella | Contenuto |
|---|---|
| `src/agent/` | Grafi LangGraph dell'agente, prompt, factory dei modelli, i cinque tool, nomi delle varianti |
| `src/harness/` | Evidenze deterministiche, rilevatori di anomalie, otto regole, planner delle verifiche, contesto strutturale |
| `src/output/` | Contratti di output: come deve essere fatta la risposta JSON dell'agente |
| `src/evaluation/` | Configurazione, runner, campagne, punteggi, analisi RQ1 e tutta la pipeline RQ2 |
| `src/tests/` | Più di 1500 test, tutti offline (nessuna chiamata a un modello) |
| `data/` | Risultati finali (descrizione in [data/README.md](../data/README.md)) |

---

## 2. Parole da conoscere

| Termine | Significato |
|---|---|
| **Ground truth (GT)** | Le etichette ufficiali dei guasti (`record.csv`, `scoring_points`). L'agente e l'harness **non le vedono mai**. |
| **GT-free** | Un modulo "GT-free" non legge mai la ground truth. Quasi tutto il codice lo è. |
| **Harness** | Il codice deterministico attorno all'LLM: prepara le prove, esegue le regole, pianifica le verifiche. A parità di dati dà sempre lo stesso risultato. |
| **Finestra del caso** | L'intervallo `[start_unix, end_unix)` dell'incidente, in secondi Unix. Tutto si guarda solo dentro questo intervallo. |
| **KPI**, **`cmdb_id`** | Un indicatore misurato (per esempio `container_cpu_usage_seconds`) e il nome del componente (`node-5`, oppure `node-5.cartservice2-0` per un container sul nodo 5). |
| **Mediana e MAD** | Statistiche robuste: la mediana dei valori e la mediana delle distanze dalla mediana. Un picco isolato non le sposta. Sono la base dei rilevatori di anomalie. |
| **Hash (SHA-256)** | Impronta di un file: se cambia anche un carattere, cambia l'impronta. Serve a provare che un file non è stato toccato. |
| **Create-only** | Un file che si scrive una sola volta e non si sovrascrive mai. Se esiste già, il codice si ferma con un errore. |
| **Claim** | File di "prenotazione" scritto **prima** di una chiamata a pagamento. Se esiste, quella chiamata non si ripete da sola. Un claim senza risultato è un **orfano**: viene segnalato e mai rieseguito in automatico. |
| **D, C, K** | Gli stadi di RQ2: **D**iagnosi dell'agente, **C**ausa interpretata, **K** regola candidata (vedi [sezione 4](#4-rq2-dalla-diagnosi-alla-regola)). |
| **Discovery / test (sigillati)** | Le due coorti di RQ2: 4 casi per generare le ipotesi, 11 casi per verificare le regole già congelate. |
| **L0, L1, L2a, L2b** | I livelli di verifica di una regola candidata: contratto JSON, formalizzabilità senza GT, esecuzione sui casi di test senza GT, valutazione con GT. |
| **Freeze, addendum** | Il "congelamento" del protocollo (un file create-only con codice, parametri e hash) e la sua integrazione, scritta prima di guardare le etichette. |
| **TP, FP, TN, FN** | Vero positivo, falso positivo, vero negativo, falso negativo: la regola scatta o no, e il guasto della classe c'è o no. |

---

## 3. RQ1: l'harness migliora la diagnosi?

### 3.1 Le cinque varianti

Ogni variante aggiunge **un solo pezzo** alla precedente. Il modello, il prompt di sistema e il budget di tool sono gli
stessi: cambia solo ciò che l'harness fornisce (`agent/variant_names.py`).

| Variante | Che cosa aggiunge | Grafo che la esegue |
|---|---|---|
| **A0** | Solo i cinque tool: metriche di servizio, container e nodo, log, trace | `agent/graph_engine.py` (bloccato) |
| **A1** | Un report di evidenze preparato dall'harness e scritto nel prompt | `agent/graph_engine.py` |
| **A1_8R** | In più le otto regole diagnostiche | `agent/graph_engine.py` |
| **A1_8R_Planning** | In più verifiche mirate scelte da un planner deterministico | `agent/verify_graph.py` |
| **A1_PAVE** | In più un contesto strutturale-temporale, *ispirato* a PAVE (non è PAVE completo) | `agent/verify_graph.py` |

I nomi storici nei file dei risultati sono diversi (nei risultati di sviluppo "A1" significava "con le otto regole"):
la tabella di corrispondenza è in `agent/variant_names.py` e nel [README principale](../README.md).

### 3.2 Il flusso, in sette passi

```mermaid
flowchart TD
    p1["1. Configurazione<br/>experiment_config"] --> p2["2. Preregistrazione<br/>evaluation20_preregister"]
    p2 --> p3["3. Campagna<br/>evaluation20_campaign"]
    p3 --> p4["4. Preparazione del caso<br/>experiment_runner + harness/"]
    p4 --> p5["5. Esecuzione dell'agente<br/>graph_engine / verify_graph"]
    p5 --> p6["6. Validazione dell'output<br/>output/"]
    p6 --> p7["7. Punteggio e analisi<br/>scorer ufficiale, rq1_*"]
```

**Passo 1: configurazione** (`evaluation/experiment_config.py`, bloccato).
Una `ExperimentConfig` descrive una singola run: caso, variante, modello e budget. I valori usati sono 6 round di tool in
totale, di cui 2 riservati alle verifiche del planner (quindi 4 di esplorazione), e un limite di ricorsione di 30. È una
dataclass **congelata** (non si modifica dopo la creazione) e rifiuta le combinazioni incoerenti.

**Passo 2: preregistrazione** (`evaluation/evaluation20_preregister.py`, bloccato).
Prima di spendere un euro si scrive il piano: **20 incidenti × 3 modelli × 5 varianti = 300 run**. I modelli sono
`gemini-3.5-flash-lite` (Google), `claude-sonnet-5-5` e `claude-haiku-5-5` (Anthropic). Il piano si scrive **una volta
sola** (create-only) e senza aprire telemetria o ground truth. `evaluation/evaluation20_preflight.py` ne controlla
prima i prerequisiti, sempre senza GT: verifica che esistano 20 incidenti nuovi, non usati nello sviluppo, e non ne inventa se mancano.

**Passo 3: campagna** (`evaluation/evaluation20_campaign.py`, bloccato).
Esegue le run, con queste protezioni:
- prima di ogni chiamata a pagamento scrive un **claim**: una run già tentata non si ripete da sola;
- **nessun retry automatico**: una run andata male resta tale, e si vede (5 run di Gemini per errori 503 sono rimaste senza punteggio);
- poche run per volta (al massimo 5 nuove per lotto), così un problema si vede subito;
- per ogni tentativo restano tre file: il risultato `.json`, il `.claim.json` e il `.sha256.json` con l'impronta.

**Passo 4: preparazione del caso** (`prepara_esperimento` in `evaluation/experiment_runner.py`, bloccato).
È qui che lavora l'harness. Nell'ordine:

1. Carica il caso dal *manifest*, che non contiene etichette: se contiene colonne di ground truth (`reason`, `scoring_points`) il codice si ferma.
2. Crea i cinque tool (`agent/tool_factory.py`, `agent/tools.py`, entrambi bloccati) legati alla finestra del caso.
3. Costruisce la richiesta: istruzione ufficiale, finestra in secondi Unix, regola di completezza (un guasto richiesto = una voce nel JSON).
4. **Solo da A1 in poi** legge dallo zip le metriche di nodi e container *nella finestra* e produce il report di evidenze:

```mermaid
flowchart TD
    m["Metriche di nodi e container<br/>(solo nella finestra)"] --> eb["evidence_builder (bloccato)<br/>anomalie con mediana e MAD,<br/>pattern strutturali, topologia"]
    eb --> es["evidence_selector<br/>qualita' delle evidenze"]
    es --> sm["evidence_summarizer<br/>al massimo 8 unita'"]
    mr["Mesh e runtime<br/>(Istio, JVM)"] --> md["mesh_runtime_detector<br/>aggregazione delle repliche"]
    sm --> ur["unified_report<br/>al massimo 10 evidenze"]
    md --> ur
    ur --> r8["Da A1_8R: rule_batch<br/>otto regole R01, R02, R06-R11"]
    ur --> js["JSON deterministico<br/>+ SHA-256"]
    r8 --> js
    js --> pr["Aggiunto al prompt<br/>con avvertenze"]
```

5. Il report viene scritto in **JSON deterministico** (chiavi ordinate), ne viene calcolato l'**SHA-256** e viene aggiunto al
   prompt con avvertenze esplicite: "queste osservazioni NON sono ground truth", "la correlazione temporale non prova la
   causalità", "l'assenza di anomalie non prova che un componente sia sano".
6. Se un rilevatore ha troncato le evidenze di mesh o runtime prima del budget globale, la preparazione si ferma con un errore (nessuna perdita silenziosa).

Il report **non è una diagnosi**: ogni segnale ha `causa_verificata = False`. L'agente può usarlo come punto di partenza, ma
deve verificarlo con i tool. Il prompt di sistema (`agent/prompts.py`, bloccato) è **identico per tutte le varianti**.

**Passo 5: esecuzione dell'agente** (`run_experiment`, in `experiment_runner.py`).

*A0, A1, A1_8R* usano `agent/graph_engine.py` (bloccato): un ciclo "agente → tool → agente" entro 6 round. Finito il budget
c'è **una sola** chiamata finale senza tool; se il modello chiede ancora tool, è un errore esplicito.

*A1_8R_Planning e A1_PAVE* usano `agent/verify_graph.py`, con cinque nodi:

```mermaid
flowchart LR
    ag["agente<br/>l'LLM esplora con i tool<br/>(4 round)"] -->|chiede tool| tl["tools<br/>esegue le chiamate"]
    tl --> ag
    ag -->|ha finito| pl["planner<br/>nessun LLM:<br/>propone fino a 2 verifiche"]
    pl --> ve["verifica<br/>trasforma la proposta<br/>in una tool call"]
    ve --> tl
    ve -->|piano concluso| fi["finale<br/>una sola chiamata LLM,<br/>senza tool"]
```

- Il **planner** (`harness/investigation_planner.py`) guarda i candidati delle otto regole e le chiamate che l'agente ha già fatto.
  Propone al massimo 2 controlli distinti, alternando container e nodi, mai uguali a una chiamata già fatta, e solo con i due tool di metriche, dentro la finestra del caso. Non è una chiamata LLM e non dimostra nessuna causa.
- Le verifiche passano dallo stesso nodo `tools`, ma sono marcate come "planner" nei registri (`planner-check-N`), così si distinguono dalle scelte dell'LLM.
- In **A1_PAVE** il contesto strutturale-temporale (`harness/structural_temporal_verifier.py`) viene calcolato *prima* della risposta
  finale e aggiunto al contesto della chiamata finale. Si basa sui nomi dei componenti (per esempio `node-5.frontend-0` suggerisce un
  container sul nodo 5) e dichiara `causa_verificata = False` e `propagazione_verificata = False`: ecco perché la variante è
  "ispirata a PAVE", non PAVE completo. Il verificatore a posteriori (`harness/observational_verifier.py`) esiste ma la campagna non lo usa.

**Passo 6: validazione dell'output.**
La risposta deve essere un JSON con le chiavi `"1"`, `"2"`, ..., e per ogni guasto i tre campi
`root cause occurrence datetime`, `root cause component`, `root cause reason`. La campagna usa la modalità `v2_enforce`:
il contratto (`output/v2_task_contract.py`, bloccato) ricava da `task_index` e dall'istruzione quali dei tre campi sono richiesti
(i task sono di sette tipi, ognuno con un sottoinsieme dei tre campi) e quanti guasti si chiedono, e **accetta o rifiuta, senza mai riparare**.
Una data fuori dalla finestra è solo un avvertimento. La stessa istruzione sul formato viene aggiunta al prompt di tutte le cinque varianti. Le altre modalità (`legacy`, `audit`, `structured`, `v2_audit`) esistono per i controlli preliminari e per confronti storici.
Ogni risultato salva, oltre alla risposta: token, durata (preparazione ed end-to-end), traiettoria dei tool, hash del prompt e hash del report di evidenze.

**Passo 7: punteggio e analisi.**
Il punteggio lo calcola lo **scorer ufficiale OpenRCA di Microsoft** (commit `2a481ae63cb045c3eadbeca9eddaa10ec1151979`), fuori da questo
codice; i punteggi congelati sono in `data/results/scoring/evaluation20/`. Poi:
- `evaluation/rq1_normalization.py`: confronto con A0 dello stesso modello (multipli e differenze), con intervalli bootstrap al 95% sugli incidenti. Si ferma se le medie ricalcolate non coincidono con quelle già riportate.
- `evaluation/rq1_coverage_stratification.py`: l'effetto delle otto regole separando i casi in cui la classe del guasto è coperta da una regola, non coperta o mista.

### 3.3 Le otto regole

Sono in `harness/rules/` e vengono lanciate da `harness/rule_batch.py` su **tutti** i componenti della finestra.

| Regola | Livello | Classe di guasto candidata |
|---|---|---|
| R01 | container | CPU load |
| R02 | container | memory load |
| R06 | container | read I/O load |
| R07 | nodo | CPU load |
| R08 | nodo | memory consumption |
| R09 | nodo | disk read I/O consumption |
| R10 | nodo | disk write I/O consumption |
| R11 | nodo | disk space consumption |

Come lavorano: si prende la **baseline**, cioè il primo 40% della finestra, e si cerca nel resto un aumento persistente dello
stesso KPI. La soglia si ricava dalla baseline con mediana e MAD (per R01: soglia robusta 3,5, almeno 3 campioni consecutivi,
aumento relativo minimo del 25%); le altre regole seguono lo stesso schema con KPI e soglie proprie. Se i dati sono troppo
pochi, la regola dice "evidenza insufficiente" invece di indovinare. L'esito è sempre uno tra
`candidato_da_verificare`, `nessun_candidato`, `evidenza_insufficiente`.

Due precisazioni:
- una regola che scatta è **un'ipotesi**, non una causa; la baseline non è detto sia "sana" (può contenere già il guasto);
- le **quattro classi di guasto di RQ2** (picco di CPU del nodo, write I/O del container, terminazione di processo, packet loss) non hanno regole: sono escluse di proposito, per poterle studiare in RQ2.

### 3.4 Risultati finali

Punteggio medio ufficiale (scala 0-1) su 20 incidenti. In grassetto, gli intervalli di confidenza al 95% della differenza da A0 che escludono lo zero.

| Modello | A0 | A1 | A1_8R | A1_8R_Planning | A1_PAVE |
|---|---:|---:|---:|---:|---:|
| Gemini | 0,079 | 0,167 | 0,116 | 0,221 | 0,215 |
| Sonnet | 0,117 | **0,396** | **0,433** | **0,366** | **0,504** |
| Haiku | 0,142 | 0,229 | 0,275 | 0,241 | 0,321 |

Lettura prudente: l'harness migliora la diagnosi soprattutto con Sonnet (da 0,117 a 0,504 con A1_PAVE); con Gemini e Haiku i
miglioramenti ci sono ma non sono statisticamente distinguibili da zero con 20 incidenti. Su token e tempo il risultato dipende da modello e variante.
Dettagli, intervalli e limiti: [RQ1_risultati.md](RQ1_risultati.md).

### 3.5 Le garanzie di RQ1

- **Nessuna ground truth nell'agente.** Il manifest non ha etichette, e tutto ciò che l'agente riceve viene calcolato dalla telemetria della finestra.
- **Riproducibilità.** L'harness è deterministico, il report ha un SHA-256, e il prompt ha il suo hash in ogni risultato.
- **Nessuna sovrascrittura.** Piano, claim e risultati sono create-only.
- **Nessun retry nascosto e nessuna riparazione dell'output.** Quello che il modello ha prodotto è quello che viene valutato.

### 3.6 Dove si trova cosa (RQ1)

| Compito | Modulo |
|---|---|
| Configurazione di una run | `evaluation/experiment_config.py` (bloccato) |
| Piano delle 300 run e suoi controlli | `evaluation/evaluation20_preregister.py` (bloccato), `evaluation20_preflight.py` |
| Esecuzione della campagna | `evaluation/evaluation20_campaign.py` (bloccato) |
| Preparazione del caso e della run | `evaluation/experiment_runner.py` (bloccato) |
| Scelta degli incidenti di valutazione | `evaluation/evaluation20_preflight.py` (20 incidenti nuovi, senza GT) |
| Coorti e piani della fase di sviluppo | `evaluation/v2_case_window_audit.py` (bloccato), `v2_cohort_selector.py`, `v2_preregister.py` |
| Tool, prompt, modello | `agent/tools.py`, `tool_factory.py`, `prompts.py`, `model_factory.py` (tutti bloccati) |
| Grafi dell'agente | `agent/graph_engine.py` (bloccato), `agent/verify_graph.py` |
| Nomi delle varianti | `agent/variant_names.py` |
| Evidenze | `harness/evidence_builder.py` (bloccato), `anomaly_detector.py`, `metric_quality.py`, `preprocessor.py`, `topology.py`, `structural_patterns.py`, `evidence_selector.py`, `evidence_summarizer.py`, `mesh_runtime_detector.py`, `unified_report.py`, `signal_catalog.py` (bloccato) |
| Otto regole | `harness/rule_batch.py`, `harness/rules/*` (R01 `rule_container_cpu.py` è bloccato) |
| Planner e contesto PAVE-inspired | `harness/investigation_planner.py`, `structural_temporal_verifier.py`, `observational_verifier.py` |
| Contratti di output | `output/openrca_contract.py`, `structured_finalizer.py`, `v2_contract.py`, `v2_task_contract.py` (bloccato) |
| Analisi dei risultati | `evaluation/rq1_normalization.py`, `rq1_coverage_stratification.py` |

---

## 4. RQ2: dalla diagnosi alla regola

### 4.1 Il disegno

Le **quattro classi** di RQ2 sono: picco di CPU del nodo, carico di I/O in scrittura del container, terminazione di
processo del container, packet loss del container. Non compaiono nei casi di RQ1.

I casi sono divisi in due coorti che non si mescolano:
- **Discovery: 4 casi**, uno per classe. Servono a generare le ipotesi.
- **Test: 11 casi**, raggruppati in **10 gruppi temporali** (casi con la stessa finestra restano insieme, per non contare due volte la stessa osservazione). Servono a verificare regole già congelate.

La partizione si basa su un inventario controllato delle etichette, eseguito separatamente dall'inferenza
(`evaluation/ood_class_inventory.py`, bloccato) e su un controllo preliminare senza GT (`evaluation/ood_holdout_preflight.py`, bloccato).

### 4.2 Il flusso

```mermaid
flowchart TD
    d["D: l'agente di RQ1 risolve il task<br/>(4 casi x 3 modelli x 5 harness)"] --> c["C: interpreta la causa<br/>puo' astenersi"]
    c --> k["K: propone una regola candidata<br/>o si astiene"]
    k --> l0["L0: il JSON rispetta il contratto?"]
    l0 --> l1["L1 (senza GT): la regola e' formalizzabile<br/>e classificabile?"]
    l1 --> fr["Freeze del protocollo<br/>(codice, parametri, hash)"]
    fr --> l2a["L2a (senza GT): esegue la regola<br/>sui casi di test, decisioni sigillate"]
    l2a --> l2b["L2b (con GT, processo separato):<br/>confronto con le etichette"]
    l2b --> v["Verdetto"]
    d -.-> dk["Ablazione D-K: K senza il passo C"]
    dk -.-> l1
```

### 4.3 Passo 1: i tre stadi D, C, K

| Stadio | Input | Output |
|---|---|---|
| **D** | Istruzione originale e accesso ai tool: è l'agente di RQ1 | Traiettoria dei tool, risposta, metriche |
| **C** | Istruzione originale e un pacchetto di evidenze (E001, E002, ...) tratto dalla traiettoria di D. **Non** la risposta finale di D | Ipotesi causale, componente, evidenze, alternative, oppure astensione |
| **K** | Istruzione, pacchetto di evidenze e l'ipotesi di C, non verificata | Una regola con KPI, operatore, soglia, finestra e controesempi, oppure astensione |

Perché C: i task OpenRCA non chiedono tutti la causa (alcuni chiedono l'orario o il componente), e C rende uguale per tutti il tentativo di interpretazione causale. C non riceve la risposta di D per non prenderla per vera.

Moduli di base:
- `evaluation/rq2_evidence_bundle.py`: costruisce il pacchetto di evidenze dalla sola traiettoria dei tool, in sola lettura. Se un'associazione tra chiamata e risultato è ambigua, si ferma invece di inventare.
- `evaluation/rq2_probe_adapter.py`: assembla i prompt di C e di K (i testi inviati al modello restano in inglese e hanno un hash registrato: non vanno modificati).
- `evaluation/rq2_output_contracts.py`: controlla in modo rigoroso il JSON di C e di K. Il campo `pseudocode` della regola **non viene mai eseguito**.

### 4.4 Passo 2: la matrice dei 180 stadi

Il piano è 4 incidenti × 3 modelli × 5 harness × 3 stadi = **180 stadi**. Lo esegue il runner V5:

- `evaluation/rq2_v5_matrix_runner.py`: ciclo D → C → K, **un file per stadio**, con le stesse regole di prudenza di RQ1: claim create-only prima di ogni chiamata a pagamento, nessuna riesecuzione automatica, claim orfani solo segnalati.
- **Dipendenze:** C parte solo se D è completo, K solo se anche C lo è. Altrimenti lo stadio figlio riceve `BLOCKED_DEPENDENCY`, senza claim e senza chiamata al modello.
- `evaluation/rq2_v5_stage_executor.py`: l'esecutore reale di D, C e K.
- `evaluation/rq2_v5_retry.py`: **al più un secondo tentativo**, solo per errori di trasporto senza alcun output del modello; il primo tentativo resta sempre nel record. Mai un retry su un output sbagliato.
- `evaluation/rq2_v5_response_normalization.py`: formato uguale per tutti i modelli (si accetta un solo blocco ```` ```json ````), perché Sonnet e Haiku avvolgevano il JSON in un blocco Markdown e Gemini no. Il testo originale e la deviazione restano registrati.
- `evaluation/rq2_v5_run_cli.py`: comandi `check`, `run`, `summary` (solo `run` chiama i provider).

Esito: 180 stadi su 180 registrati; su 60 K ci sono **8 candidate** (Gemini 4, Sonnet 3, Haiku 1), 49 astensioni valide e 3 output non validi (Haiku, chiave JSON duplicata; nessuna riparazione). Con PAVE: 0 candidate su 12.

### 4.5 Passo 3: punteggio offline di D e C

`evaluation/rq2_a_offline_scoring.py` valuta D con lo scorer ufficiale e C con una politica lessicale congelata
(`evaluation/rq2_fault_type_eval_policy.py`) che porta il tipo di guasto proposto a una delle quattro classi. Risultato: per D l'unico
punteggio non nullo è sul task che chiede l'orario (q026); per C 0 classi riconosciute su 60, ma 47 testi liberi non sono mappabili alla
tassonomia chiusa: è un limite di misura, non 47 diagnosi sbagliate.

### 4.6 Passo 4: dalla candidata alla verifica (L0, L1, L2)

Generare una regola non significa averla validata. Per questo ci sono livelli distinti.

| Livello | Domanda | Moduli |
|---|---|---|
| **L0** | Il JSON di K rispetta il contratto? | `rq2_output_contracts.py` |
| **L1**, senza GT | La regola si può formalizzare con KPI osservabili? A quale classe si riferisce? | `rq2_k_catalog.py`, `rq2_k_l1_preflight.py`, `rq2_k_l1_protocol.py`, `rq2_k_records.py` (tutti bloccati), `rq2_k_rule_inventory.py` |
| **L2a**, senza GT | Che cosa decide la regola congelata sui casi di test? | `rq2_k_l2_execute.py` (bloccato) |
| **L2b**, con GT | Le decisioni coincidono con le etichette? | `rq2_k_l2_scoring.py`, `rq2_k_rule_evaluation.py`, `rq2_rule_group_scorer.py` (tutti bloccati) |

**L1.** Il *catalogo* dice quali KPI esistono davvero per nodi e container nei casi di discovery. Il *preflight* controlla per ogni
candidata se l'esecutore deterministico la può formalizzare, a quale delle quattro classi si associa (tramite una tabella semantica
fissata), se le unità sono coerenti coi nomi dei KPI e se la soglia è raggiungibile. Il *protocollo* scrive il **freeze**: un file create-only con il commit del codice,
l'hash della tabella, l'elenco delle candidate, i parametri e i criteri. Poi rifiuta di partire se qualcosa è cambiato.
Delle 8 candidate: **5 non formalizzabili** (richiedono log, trace o KPI di servizio fuori dall'interprete), **2 eseguibili ma non classificabili**,
**1 formalizzabile e ammessa a L2**: `container_start_time_advance_restart_detector`, che scatta se `delta(container_start_time_seconds) > 0` su 600 secondi, cioè se rileva un riavvio.

**L'esecutore** (`rq2_k_rule_executor.py`, bloccato) non esegue mai il testo scritto dall'LLM: usa solo un elenco chiuso di operatori e aggregazioni.
Valuta una griglia di celle (componente, istante) e per ogni gruppo dà `positive`, `negative` o `abstain`.

**L2a e L2b sono due processi separati.** L2a scrive un *addendum* (create-only) con i gruppi dei casi di test e poi esegue la regola sulla telemetria
**senza** ground truth; le decisioni vengono **sigillate con un hash prima che qualcuno veda le etichette**. L2b, solo dopo,
verifica la catena di hash (freeze → addendum → decisioni) e confronta con le etichette, con intervalli esatti di Clopper-Pearson. Un test controlla che L2a non importi nulla del lato GT.

**Esito di L2 (16 novembre 2026): `NON_VERIFICATA`.** TP 0, FN 0, TN 5, FP 2, più 3 gruppi positivi non osservabili. La regola ha 2 falsi positivi su 7 gruppi
negativi (intervallo al 95%: 0,037-0,710) e non entra nell'harness. Dettagli e limiti: [RQ2_esito_L2.md](RQ2_esito_L2.md).

### 4.7 Passo 5: l'ablazione D → K

Domanda: lo stadio C aiuta davvero K? Si riusano le **stesse 60 D** e si rifanno le 60 K **senza** l'ipotesi di C
(`rq2_dk_ablation.py`, `rq2_dk_run_cli.py`, `rq2_dk_l1_l2.py`). Il codice cambia una frase del prompt di K e toglie il campo
`unverified_model_cause_probe`. Le nuove K vanno in un archivio separato (`data/rq2_dk_ablation_v1`); i record dei D congelati si leggono soltanto.

| | Con C | Senza C |
|---|---:|---:|
| Candidate | 8 | 8 |
| Astensioni valide | 49 | 51 |
| Non valide per formato | 3 | 1 |
| Ammesse a L2 | 1 | 0 |

La differenza 1 contro 0 dipende da un controllo sull'**unità** dichiarata del KPI (`seconds` con C, `unverified` senza C), che L1 confronta con un indizio ricavato dal nome del KPI; l'esecutore invece non usa
l'unità. Quindi **non prova** che C renda migliore la regola. L2 non è stata rieseguita per D → K, e l'ablazione è un confronto esplorativo post hoc.

### 4.8 Che cosa si può e non si può dire

| Si può dire | Non si può dire |
|---|---|
| La pipeline produce conoscenza candidata e la tiene tracciabile (anche i motivi delle astensioni) | Che un LLM non possa produrre regole verificabili: qui c'è una regola, 10 gruppi e 3 positivi |
| Il passo di verifica ha funzionato da filtro: una regola poco selettiva non è entrata nell'harness | Che la regola respinta sia causalmente sbagliata: è stata respinta *come regola* |
| D → C → K e D → K hanno prodotto entrambe 8 candidate | Che C migliori o peggiori K |
| Nessun guasto della classe bersaglio è stato rilevato dalla regola | Che TP = 0 e FN = 0 voglia dire sensibilità perfetta: i 3 positivi non erano osservabili |

**Limiti da dichiarare:**
- il riferimento descrive i guasti a livello di nodo, servizio o pod, mentre la telemetria è a livello di pod con prefisso del nodo (`node-5.cartservice2-0`): per questo 3 gruppi positivi non erano osservabili; serve una tabella di corrispondenza dichiarata *prima*;
- i casi di test erano già stati aperti: una nuova verifica sugli stessi casi non sarebbe cieca;
- per tre delle quattro classi nessuna candidata era eseguibile e classificabile.

### 4.9 Le garanzie di RQ2

- **Separazione GT / non GT.** Il lato senza etichette (L1, L2a, esecutore) e il lato con etichette (L2b, valutazione) sono moduli e processi diversi, e un test verifica che non si importino a vicenda.
- **Sequenza a prova di manomissione.** Freeze → addendum → decisioni sigillate → valutazione, ognuno con il suo hash, e L2b verifica tutta la catena prima di leggere le etichette.
- **Niente codice dell'LLM eseguito.** Si interpreta solo una specifica dichiarativa con operatori consentiti.
- **Create-only, claim, nessun retry nascosto**, come in RQ1; un retry è ammesso solo per un errore di trasporto senza output, e il primo tentativo resta registrato.

### 4.10 Dove si trova cosa (RQ2)

| Compito | Moduli |
|---|---|
| Prompt, pacchetti e contratti di C e K | `rq2_probe_adapter.py`, `rq2_evidence_bundle.py`, `rq2_output_contracts.py`, `rq2_stage_binding.py` |
| Esecuzione della matrice (V5) | `rq2_v5_matrix_runner.py`, `rq2_v5_stage_executor.py`, `rq2_v5_retry.py`, `rq2_v5_response_normalization.py`, `rq2_v5_run_cli.py` |
| Claim e archivio degli stadi | `rq2_discovery_claim_journal.py`, `rq2_stage_artifact_store.py`, `rq2_discovery_stage_recorder.py` |
| Controllo dei record del run | `rq2_k_run_audit.py`, `rq2_k_run_integrity.py` |
| Punteggio offline di D e C | `rq2_a_offline_scoring.py`, `rq2_fault_type_eval_policy.py` |
| Verifica L1 e L2 | `rq2_k_catalog.py`, `rq2_k_l1_preflight.py`, `rq2_k_l1_protocol.py`, `rq2_k_records.py`, `rq2_k_rule_executor.py`, `rq2_k_l2_execute.py`, `rq2_k_l2_scoring.py`, `rq2_k_rule_evaluation.py`, `rq2_rule_group_scorer.py` (bloccati), `rq2_k_rule_inventory.py` |
| Ablazione D → K | `rq2_dk_ablation.py`, `rq2_dk_run_cli.py`, `rq2_dk_l1_l2.py` |
| Identità del protocollo e costi | `rq2_protocol_identity_preflight.py`, `rq2_budget_preflight.py`, `rq2_model_factory.py` |
| Partizione dei casi | `ood_class_inventory.py`, `ood_holdout_preflight.py` (bloccati) |

**Perché ci sono moduli `rq2_v2_*`, `rq2_v3_*`, `rq2_v4_*`.** Sono le versioni precedenti del protocollo (piani, registri, ricevute, contratti):
il protocollo è stato raffinato più volte prima del run scientifico. Il run che ha prodotto i risultati è il **V5**, che riusa
alcune loro parti pure senza modificarle (per esempio i contratti rigorosi e le ricevute). Restano nel repository perché V5 le importa e
perché test e preflight ne calcolano l'hash. Altri 13 moduli (sonde LangChain, dispatcher sintetici V2) non producono risultati e sono
elencati come "gruppo B" nella [mappa del codice](MAPPA_CODICE.md).

---

## 5. I file bloccati da hash

Venticinque file sorgente non si possono modificare, **nemmeno nei commenti**, perché i risultati e i protocolli congelati ne
registrano l'hash: cambiare un carattere farebbe fallire i controlli.

- **Hash git RQ1** (controllati da `rq2_protocol_identity_preflight.py`): `agent/graph_engine.py`, `model_factory.py`, `prompts.py`, `tool_factory.py`, `tools.py`; `evaluation/experiment_config.py`, `experiment_runner.py`, `evaluation20_campaign.py`, `evaluation20_preregister.py`; `harness/evidence_builder.py`, `harness/signal_catalog.py`, `harness/rules/rule_container_cpu.py`; `output/v2_task_contract.py`.
- **SHA-256 congelati** (valori nella tabella qui sotto): `evaluation/rq2_k_catalog.py`, `rq2_k_l1_preflight.py`, `rq2_k_l1_protocol.py`, `rq2_k_l2_execute.py`, `rq2_k_l2_scoring.py`, `rq2_k_records.py`, `rq2_k_rule_evaluation.py`, `rq2_k_rule_executor.py`, `rq2_rule_group_scorer.py`, `ood_class_inventory.py`, `ood_holdout_preflight.py`, `v2_case_window_audit.py`, e `agent/tools.py` (che sta in entrambi gli elenchi).

Per questo alcuni di questi file hanno commenti in inglese o senza docstring: sono rimasti com'erano.

Gli hash git dei file RQ1 sono scritti in `evaluation/rq2_protocol_identity_preflight.py` e li controllano i test.
Gli SHA-256 dei 13 file dell'elenco "SHA-256 congelati" sono questi; si verificano da `src/` con
`sha256sum <file>` (su Windows: `Get-FileHash <file> -Algorithm SHA256`):

| File (relativo a `src/`) | SHA-256 |
| --- | --- |
| `agent/tools.py` | `ec677c2f26d36109df3a6c614f5903333ddaa1b9e13e8c2cce844e5de464fab0` |
| `evaluation/ood_class_inventory.py` | `548b9fdcdb87f00a9c5bf917c17e0abbde08b97b5732c26d632903f761a55d81` |
| `evaluation/ood_holdout_preflight.py` | `10d4f328e530753c1b6b2805bf3ed6302e7291b1be148620c2cbdd848bd515d7` |
| `evaluation/rq2_k_catalog.py` | `c11d8b96f7210f6249ab9e8760d653e7442f14c2250263e48e3b08f2bc38e11f` |
| `evaluation/rq2_k_l1_preflight.py` | `673ab046419f8866665c83b383c22f41a072efdbb1d89a7a92b6ea3d07953e46` |
| `evaluation/rq2_k_l1_protocol.py` | `8de0ab363bad887512e6cd2811045210f709b569ad8e714092114306f7991065` |
| `evaluation/rq2_k_l2_execute.py` | `1b79ed35068b12b906371e7950badd3926be6e7ad03f86859303fa04c7d371e4` |
| `evaluation/rq2_k_l2_scoring.py` | `6287f51abf0dbbec1d19d2eb3f7094063a542fdfc5f717a6eea40c19d7eec388` |
| `evaluation/rq2_k_records.py` | `3a0a1641dfd6cef7660ab75794b0518462f8391e969e4326f024ed3eb3451982` |
| `evaluation/rq2_k_rule_evaluation.py` | `43b1dd98379ff49a50ccabada609b2e05ae4193a57bad03f4a5828fd2acda5de` |
| `evaluation/rq2_k_rule_executor.py` | `ed105d707dabb91f700409565fb55f075fa474fb0b712129a3d5798c1c3df1d8` |
| `evaluation/rq2_rule_group_scorer.py` | `c66c921d6b7e9d7274a2cedd2f7092976818b44cd3b08755c344b044648a6020` |
| `evaluation/v2_case_window_audit.py` | `ebddc1312543e5b8eb8847c1c4267549681b895dbad93e82b4685abc501b68f0` |

---

## 6. Come rieseguire i controlli

Dalla radice del progetto, con le dipendenze di `requirements.txt` installate (nessuna chiave API: i test sono offline):

```bash
python -m pytest        # tutti i test offline
```

Le chiavi dei modelli non sono mai nel repository: si leggono solo dalle variabili d'ambiente (o dai Secrets di Colab).
I dati grezzi di OpenRCA non sono inclusi e si scaricano dal benchmark originale.
