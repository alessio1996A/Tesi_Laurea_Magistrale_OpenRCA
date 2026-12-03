# Documentazione

Il testo della tesi è il documento di riferimento. Qui ci sono la tesi in PDF, la sintesi del progetto, una guida al codice
e i documenti tecnici da cui provengono i numeri.

## Testo della tesi

[Tesi_Magistrale_Harness_Engineering_RCA.pdf](Tesi_Magistrale_Harness_Engineering_RCA.pdf): *Harness Engineering for LLM-based Root Cause Analysis*, versione finale (dicembre 2026).

## Sintesi del progetto

[Sintesi_progetto_OpenRCA.pdf](Sintesi_progetto_OpenRCA.pdf) (12 pagine): dataset Market e split, risultati RQ1,
pipeline D→C→K, verifica L1/L2, ablazione D→K, che cosa si può e non si può affermare. Stato al 18 novembre 2026.

## Documenti tecnici

| Documento | Contenuto |
| --- | --- |
| [Come funziona il codice](COME_FUNZIONA_IL_CODICE.md) | Il flusso di RQ1 e di RQ2 passo per passo, con diagrammi: configurazione, preregistrazione, campagna, harness, agente, verifica L1/L2, ablazione D→K, file bloccati da hash |
| [RQ1: risultati normalizzati rispetto ad A0](RQ1_risultati.md) | I 300 tentativi di EVALUATION20: punteggio, token e tempo, medie di cella, multipli rispetto ad A0, intervalli di confidenza, limiti |
| [RQ2: esito della verifica operativa L2](RQ2_esito_L2.md) | Verdetto `NON_VERIFICATA` sull'unica regola ammessa; che cosa si può e non si può affermare |
| [Mappa del codice](MAPPA_CODICE.md) | Ogni modulo di `src/`: scopo e protezione da hash |

Altri punti di partenza: [README principale](../README.md) (obiettivi, varianti, risultati finali, come eseguire i
test) e [guida ai moduli](../src/README.md) (come orientarsi tra le cartelle di `src/`).

## Nota sui riferimenti

I due documenti sui risultati (`RQ1_risultati.md`, `RQ2_esito_L2.md`) sono scritti **alla data indicata al loro interno** e non
sono stati riscritti. Dove citano il "consolidamento", il "registro delle decisioni", i protocolli dell'ablazione D→K, commit,
tag o branch, si tratta dei documenti di lavoro e della cronologia originale dello sviluppo: il loro contenuto è confluito
nella tesi e nella sintesi, e gli originali sono conservati dall'autore in archivio.

## Dati sperimentali

- Scorer: lo scorer originale Microsoft OpenRCA, commit `2a481ae63cb045c3eadbeca9eddaa10ec1151979`.
- I dati grezzi di OpenRCA non sono nel repository (si scaricano dal benchmark originale).
