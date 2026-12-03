# Harness Engineering for LLM-based Root Cause Analysis

Tesi di laurea magistrale in Ingegneria Informatica — Alessio Tornabene, Università degli Studi di Catania.
Relatore: Prof. Giovanni Morana. Anno accademico 2025/2026.

**Testo completo della tesi:** [docs/Tesi_Magistrale_Harness_Engineering_RCA.pdf](docs/Tesi_Magistrale_Harness_Engineering_RCA.pdf).

Il progetto studia come un **harness deterministico** (raccolta e selezione delle evidenze, regole
diagnostiche, pianificazione delle verifiche) possa rendere più accurato ed efficiente un agente LLM che
cerca la causa di un guasto in un sistema distribuito. Il banco di prova è **OpenRCA 1.0, sistema Market**
(metriche, log e trace di un'applicazione a microservizi). I modelli non vengono riaddestrati.

## 1. Domande di ricerca

**RQ1 — L'harness migliora la Root Cause Analysis?**
Cinque varianti dell'agente, ottenute aggiungendo un componente alla volta, vengono confrontate con la
baseline su accuratezza (punteggio ufficiale OpenRCA), token e tempo.

**RQ2 — La conoscenza dell'LLM può diventare una regola dell'harness?**
Su quattro classi di guasto che le regole dell'harness non coprono (picco di CPU del nodo, carico di I/O in
scrittura del container, terminazione di processo del container, packet loss del container) l'LLM investiga
i guasti, propone una regola candidata e la regola viene sottoposta a una verifica operativa
pre-registrata. Solo una regola che supera la verifica potrebbe entrare nell'harness.

## 2. Le cinque varianti dell'agente (RQ1)

| Variante | ID storico nei file dei risultati | Che cosa aggiunge |
| --- | --- | --- |
| **A0** | `A0` | Baseline LangGraph in stile ReAct con cinque tool (metriche di servizio, container e nodo, log, trace) |
| **A1** | `A1_V2` | A0 + evidenze preparate in modo deterministico (rilevatori di anomalie, qualità delle serie, riepilogo compatto) |
| **A1_8R** | `A1` | A1 + otto regole diagnostiche (R01, R02, R06–R11) |
| **A1_8R_Planning** | `A1_VERIFY` | A1_8R + pianificatore deterministico di verifiche mirate |
| **A1_PAVE** | `A1_VERIFY_ST` | Planning + contesto strutturale e temporale *ispirato* a PAVE |

`A1_PAVE` è un nome sintetico: la variante non implementa PAVE per intero e non dimostra causalità.
Gli ID storici restano nei file dei risultati e nei protocolli già congelati; la conversione è in
`src/agent/variant_names.py`.

## 3. Risultati RQ1 — EVALUATION20

**Disegno.** 20 incidenti Market × 3 modelli (Gemini, Claude Sonnet, Claude Haiku) × 5 varianti = 300
tentativi, una esecuzione per cella; 295 hanno un punteggio ufficiale (le altre 5, tutte Gemini, sono
errori 503 del provider mai riprovati). Punteggio calcolato con lo scorer originale Microsoft OpenRCA, commit
`2a481ae63cb045c3eadbeca9eddaa10ec1151979`. La ground truth non è visibile all'agente: serve solo allo scoring.

Le tabelle riportano la media di cella e il multiplo rispetto ad A0 *dello stesso modello*. Un asterisco
(\*) indica che l'intervallo di confidenza al 95% della differenza da A0 esclude lo zero (bootstrap sugli
incidenti, 10.000 estrazioni, seme 20261119, non corretto per confronti multipli).

**Punteggio medio OpenRCA (scala 0–1)**

| Variante | Gemini | Sonnet | Haiku |
| --- | ---: | ---: | ---: |
| A0 | 0,079 | 0,117 | 0,142 |
| A1 | 0,167 (×2,11) | 0,396 (×3,40) \* | 0,229 (×1,62) |
| A1_8R | 0,116 (×1,46) | 0,433 (×3,72) \* | 0,275 (×1,94) |
| A1_8R_Planning | 0,221 (×2,79) | 0,366 (×3,15) \* | 0,241 (×1,71) |
| A1_PAVE | 0,215 (×2,72) | 0,504 (×4,33) \* | 0,321 (×2,27) |

