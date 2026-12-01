Fonte: report `rq1_normalization_v1`, protocollo `openrca_harness_evaluation20_cross_model_v1`. Riferimento: A0 dello stesso modello. Run con punteggio: 295 su 300 (20 incidenti). Intervalli al 95% per ricampionamento degli incidenti (10000 estrazioni, seme 20261119), non corretti per confronti multipli.

**Tabella 1. Punteggio medio (scala 0-1)**

| Modello | Variante | n | Media | x A0 | Differenza da A0 (punti) | IC95% della differenza | IC95% di x A0 | IC della differenza esclude 0 |
|---|---|---:|---:|---:|---:|---|---|---|
| gemini | A0 | 19 | 0,079 | rif. | rif. | n.a. | n.a. | n.a. |
| gemini | A1 | 19 | 0,167 | 2,11 | +0,088 | [-0,026; +0,211] | [0,78; 8,78] | no |
| gemini | A1_8R | 18 | 0,116 | 1,46 | +0,037 | [-0,062; +0,140] | [0,42; 5,88] | no |
| gemini | A1_8R_Planning | 20 | 0,221 | 2,79 | +0,142 | [-0,027; +0,320] | [0,78; 14,32] | no |
| gemini | A1_PAVE | 19 | 0,215 | 2,72 | +0,136 | [-0,022; +0,294] | [0,83; 13,18] | no |
| sonnet | A0 | 20 | 0,117 | rif. | rif. | n.a. | n.a. | n.a. |
| sonnet | A1 | 20 | 0,396 | 3,40 | +0,280 | [+0,100; +0,467] | [1,48; 15,14] | si' |
| sonnet | A1_8R | 20 | 0,433 | 3,72 | +0,317 | [+0,134; +0,509] | [1,75; 16,50] | si' |
| sonnet | A1_8R_Planning | 20 | 0,366 | 3,15 | +0,250 | [+0,075; +0,450] | [1,38; 14,00] | si' |
| sonnet | A1_PAVE | 20 | 0,504 | 4,33 | +0,388 | [+0,200; +0,588] | [2,04; 19,50] | si' |
| haiku | A0 | 20 | 0,142 | rif. | rif. | n.a. | n.a. | n.a. |
| haiku | A1 | 20 | 0,229 | 1,62 | +0,087 | [-0,100; +0,275] | [0,50; 5,91] | no |
| haiku | A1_8R | 20 | 0,275 | 1,94 | +0,134 | [-0,091; +0,350] | [0,62; 8,24] | no |
| haiku | A1_8R_Planning | 20 | 0,241 | 1,71 | +0,100 | [-0,117; +0,317] | [0,47; 7,33] | no |
| haiku | A1_PAVE | 20 | 0,321 | 2,27 | +0,179 | [-0,066; +0,413] | [0,73; 9,84] | no |

**Tabella 2. Token totali medi per run**

| Modello | Variante | n | Media | x A0 | Differenza da A0 (token) | IC95% della differenza | IC95% di x A0 | IC della differenza esclude 0 |
|---|---|---:|---:|---:|---:|---|---|---|
| gemini | A0 | 19 | 34864 | rif. | rif. | n.a. | n.a. | n.a. |
| gemini | A1 | 19 | 42839 | 1,23 | +7975 | [+115; +16159] | [1,00; 1,48] | si' |
| gemini | A1_8R | 18 | 53731 | 1,54 | +18867 | [+10143; +28693] | [1,28; 1,85] | si' |
| gemini | A1_8R_Planning | 20 | 38530 | 1,11 | +3666 | [-687; +8199] | [0,98; 1,25] | no |
| gemini | A1_PAVE | 19 | 37438 | 1,07 | +2574 | [-1979; +7579] | [0,95; 1,22] | no |
| sonnet | A0 | 20 | 122215 | rif. | rif. | n.a. | n.a. | n.a. |
| sonnet | A1 | 20 | 94429 | 0,77 | -27786 | [-56596; -196] | [0,58; 1,00] | si' |
| sonnet | A1_8R | 20 | 93957 | 0,77 | -28258 | [-56399; -506] | [0,58; 1,00] | si' |
| sonnet | A1_8R_Planning | 20 | 67787 | 0,55 | -54429 | [-78814; -29700] | [0,45; 0,70] | si' |
| sonnet | A1_PAVE | 20 | 73199 | 0,60 | -49017 | [-73111; -24850] | [0,49; 0,75] | si' |
| haiku | A0 | 20 | 132416 | rif. | rif. | n.a. | n.a. | n.a. |
| haiku | A1 | 20 | 80048 | 0,60 | -52368 | [-70178; -33607] | [0,49; 0,73] | si' |
| haiku | A1_8R | 20 | 72115 | 0,54 | -60301 | [-82288; -37655] | [0,41; 0,70] | si' |
| haiku | A1_8R_Planning | 20 | 84340 | 0,64 | -48076 | [-68584; -27603] | [0,53; 0,77] | si' |
| haiku | A1_PAVE | 20 | 76851 | 0,58 | -55564 | [-73023; -37093] | [0,48; 0,69] | si' |

