# Documentazione

Il testo della tesi è il documento di riferimento. Qui ci sono la sintesi del progetto e le note tecniche da cui
provengono i numeri.

## Sintesi del progetto

[Sintesi_progetto_OpenRCA.pdf](../Sintesi_progetto_OpenRCA.pdf) (12 pagine): dataset Market e split, risultati RQ1,
pipeline D→C→K, verifica L1/L2, ablazione D→K, che cosa si può e non si può affermare. Stato al 18 novembre 2026.

## Note tecniche

| Documento | Contenuto |
| --- | --- |
| [RQ1: risultati normalizzati rispetto ad A0](RQ1_NORMALIZZAZIONE_RISULTATI_2026-11-19.md) | I 300 tentativi di EVALUATION20: punteggio, token e tempo, medie di cella, multipli rispetto ad A0, intervalli di confidenza, limiti |
| [RQ2: esito della verifica operativa L2](RQ2_ESITO_L2_2026-11-16.md) | Verdetto `NON_VERIFICATA` sull'unica regola ammessa; che cosa si può e non si può affermare |
| [Mappa del codice](MAPPA_CODICE.md) | Ogni modulo di `src/`: scopo, protezione da hash, stato dei commenti (generata da `tools/refactoring/genera_mappa_codice.py`) |

Altri punti di partenza: [README principale](../../README.md) (obiettivi, varianti, risultati finali, come eseguire i
test) e [guida al codice](../../src/README.md) (come orientarsi tra i moduli).

## Nota sui riferimenti

Le note tecniche sono scritte **alla data indicata nel nome** e non sono state riscritte. Dove citano il
"consolidamento", il "registro delle decisioni", i protocolli dell'ablazione D→K, commit, tag o branch, si tratta dei
documenti di lavoro e della cronologia originale dello sviluppo: il loro contenuto è confluito nella tesi e nella
sintesi, e gli originali sono conservati dall'autore in archivio.

## Dati sperimentali

- Scorer: lo scorer originale Microsoft OpenRCA, commit `2a481ae63cb045c3eadbeca9eddaa10ec1151979`.
- I dati grezzi di OpenRCA non sono nel repository (si scaricano dal benchmark originale).