**Token totali per run, rispetto ad A0** (A0 in valore assoluto: Gemini 34.864, Sonnet 122.215, Haiku 132.416)

| Variante | Gemini | Sonnet | Haiku |
| --- | ---: | ---: | ---: |
| A1 | ×1,23 \* | ×0,77 \* | ×0,60 \* |
| A1_8R | ×1,54 \* | ×0,77 \* | ×0,54 \* |
| A1_8R_Planning | ×1,11 | ×0,55 \* | ×0,64 \* |
| A1_PAVE | ×1,07 | ×0,60 \* | ×0,58 \* |

**Tempo end-to-end per run, rispetto ad A0** (A0 in valore assoluto: Gemini 83,8 s, Sonnet 158,6 s, Haiku 216,5 s)

| Variante | Gemini | Sonnet | Haiku |
| --- | ---: | ---: | ---: |
| A1 | ×0,93 | ×0,81 | ×0,57 \* |
| A1_8R | ×1,00 | ×0,79 | ×0,45 \* |
| A1_8R_Planning | ×0,82 | ×0,62 \* | ×0,52 \* |
| A1_PAVE | ×0,77 \* | ×0,70 \* | ×0,44 \* |

**Lettura.**
- Con **Sonnet** tutte e quattro le varianti con harness migliorano il punteggio in modo distinguibile da zero, e
  usano meno token (da ×0,55 a ×0,77). La differenza appaiata A1 − A0 è +0,2795 su 20 coppie.
- Con **Haiku** e **Gemini** il punteggio medio sale in tutte le varianti, ma con 20 incidenti nessun
  intervallo esclude lo zero: sono stime puntuali, non effetti dimostrati. La mediana del punteggio resta 0 in
  tutte le varianti di questi due modelli: le medie sono trainate da una minoranza di incidenti.
- Sui **token** l'harness fa risparmiare con Sonnet e Haiku e costa di più con Gemini (A1 e A1_8R).
- I multipli rispetto ad A0 sono ingranditi dal fatto che A0 ha punteggi bassi: accanto al multiplo va
  letta la differenza assoluta e il suo intervallo, riportati in
  [docs/RQ1_risultati.md](docs/RQ1_risultati.md).
- I modelli non vengono confrontati tra loro: i token sono contati in modo diverso da provider diversi.

**Limiti.** Analisi post hoc di dati congelati; una esecuzione per cella, quindi la variabilità tra esecuzioni non
è misurata; un solo sistema (Market) e 20 incidenti; le otto regole coprono otto delle quindici classi di
guasto; intervalli non corretti per confronti multipli. Il codice è stato scritto con Claude Sonnet 5.5, che è
anche uno dei tre modelli valutati: conflitto di interesse dichiarato tra le minacce alla validità.

## 4. Risultati RQ2 — dalla diagnosi alla regola

**Pipeline.** Per ogni incidente di discovery tre stadi: **D** (diagnosi con i tool), **C** (spiegazione della
causa) e **K** (proposta di una pseudo-regola deterministica). 4 incidenti × 3 modelli × 5 varianti × 3 stadi =
180 stadi.

| Passo | Esito |
| --- | --- |
| Stadi D e C | 120 su 120 completi |
| Stadi K | 60: **8 regole candidate**, 49 `insufficient_evidence`, 3 non validi con il contratto strict |
| Lettura delle 8 candidate (L1, senza ground truth) | 5 non formalizzabili sul catalogo nodo/container; 2 eseguibili ma non classificabili; **1 formalizzabile e ammessa a verifica** |
| Verifica operativa (L2) su 10 gruppi di incidenti sigillati | **`NON_VERIFICATA`**: 2 falsi positivi su 7 gruppi negativi, nessun positivo completo osservabile, 3 positivi non osservabili |
| Ablazione D→K (K senza il passo C) | 8 candidate su 60 anche senza C, ma solo 3 su 8 coincidono; nessuna ammessa a L2 |

**Conclusione.** La pipeline sa generare regole candidate, ma nessuna è diventata conoscenza verificata: la
verifica ha funzionato come filtro e la regola non selettiva non è entrata nell'harness. Non si afferma che un
LLM non possa produrre regole verificabili per queste classi: il risultato riguarda una regola, un campione di
10 gruppi e 3 positivi. Dettagli, limiti e cause plausibili (ipotesi, non provate):
[docs/RQ2_esito_L2.md](docs/RQ2_esito_L2.md) e, per l'ablazione D→K,
nella [sintesi del progetto](docs/Sintesi_progetto_OpenRCA.pdf) (pagine 10–11).

