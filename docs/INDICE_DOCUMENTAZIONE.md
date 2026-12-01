# Indice della documentazione

Documenti che descrivono i risultati, i protocolli e le decisioni del lavoro di tesi. Il testo della tesi è il
documento di riferimento; qui ci sono le fonti tecniche da cui provengono i numeri.

I documenti sono scritti **alla data indicata nel nome** e non sono stati riscritti: dove citano commit, tag,
branch o file di lavoro non presenti in questo repository, si tratta della cronologia originale dello sviluppo,
conservata dall'autore in archivio.

## Punto di partenza

| Documento | Contenuto |
| --- | --- |
| [README principale](../README.md) | Obiettivi, varianti, risultati finali RQ1 e RQ2, struttura, come eseguire i test |
| [Guida al codice](../src/README.md) | Come orientarsi tra i moduli di `src/` |
| [Mappa del codice](MAPPA_CODICE.md) | Ogni modulo: scopo, protezione da hash, stato dei commenti (generata da `tools/refactoring/genera_mappa_codice.py`) |
| [Architettura del sistema](ARCHITETTURA_E_RISULTATI_V3.md) | Pipeline, tool, planner e verifica. I risultati in coda a questo documento sono quelli della campagna di sviluppo (8 incidenti, 1 modello): i risultati finali sono nel documento RQ1 qui sotto |

## RQ1 — Harness per la Root Cause Analysis

| Documento | Contenuto |
| --- | --- |
| [RQ1: risultati normalizzati rispetto ad A0](RQ1_NORMALIZZAZIONE_RISULTATI_2026-11-19.md) | I 300 tentativi di EVALUATION20: punteggio, token e tempo, medie di cella, multipli rispetto ad A0, intervalli di confidenza, limiti |

## RQ2 — Dalla diagnosi alla regola

| Documento | Contenuto |
| --- | --- |
| [Consolidamento scientifico e operativo](CONSOLIDAMENTO_SCIENTIFICO_E_OPERATIVO_2026-11-16.md) | Stato finale di RQ1 e RQ2, risultati del run D→C→K (180 stadi), limiti, appendice con l'elenco dei moduli |
| [Congelamento L1/L2](RQ2_CONGELAMENTO_L1_L2_2026-11-16.md) | Protocollo di verifica delle regole candidate, congelato prima di eseguirla |
| [Esito della verifica operativa L2](RQ2_ESITO_L2_2026-11-16.md) | Verdetto `NON_VERIFICATA` sull'unica regola ammessa; che cosa si può e non si può affermare |
| [Ablazione D→K: protocollo](RQ2_ABLAZIONE_DK_PROTOCOLLO_2026-11-18.md) | K senza il passo C, congelato prima dell'esecuzione dei 60 K |
| [Ablazione D→K: risultati](RQ2_ABLAZIONE_DK_RISULTATI_2026-11-18.md) | Esiti dei 60 K senza causa e confronto cella per cella |
| [Ablazione D→K: L1 e L2](RQ2_ABLAZIONE_DK_L1_L2_RISULTATI_2026-11-18.md) | Lettura delle 8 candidate senza causa con gli stessi criteri del run congelato |
| [Registro delle decisioni](REGISTRO_DECISIONI_RQ2.md) | Decisioni di protocollo in ordine cronologico, con le motivazioni |

## Dati sperimentali

- Scorer: lo scorer originale Microsoft OpenRCA, commit `2a481ae63cb045c3eadbeca9eddaa10ec1151979`.
- I dati grezzi di OpenRCA non sono nel repository (si scaricano dal benchmark originale).
- Predizioni, punteggi ufficiali e report delle analisi: Google Drive, `Tesi_OpenRCA/data/…`. I documenti
  citano il percorso e lo SHA-256 di ogni report.
