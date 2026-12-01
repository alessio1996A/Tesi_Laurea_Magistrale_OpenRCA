# Refactoring dei commenti: regole e controlli

Obiettivo: commenti e docstring in italiano, con ogni passo spiegato, **senza cambiare il comportamento del codice**.
Si lavora su un ramo a parte e si confronta sempre con un commit di partenza noto (`--base`).

## Regole

1. Si modificano **solo** commenti (`#`), docstring e righe vuote. Nessuna istruzione, nome, costante, stringa, prompt,
   etichetta di guasto, identificativo del benchmark o nome di API.
2. **25 file non si toccano nemmeno con un commento**, perche' un hash li protegge:
   - 13 con SHA-256 congelato (consolidamento del 16 novembre 2026, sez. 7.2; i valori sono in `controlla_solo_commenti.py`): `agent/tools.py` e i moduli `rq2_k_*`, `rq2_rule_group_scorer`,
     `ood_class_inventory`, `ood_holdout_preflight`, `v2_case_window_audit`;
   - 13 con hash git verificato da `evaluation/rq2_protocol_identity_preflight.py` (sorgenti RQ1 di EVALUATION20: `agent/prompts.py`,
     `graph_engine.py`, `model_factory.py`, `tool_factory.py`, `harness/evidence_builder.py`, `signal_catalog.py`,
     `harness/rules/rule_container_cpu.py` (R01), `output/v2_task_contract.py`, `evaluation/experiment_*`, `evaluation20_*`);
   - `agent/tools.py` e' in entrambi gli elenchi: in totale 25 file distinti.
3. Nessuno spostamento o ridenominazione di file: i percorsi compaiono nei record e negli hash. Le cancellazioni sono ammesse solo per
   moduli non protetti da hash e non richiesti da test o preflight (e' cosi' che la pulizia del codice ha rimosso 44 moduli); si
   verificano con `--consenti-cancellazioni`.
4. Non si riscrive la storia dei branch (niente rebase, niente force-push).
5. Non rieseguire L2b (o altri passi che verificano la catena dei file congelati): sono legati ai commit della cronologia originale.
6. **Niente docstring su classi Pydantic (`BaseModel`) e su funzioni `@tool`**: la loro docstring viene inviata al modello
   (descrizione dello schema in `with_structured_output`, descrizione del tool). Per documentarle si usano solo commenti `#`.
   Il controllo AST ignora le docstring, quindi lo verifica un controllo apposito (punto 5 del controllore).
7. **Se un modulo usa `__doc__` come descrizione di `--help`** (`argparse.ArgumentParser(description=__doc__)`), la sua docstring
   resta identica all'originale e la guida alla lettura si scrive in un blocco di commenti `#` subito sotto; se il modulo usa solo
   `__doc__.splitlines()[0]`, la prima riga resta identica e il resto si puo' ampliare. Il controllore avvisa se il testo di
   `--help` cambia.

## Controlli (dalla radice del progetto)

    python tools/refactoring/controlla_solo_commenti.py --base HEAD      # modifiche non ancora committate
    python tools/refactoring/controlla_solo_commenti.py --base HEAD --consenti-cancellazioni   # come sopra, ammettendo cancellazioni di file non protetti
    python tools/refactoring/controlla_solo_commenti.py --base main                  # tutto il ramo di lavoro rispetto a main

Se si usa un ramo come riferimento, deve essere aggiornato (`git fetch origin`, meglio `origin/<ramo>`): un riferimento indietro mostrerebbe "modifiche" non dovute al refactoring.

Esce con codice 0 solo se: i 25 file protetti sono identici; nessun file di `src/` e' stato cancellato o rinominato (salvo, con `--consenti-cancellazioni`, la cancellazione di file non protetti); per ogni
file modificato l'albero sintattico (senza docstring) e' uguale a quello del riferimento; la docstring di nessuna classe Pydantic
e di nessuna funzione `@tool` e' cambiata.

Poi i test completi (devono dare lo stesso esito di prima della modifica):

    $env:PYTHONPATH = "src;src/tests"; python -m pytest src/tests -q -p no:cacheprovider      # PowerShell
    PYTHONPATH=src:src/tests python -m pytest src/tests -q -p no:cacheprovider                 # Colab/Linux

## Mappa del codice

`docs/note_tecniche/MAPPA_CODICE.md` si rigenera con `python tools/refactoring/genera_mappa_codice.py` (legge `tools/refactoring/elenco_moduli.md`): per ogni modulo mostra gruppo, scopo,
protezione da hash e stato dei commenti (misurato).