**Tabella 3. Tempo end-to-end medio per run**

| Modello | Variante | n | Media | x A0 | Differenza da A0 (secondi) | IC95% della differenza | IC95% di x A0 | IC della differenza esclude 0 |
|---|---|---:|---:|---:|---:|---|---|---|
| gemini | A0 | 19 | 83,8 | rif. | rif. | n.a. | n.a. | n.a. |
| gemini | A1 | 19 | 77,9 | 0,93 | -6,0 | [-27,0; +16,5] | [0,70; 1,22] | no |
| gemini | A1_8R | 18 | 84,1 | 1,00 | +0,3 | [-17,8; +17,3] | [0,81; 1,24] | no |
| gemini | A1_8R_Planning | 20 | 69,1 | 0,82 | -14,7 | [-32,7; +2,0] | [0,65; 1,03] | no |
| gemini | A1_PAVE | 19 | 64,6 | 0,77 | -19,2 | [-35,3; -2,2] | [0,63; 0,97] | si' |
| sonnet | A0 | 20 | 158,6 | rif. | rif. | n.a. | n.a. | n.a. |
| sonnet | A1 | 20 | 128,2 | 0,81 | -30,3 | [-75,7; +14,3] | [0,57; 1,10] | no |
| sonnet | A1_8R | 20 | 125,9 | 0,79 | -32,7 | [-75,8; +9,3] | [0,55; 1,06] | no |
| sonnet | A1_8R_Planning | 20 | 98,1 | 0,62 | -60,5 | [-100,0; -26,6] | [0,45; 0,81] | si' |
| sonnet | A1_PAVE | 20 | 110,3 | 0,70 | -48,2 | [-84,9; -15,2] | [0,53; 0,89] | si' |
| haiku | A0 | 20 | 216,5 | rif. | rif. | n.a. | n.a. | n.a. |
| haiku | A1 | 20 | 122,8 | 0,57 | -93,7 | [-127,5; -62,8] | [0,44; 0,69] | si' |
| haiku | A1_8R | 20 | 97,7 | 0,45 | -118,8 | [-163,5; -76,1] | [0,31; 0,62] | si' |
| haiku | A1_8R_Planning | 20 | 112,5 | 0,52 | -104,0 | [-145,9; -65,5] | [0,40; 0,66] | si' |
| haiku | A1_PAVE | 20 | 95,0 | 0,44 | -121,5 | [-155,8; -91,3] | [0,34; 0,54] | si' |

Nota sul punteggio: nei ricampionamenti in cui la media di A0 e' zero il rapporto non e' definito e quei ricampionamenti sono esclusi dall'intervallo del rapporto (per A1: gemini 121 su 10000, sonnet 100 su 10000, haiku 22 su 10000). Il rapporto con A0 basso ingigantisce le differenze piccole: l'intervallo della differenza e' il riferimento piu' stabile.

**Tabella 4. Variazione A1_8R -> A1_8R_Planning: ricalcolo e relazione del 9 novembre (media, tempo end-to-end)**

| Modello | Token ricalcolati | Token relazione | Tempo ricalcolato | Tempo relazione |
|---|---:|---:|---:|---:|
| sonnet | -27,9% | -27,9% | -22,1% | -22,1% |
| haiku | +17,0% | +17,0% | +15,2% | +15,2% |
| gemini | -28,3% | -27,8% | -17,8% | -17,2% |