## 5. Struttura del repository

```text
src/
  agent/        Grafi LangGraph, prompt, factory dei modelli, cinque tool, nomi delle varianti
  harness/      Evidenze, rilevatori di anomalie, otto regole, pianificatore, contesto strutturale/temporale
  output/       Contratti di output e validazione JSON per task
  evaluation/   Configurazione, runner, scoring, campagne RQ1 e pipeline RQ2 (D→C→K, verifica L1/L2)
  tests/        Test offline (senza chiamate ai modelli), compresi quelli di EVALUATION20
data/          Risultati sperimentali finali di RQ1 e RQ2 (descrizione in data/README.md)
docs/          Tesi (PDF), sintesi del progetto (PDF), risultati RQ1, esito L2, mappa del codice, come funziona il codice
pytest.ini, requirements.txt
```

Guida ai moduli: [src/README.md](src/README.md). Indice dei documenti: [docs/INDICE_DOCUMENTAZIONE.md](docs/INDICE_DOCUMENTAZIONE.md).

## 6. Eseguire i test

I test sono offline: non chiamano alcun modello e non richiedono chiavi API. Dalla radice del progetto,
con le dipendenze di `requirements.txt` installate (`pip install -r requirements.txt`, che include `pytest`).

La configurazione sta in `pytest.ini` (percorsi dei moduli compresi): non serve impostare variabili d'ambiente.

```bash
python -m pytest
```

In Colab: `!python -m pytest`.

## 7. Dati, riproducibilità e cronologia

- **Dataset.** I dati grezzi di OpenRCA (metriche, log, trace) non sono nel repository: si scaricano dal
  benchmark originale.
- **Risultati.** Predizioni, punteggi ufficiali e report delle analisi finali (RQ1 e RQ2) sono in `data/`, con gli
  stessi percorsi che usa il codice e che citano i documenti in `docs/`; elenco e provenienza in [data/README.md](data/README.md).
  Le campagne di sviluppo (8 incidenti) e le prove preliminari di RQ2 non sono nel repository: restano nell'archivio
  dell'autore.
- **Chiavi API.** Mai nel repository: variabili d'ambiente o Secrets di Colab.
- **Cronologia.** I documenti citano commit e tag dello sviluppo (per esempio `6747eecc…`, `ddb2ca49…`).
  Appartengono alla cronologia originale del lavoro, conservata dall'autore in archivio: questo repository
  contiene lo stato finale del progetto. Gli identificativi dei protocolli e i percorsi dei moduli sono
  rimasti invariati proprio perché compaiono nei record e negli hash congelati.
- **Moduli protetti da hash.** Alcuni file sorgente sono verificati da hash (25 file; elenco e SHA-256 in
  [docs/COME_FUNZIONA_IL_CODICE.md](docs/COME_FUNZIONA_IL_CODICE.md#5-i-file-bloccati-da-hash)): non vanno modificati nemmeno nei commenti.
- **Codice rimosso.** Dallo stato finale sono stati tolti 44 moduli che nessun risultato richiede (campagne RQ1
  storiche, audit in sola lettura, script manuali, prototipi RQ2 precedenti a V5) e i 36 file di test che li
  riguardavano. Restano nella cronologia git, ultimo commit che li contiene: `386ba18`.

## 8. Documentazione

- [Testo della tesi (PDF)](docs/Tesi_Magistrale_Harness_Engineering_RCA.pdf)
- [Sintesi del progetto (PDF, 12 pagine)](docs/Sintesi_progetto_OpenRCA.pdf)
- [Indice dei documenti](docs/INDICE_DOCUMENTAZIONE.md)
- [Come funziona il codice: flusso di RQ1 e RQ2](docs/COME_FUNZIONA_IL_CODICE.md)
- [RQ1: risultati normalizzati rispetto ad A0](docs/RQ1_risultati.md)
- [RQ2: esito della verifica operativa](docs/RQ2_esito_L2.md)
- [Mappa del codice](docs/MAPPA_CODICE.md)

## 9. Licenza

Codice e documenti sono rilasciati con licenza MIT: vedi [LICENSE](LICENSE).
