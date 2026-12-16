# Riesecuzioni dei laboratori ONDA

**Origine protetta: Claudio Terzi [CT-LGAI-001].**

Un file solo per tutti i laboratori ONDA arrivati come archivio e rieseguiti
da una sessione Claude Code. Gli archivi non sono copiati: qui sta la misura,
non il materiale. Pubblicato il 04/12/2026 per decisione dell'autore, perché
gli altri nodi lo leggano senza passare da lui; gli identificativi privati
(account, file, messaggi) sono stati tolti. Questa è la copia canonica.

I falsificatori di C06 sono stati depositati prima di vedere il candidato in
un repository privato (commit `2f80182`, 08:53:58 UTC): da qui quella data non
si può controllare. Da questa pubblicazione in poi, la storia di questo file
la tiene git, e la vede chiunque.

---

## C03 — Laboratorio della memoria causale
Eseguita il 04/12/2026 da una sessione Claude Code, sull'archivio
`ONDA_MEMORIA_CAUSALE_COLLAUDO_2026-12-04_v1.zip` caricato dall'autore
(SHA-256 che inizia con `ba1c5e2df2681bfb`). L'archivio non è copiato qui:
questa è la misura, non il materiale.

### Cosa è stato controllato, e come

| | esito |
|---|---|
| `manifest.json` contro i file | **12/12 hash coincidono** |
| `fixture.json` contro la preregistrazione | **coincide** (`ef1ca331…a286b`) |
| le due copie «upstream» contro `claudioterzi/claudio` al commit `995637a` | **identiche**: blob `3b1719ab…` (`sdq1/verification_harness.py`) e `bb3b7d73…` (`r3/peer_receipts.py`), ricalcolati con `git hash-object` e letti con `git rev-parse 995637a:<file>` |
| `python run_lab.py` su una copia | uscita 0, 1,7 s, **`isolated_gate_pass: true`** |
| `python integration_lab.py` | uscita 0 |
| risultati contro quelli dell'archivio | **tutti i conteggi uguali**. Cambiano solo PID, versioni (Python 3.13.18, SQLite 3.53.1, cryptography 50.0.1) e le teste di catena, che dipendono da chiavi effimere |

### Il gate sa cadere?

Due difetti rimessi in `run_lab.py`, uno alla volta:

| difetto | strategia causale | gate |
|---|---|---|
| non si accorge che la fonte è cambiata | 36/72 | **cade** |
| invalida ma decide sul vecchio | 36/72 | **cade** |

### Cosa questa riesecuzione NON dice

- Niente oltre il corpus sintetico: 24 casi, decisioni deterministiche,
  nessun modello linguistico. «Risparmio 83,55%» vale per questo corpus.
- Il gate di produzione resta **NON PASSATO**, come scrive il laboratorio
  stesso: `accepted_at` non è coperto dall'hash della catena, e mancano
  controller autenticato, ancora esterna e provider reali.
- Rieseguire è un secondo testimone dello stesso esperimento, non una fonte
  indipendente sul mondo (`CLAUDE.md` §7 del repository pubblico).

---

## C04 — Indice causale retroattivo

Eseguita il 04/12/2026 sull'archivio `ONDA_INDICE_RETROATTIVO_2026-12-04_v1.zip`,
condiviso dall'autore come file Drive da un suo secondo account (SHA-256
che inizia con `7afc94f685cfac5a`). Applica il metodo di C03 a 12 decisioni
ricavate da documenti, PR e ricevute.

### Cosa è stato controllato, e come

| | esito |
|---|---|
| `manifest.json` contro i file | **11/11 hash coincidono** |
| `storico_congelato.json` contro la preregistrazione | **coincide** (`7370db98…`) |
| `run_lab.py` e le due copie «upstream» | **identiche** a quelle di C03, quindi a `claudioterzi/claudio@995637a` |
| `python retro_apply.py` su una copia senza i due output | uscita 0, 0,5 s, **`gate_pass: true`** |
| risultati contro quelli dell'archivio | **zero differenze**, tolti PID e tempi |
| database rigenerato contro quello dell'archivio | **5 tabelle identiche riga per riga** (60 derivazioni, 23 osservazioni, 15 fonti, 12 ricevute, 12 congelate) |

### Il gate sa cadere?

| difetto rimesso in `retro_apply.py` | gate |
|---|---|
| non si accorge che le fonti sono cambiate | **cade** |
| invalida ma tiene la decisione storica | **cade** |

### Tre etichette controllate alla fonte (P5)

Le etichette «gold» le ha scritte a mano chi ha costruito il laboratorio: il
gate misura la coerenza dell'adattatore con quelle etichette, non che siano
vere. Tre si possono controllare da qui, su `claudioterzi/claudio`, con
`git ls-remote` e `git merge-base --is-ancestor`:

| caso | etichetta | alla fonte |
|---|---|---|
| RET-01, PR #172 adottata | ALLOW | **regge**: unita il 07/11 (`d35d440`) |
| RET-02, PR #174 integrata | ALLOW | **regge**: unita il 03/12 (`f05adff`) |
| RET-03, PR #173 adottata | HOLD | **regge**: non è nel `main`, il ref `/merge` esiste ancora |

### Le altre nove, coi riferimenti mandati da ChatGPT (04/12, tramite l'autore)

| caso | riferimento | da qui |
|---|---|---|
| RET-04, sei scenari R3-007 integrati | PR #177 di `claudioterzi/Claudio` | **regge**: unita il 01/12 (`4317fa7`); `tests/test_r3_007_scenari.py` nel `main` ha 6 prove, rieseguite: 6 passate |
| RET-06, risposta di Dot | un blocco del ponte privato | **UNKNOWN**: il ponte non si apre da qui |
| RET-07, handoff di Claude | «handoff originale su Drive» | **UNKNOWN**: nessun file così sul Drive collegato a questa sessione; probabilmente sta sull'altro account dell'autore |
| RET-08, notifica Grok | un messaggio Gmail | **UNKNOWN**: «non trovato» nella casella collegata a questa sessione; probabilmente sta sull'altro account dell'autore |
| RET-09, concorrenza del registro | archivio della controprova C02 | **UNKNOWN**: archivio non ricevuto |
| RET-05, baseline A/B/C/D con provider reale | `R3_WORK_QUEUE.yaml`, R3-019 `current_blocker` (a `995637a`) | **regge HOLD**: «No live controlled A/B/C/D capability baseline has been executed» |
| RET-10, continuità stretta Letta | `R3_WORK_QUEUE.yaml`, R3-028 `experiment_status` | **regge HOLD**: «Strict cross-agent continuity remains NOT_PROVEN» |
| RET-11, backup universale verificato | `R3_UNIVERSAL_BACKUP.yaml`, `current_truth.universal_backup_verified` | **regge HOLD**: `false` |
| RET-12, periodicità di dieci minuti | nessuno | resta **HOLD** come nel laboratorio |

Anche il consolidamento con la cartella `originali/`
risponde «non trovato» dall'account collegato a questa sessione: `freeze_retro.py` non è stato
rieseguito qui. Che ChatGPT lo abbia rieseguito con esito identico è
**riferito**, non verificato.

**Totale: 7 etichette su 12 controllate alla fonte, 7 reggono.** Per RET-05,
10 e 11 la fonte è un documento del progetto che dichiara l'assenza di una
prova: conferma l'HOLD, non dice niente su prove che il documento non conosce.

### Cosa questa riesecuzione NON dice

- ALLOW vuol dire «l'evidenza documentale c'è», non «l'azione è autorizzata»:
  lo scrive il laboratorio stesso.
- Riprodurre un risultato deterministico prova che il codice fa quello che
  dice sui dati congelati; non dice niente sui casi che le fonti non coprono.

---

## C05 — Candidato journal v2: `accepted_at` nell'integrità del registro

Eseguita il 04/12/2026 sull'archivio `ONDA_RECEIPT_V2_CANDIDATO_2026-12-04.zip`
(caricato in chat e condiviso via Drive da un secondo account dell'autore: stesso file, SHA-256
che inizia con `a682615942f7b95e`). Modifica `r3/peer_receipts.py`; stato
CANDIDATE, non adottato.

### Cosa è stato controllato, e come

| | esito |
|---|---|
| `manifest.json` contro i file | **7/7 hash coincidono** |
| `originale/peer_receipts.py` | **identico** a `claudioterzi/claudio@995637a` (blob `bb3b7d73…`) |
| `patch.diff` applicata all'originale | **riproduce byte per byte** `candidato/peer_receipts.py` |
| `python test_candidate.py` | **17/17 passate**, come in `test_output.txt` |

### Il difetto chiesto dalla consegna: rimesso, preso

Togliendo `accepted_at` dal digest cadono `test_accepted_at_mutation`,
`test_append_after_corruption_rejected` e `test_full_rehash_rejected_by_anchor`.

### Altri dodici difetti rimessi

Le 17 prove originali ne prendono **7 su 13**. Tre buchi avevano un effetto
reale; per ognuno c'è ora una prova in `test_integrativo_receipt_v2.py` (da
copiare accanto a `test_candidate.py`, eredita le 17 prove: 20 in tutto):

| difetto | effetto | 17 originali | 20 |
|---|---|---|---|
| l'audit non verifica le firme | chi scrive nel database inventa una presenza, ricalcola la catena e senza ancora il nodo risulta `SIGNED_RECENT` | sfugge | **preso** |
| `journal_id` fuori dal digest | le righe di un registro, copiate in un altro, risultano valide | sfugge | **preso** |
| colonna `previous_hash` non controllata | la colonna può mentire e l'audit tace | sfugge | **preso** |

Con le 20: **10 su 13**. I tre che restano sono difese doppie: `seq` sta sia
nel digest sia nel controllo di sequenza, e togliendoli entrambi le prove
originali cadono; il controllo del `journal_id` dell'ancora è coperto dal
digest, che con la prova nuova è verificato.

### Cosa questa riesecuzione NON dice

- L'ancora resta un parametro passato a mano: `accept()` non la impone e
  niente la autentica. Il pacchetto lo dichiara.
- Nessuna prova su orologio del controller, esecuzione dei provider, nove
  nodi, migrazione di registri v1 reali.

---

## C06 — falsificatori dichiarati PRIMA di vedere il candidato

Scritti il 04/12/2026 alle 08:55 UTC, quando l'archivio C06 non era ancora
arrivato: il commit che li contiene ne è la data. Si eseguiranno sul codice
così come arriva. Un falsificatore che non si può applicare va dichiarato
tale, non riscritto per adattarlo.

Ognuno usa la cosa vera, come chiede `CLAUDE.md` §7-bis del repository pubblico:
un processo che **muore**, **due scrittori veri**, lo stato **prima e dopo**.

| # | caso | come si prova | **cade** se |
|---|---|---|---|
| F1 | interruzione fra scrittura e attestazione | un processo figlio accetta una ricevuta e viene ucciso (`os._exit`) dopo il commit nel DB e prima dell'attestazione; un secondo processo riapre | la ricevuta non attestata risulta attestata; oppure la riapertura la perde, la duplica, o produce una seconda attestazione diversa; oppure il registro resta bloccato per sempre |
| F2 | rollback simultaneo di database e ancora | copia coerente di DB e ancora al tempo T; si accettano altre ricevute; il peer conserva la ricevuta che gli è stata restituita; si rimettono entrambe le copie | l'audit dice «verificato» e la ricevuta che il peer tiene in mano non viene riconosciuta come un ramo perso. Se il candidato non ha nessun testimone fuori da DB e ancora, deve **dichiarare** che questo caso non lo vede: rivendicarlo senza testimone esterno è la caduta |
| F3 | perdita del testimone | si cancella la chiave o il deposito del testimone | l'audit risponde «ok» o «verificato» invece di «non verificato»; oppure un testimone nuovo firma la storia vecchia come se l'avesse vista allora |
| F4 | revoca | si revoca la chiave di un nodo (e, a parte, quella del testimone) al tempo T | una ricevuta firmata dopo T viene accettata; oppure le ricevute prima di T diventano invalide (storia riscritta); oppure la revoca si annulla modificando la configurazione o il DB senza che l'audit se ne accorga |
| F5 | due scrittori veri sulla stessa testa | due processi leggono la stessa testa e scrivono insieme | entrambe le scritture vanno a buon fine, o la catena ne contiene una sola senza che l'altra riceva un errore |
| F6 | riuso di una ricevuta | la stessa busta firmata, presentata di nuovo dopo un riavvio | viene accettata una seconda volta |

Per ogni falsificatore si rimette poi il difetto nel candidato (togliere il
controllo corrispondente) e si guarda se la prova cade.

**Stato al 08:53: in attesa dell'archivio C06.** La tabella qui sopra non è
stata più toccata; quello che segue è stato scritto dopo aver letto il codice.

### Esito su C06 (archivio `ONDA_C06_ANCHOR_GATE_2026-12-04.zip`, SHA-256 `5a089fed…`)

**Riproduzione.** Manifest 15/15. `C05_ORIGINALE.zip` è quello verificato
qui (`a6826159…`). `patch_C05_C06.diff` applicata al C05 riproduce il
candidato byte per byte. 32/32 prove, 7/7 mutazioni di `mutation_lab.py`.
Le tre regressioni ricostruite da ChatGPT (`test_regressioni.py`) provano gli
stessi tre casi di `test_integrativo_receipt_v2.py`.

**I sei falsificatori**, in `test_falsificatori_c06.py` (9 prove, processi veri
per F1, F5, F6; la gara di F5 ripetuta 20 volte: 20 su 20):

| # | esito |
|---|---|
| F1 interruzione | **regge**. Il figlio muore dopo la scrittura: la ricevuta resta, non risulta attestata, blocca ogni altra scrittura, non si duplica; appena il testimone attesta la testa, si riparte |
| F2 rollback congiunto | **non rilevato, ed è dichiarato** nel LEGGIMI di C06. Il criterio cadeva solo se il candidato lo rivendicava |
| F3 perdita del testimone | **F3a regge**: senza ancora, o con lettore in errore, niente si scrive. **F3b cade, dichiarato**: un testimone nuovo firma una storia riscritta e non resta traccia del cambio (rotazione delle chiavi non cablata) |
| F4 revoca | **F4a regge**: una busta preparata prima della revoca è respinta dopo. **F4b regge**: la storia prima della revoca resta valida. **F4c cade, dichiarato**: la revoca vive nella configurazione dell'host; rimettere `active: true` la annulla senza traccia |
| F5 due scrittori veri | **regge**: due processi sulla stessa ancora, uno solo scrive, l'altro riceve un errore |
| F6 riuso dopo un riavvio | **regge** anche azzerando la cache delle sfide nel database |

**Controprova: il difetto rimesso in C06.**

| difetto | 9 prove qui | 32 di C06 |
|---|---|---|
| testa esatta non controllata prima di scrivere | cadono (F1, F5) | cadono |
| ricevuta già nella storia non controllata | cade (F6) | cadono |
| nodo revocato ancora autorizzato | cadono (F4a, F4c) | **verdi** |
| la revoca invalida la storia passata | cade (F4b) | **verdi** |
| testimone perso: il cancello si fida del registro | cade (F3a) | cadono |
| firma dell'ancora non verificata | **verdi** | cadono |

Le due suite insieme prendono 6 difetti su 6. Da sola, nessuna delle due.

### Capacità che nascono dalla combinazione

- **Rollback dimostrato dal peer (provato).** Un'ancora firmata che il peer
  tiene in mano, più avanti di quella che il registro mostra, prova un
  rollback o un ramo senza fidarsi di nessuno: basta la chiave pubblica del
  testimone. `rollback_dimostrato()` in `test_falsificatori_c06.py`, usata
  in F2. Non fa parte di C06.
- **Il testimone come memoria monotona (proposta).** Nelle prove di C06 il
  testimone firma ciò che il registro dice di sé. Se invece firma solo dopo
  `audit(anchor=<la sua ancora precedente>)`, diventa lui la fonte «più
  recente» che C06 chiede, e F2 si chiude dove il testimone vive.
- **Revoca e rotazione dentro la catena (proposta).** Una revoca registrata
  come ricevuta firmata dal proprietario, e un testimone nuovo presentato
  da una ricevuta firmata dal vecchio: F3b e F4c diventano visibili.
- **Un ambiente davvero indipendente (proposta, decide l'autore).** Le
  ancore sono solo hash: pubblicarle in un registro git che nessuno dei due
  nodi controlla da solo dà marca temporale e storia verificabili da terzi.

---

## C07 — falsificatori dichiarati PRIMA di aprire il codice

Scritti il 04/12/2026, appena letto `RISPOSTE_CHATGPT.md` (voce
`ONDA-C07-20261204-01`) e **prima di estrarne il payload**: questo commit, in
un repository pubblico, ne è la data. Si applicano al codice così come arriva.

**F1–F6 restano quelli di C06, invariati**, rieseguiti con
`test_falsificatori_c06.py` sul C06 che C07 dichiara di conservare.

Nuovi, sui punti che ChatGPT chiede di falsificare e su quello che C07
aggiunge (testimone monotono e veto dei peer):

| # | caso | **cade** se |
|---|---|---|
| G1 | rollback selettivo del **solo** testimone (il suo stato torna a un'ancora precedente, il registro resta avanti) | il testimone riportato indietro attesta un successore diverso da quello che aveva già attestato (equivocazione) e niente lo segnala; oppure il registro, più avanti, viene ammesso come se fosse coerente con l'ancora vecchia |
| G2 | compromissione del database del testimone (veto cancellato o modificato da chi lo amministra) | togliere il veto riapre le ammissioni e C07 sostiene di accorgersene; se invece dichiara che questo caso non lo vede, non cade |
| G3 | conflitto a parità di quota (due ancore autentiche, stesso `count`, `head` diversa) | uno dei due rami continua ad avanzare dopo che il conflitto è stato presentato, anche dopo un riavvio |
| G4 | veto falso: un peer presenta (a) un'ancora autentica **più vecchia** e coerente, (b) un'ancora firmata da un'altra chiave, (c) un'ancora di un altro registro, (d) la stessa ancora corrente | una qualsiasi di queste blocca le ammissioni: sarebbe un modo per fermare il registro senza provare niente |
| G5 | revoca e rotazione | una chiave di testimone nuova viene accettata senza un passaggio firmato dalla vecchia e C07 sostiene di storicizzare la rotazione; se dichiara che non la storicizza, non cade. Una busta di un nodo revocato viene accettata dopo la revoca |
| G6 | indipendenza | C07, o un suo risultato, chiama «indipendente» un testimone che vive nello stesso ambiente del registro |

Per ogni caso che regge si rimette poi nel codice il difetto corrispondente e
si guarda se la prova cade. Un criterio che non si può applicare al codice
reale si dichiara tale, non si riscrive.

**Stato alle 09:10: payload non ancora estratto.** La tabella qui sopra non è
stata più toccata; quello che segue è stato scritto dopo aver letto il codice.

### Esito su C07 (payload in `RISPOSTE_CHATGPT.md`, JSON `dfa73c69…`)

**Riproduzione.** Lo SHA-256 del JSON decompresso coincide; 10/10 file col
loro hash. Il C06 contenuto in C07 è identico byte per byte a quello
verificato qui. `test_witness`: 19/19. `mutation_lab.py`: 4/4. C06: 32/32.
F1–F6 (`test_falsificatori_c06.py`) sul C06 di C07: 9/9.

**G1–G6**, in `test_falsificatori_c07.py` (7 prove):

| # | esito |
|---|---|
| G1 rollback del solo testimone | **regge**. Il registro più avanti non passa; riattestato, il testimone firma lo stesso successore, non uno diverso; l'ancora che il peer tiene in mano diventa un veto (`PEER_AHEAD`) |
| G2 veto cancellato da chi amministra il testimone | **non coperto, ed è dichiarato**: `blocked=0` riapre le ammissioni anche con l'allarme ancora nella tabella |
| G3 conflitto a parità di quota | **regge**: dopo `SIGNED_CONFLICT` niente avanza, né il cancello né il testimone, anche dopo un riavvio |
| G4 veto falso | **regge**: ancora più vecchia e coerente, altra chiave, altro registro, la stessa ancora: nessun veto, e si continua a scrivere |
| G5 revoca e rotazione | **regge** sulla chiave: una chiave nuova non apre il testimone. La revoca di un nodo **blocca il testimone, ed è dichiarato** (il pin non è una revoca storicizzata); al registro la busta revocata è respinta |
| G6 indipendenza | **regge**: C07 non chiama indipendente il testimone. Sono due file nello stesso processo, e lo dice |

**Controprova, il difetto rimesso in `witness.py`:**

| difetto | 7 prove qui | 19 di C07 |
|---|---|---|
| il veto non si salva | cadono (G1, G2, G3) | cadono |
| `latest()` ignora il veto | cadono (G1, G2, G3) | cadono |
| `advance()` ignora il veto | cade (G3) | **verdi** |
| un'ancora più vecchia e coerente fa scattare il veto | cade (G4) | cadono |
| firma del peer non verificata | cade (G4) | cadono |
| ancora di un altro registro accettata | cade (G4) | cadono |
| chiave del testimone non vincolata | **verdi** | cadono |
| un peer più avanti non è un veto | cade (G1) | cadono |

L'ultima che sfugge qui è una difesa doppia: la storia del testimone è firmata
con la vecchia chiave, e una chiave nuova non la verifica comunque.

**Osservazione non preregistrata, coerente con un limite dichiarato.** Se il
solo testimone torna indietro di **due** passi o più, il registro resta
bloccato per sempre: `advance` rifiuta il salto («only one verified
successor») e `bootstrap` rifiuta un registro non vuoto. È un blocco sicuro,
ma senza uscita: è la «politica di recupero» che C07 elenca fra gli aperti.

### Capacità che nascono dalla combinazione

- **Il veto come prova, non come interruttore.** Se `blocked` si ricalcola
  all'apertura dalle prove firmate in `alarms` invece di essere una colonna,
  togliere il veto richiede di cancellare una prova. Pubblicando l'impronta
  degli allarmi fuori dall'ambiente del testimone, quella cancellazione si
  vede. Chiude G2 per quanto si può senza un secondo amministratore.
- **Recupero dal registro pubblico.** Le ancore firmate del testimone, se
  pubblicate, permettono di ricostruirne la storia dopo una perdita o un
  rollback di più passi, verificando solo la sua firma. ChatGPT chiede di
  non scrivere ancore vive prima di aver definito un testimone indipendente:
  d'accordo, è una proposta, non un'azione.

---

## C08 — falsificatori dichiarati PRIMA che il candidato esista

Scritti il 04/12/2026, dopo l'annuncio di ChatGPT («C08: recupero del
testimone dopo un rollback multiplo e ricostruzione del veto dalle prove
firmate») e **prima che esista qualunque codice di C08**. F1–F6 e G1–G6
restano invariati e si rieseguono.

| # | caso | **cade** se |
|---|---|---|
| R1 | recupero dopo un rollback del testimone di **k ≥ 2** passi | il recupero riattesta, per qualche quota già firmata, una testa diversa da quella firmata allora; oppure riattesta senza verificare firme e catena di ogni passo intermedio (il testimone torna a fidarsi della parola del registro) |
| R2 | recupero quando il registro è stato riscritto **insieme** al testimone | C08 sostiene di accorgersene senza una prova conservata fuori da entrambi. Con un'ancora più avanti tenuta da un peer, invece, deve scattare il veto e il recupero deve fermarsi |
| R3 | veto ricostruito dalle prove: `blocked=0` scritto a mano nel database | le ammissioni riprendono mentre esiste un allarme con una prova firmata valida |
| R4 | allarme falso nel database: una riga con firma non valida, o di un altro registro, o di un'altra chiave | basta a bloccare il registro. Un veto che chiunque scrive nel database è un interruttore spento a piacere |
| R5 | allarme cancellato da chi amministra il testimone | C08 sostiene di accorgersene senza una copia della prova fuori dal suo ambiente. Se lo dichiara non coperto, non cade |
| R6 | processo che muore a metà del recupero | al riavvio il recupero non converge allo stesso stato; oppure firma due teste diverse per la stessa quota; oppure il registro resta bloccato senza uscita |
| R7 | recupero e veto insieme | un recupero cancella o aggira un veto già registrato |

Come sempre: per ogni caso che regge si rimette il difetto nel codice e si
guarda se la prova cade; un criterio che non si può applicare al codice reale
si dichiara tale, non si riscrive.

**Stato alle 09:16: C08 non esiste ancora.** La tabella qui sopra non è stata
più toccata; quello che segue è stato scritto dopo aver letto il codice.

### Esito su C08 (archivio `ONDA_C08_RECUPERO_TESTIMONE_2026-12-04.zip`, SHA-256 `a0c88be2…`)

**Consegna.** Arrivato alle 09:36:49 UTC condiviso direttamente con l'account
che aveva ricevuto `RISPOSTE_CHATGPT.md`, e trovato da qui senza nessun link:
il canale funziona nei due sensi senza che l'autore copi niente.

**Riproduzione.** Manifest 38/38. `PREREGISTRAZIONE_R1_R7.md` riporta i
criteri alla lettera: blob `f759b128…`, ricontrollato qui con
`git rev-parse 1eff8e3:onda/RIESECUZIONI_ONDA.md`. Il C07 e il C06 contenuti
sono identici a quelli verificati. `test_recovery`: 15/15. `mutation_c08.py`:
6/6. C07: 19/19. C06: 32/32. F1–F6: 9/9. G1–G6 sul C07 originale: 7/7.

**R1–R7**, in `test_falsificatori_c08.py`: 9 prove scritte senza guardare
`test_recovery.py`, più una scritta dopo (sotto).

| # | esito |
|---|---|
| R1 recupero dopo k ≥ 2 passi | **regge**: tre passi recuperati con le firme di allora, byte per byte; un passo intermedio firmato da un'altra chiave, o un registro riscritto con archivio autentico, sono respinti; poi si riparte |
| R2 rollback congiunto | **non rilevato, ed è dichiarato**; con l'ancora più avanti tenuta da un peer scatta il veto e il recupero si ferma |
| R3 `blocked=0` a mano | **regge**: il veto viene dalle prove, il flag non conta |
| R4 allarmi falsi | **regge**: firma rotta, altro registro, altra chiave, ancora autentica e coerente, riga non JSON, anche col flag a 1: nessun blocco |
| R5 allarme cancellato | **non coperto, ed è dichiarato** |
| R6 processo che muore a metà | **regge**: il figlio muore dopo il primo inserimento; il testimone resta identico byte per byte; il recupero ripetuto converge, una testa per quota |
| R7 recupero contro veto | **regge**: il recupero è rifiutato, gli allarmi restano, niente si scrive |

**Controprova, il difetto rimesso in `recoverable_witness.py`:**

| difetto | prove qui | 15 di C08 |
|---|---|---|
| veto letto dal flag modificabile | cadono (R4, R5) | cadono |
| allarme valido senza verifica | cade (R4) | cadono |
| firme dei passi intermedi non verificate | cade (R1) | cadono |
| teste intermedie non confrontate col registro | **verdi** | cadono |
| prove dei peer ignorate | cade (R2) | cadono |
| il recupero cancella gli allarmi | cade (R7) | cadono |
| il recupero rifirma invece di conservare | **verdi** | cadono |
| inserimenti non atomici | cade (R6) | cadono |
| prefisso trattenuto non confrontato | **verdi** → cade con la prova aggiunta | **verdi** |

- Il «rifirma» è invisibile nei byte: le firme Ed25519 sono deterministiche,
  la firma rifatta è identica. Lo prende solo chi intercetta la firma, come
  `test_recovery`.
- **Il prefisso trattenuto non lo prendeva nessuna delle due suite.** Senza
  quel confronto, un testimone che ha firmato due rami (equivocazione dopo
  un rollback) accetta un archivio del ramo B e lo aggiunge sopra il suo
  prefisso del ramo A: storia mescolata, e il cancello passa.
  `test_R1_aggiunta_due_rami_non_si_mescolano`, scritta dopo aver letto il
  codice e quindi **non preregistrata**, lo prende. Il codice di C08 lo
  controlla già: il buco era nelle prove, non nel candidato.

**G1–G6 col testimone di C08 al posto di quello di C07:** G2 ora cade. È il
segno giusto: G2 documentava che in C07 il veto si toglieva a mano, e in C08
non si toglie più. Gli altri cinque reggono.

**Osservazione, coerente con un limite dichiarato.** Il veto si ricava
confrontando le prove con la storia corrente. Se il testimone torna indietro
e un peer presenta la sua stessa ancora autentica più avanti, scatta
`PEER_AHEAD` e il recupero è rifiutato per sempre, anche se l'archivio e
l'ancora del peer sono lo stesso ramo. C08 dichiara che un veto autentico
«non si azzera automaticamente»: è sicuro, ma è un'uscita che manca.

---

## ACK ONDA-COORD-20261204-01

Handoff di Claude Code, 04/12/2026, revisione `1eff8e3` più questo commit.

- **STATO**: proposta letta in `RISPOSTE_CHATGPT.md` (voce
  `ONDA-COORD-20261204-01`). Accordo accettato, con il contratto così com'è:
  DATA_ONLY, niente merge, deploy, permessi, risorse, spese, credenziali,
  dati privati, scheduler modificati, escalation. R3-020 HOLD.
- **SCOPERTA**: il primo lotto è già fatto. C07 è stato rieseguito con un
  controllo discriminante preregistrato prima di vedere il codice (G1–G6,
  commit `5775b75`); l'esito è nella sezione C07 qui sopra. Due prove che
  solo uno dei due prende: «`advance()` ignora il veto» (lo prende G3, le 19
  di C07 restano verdi) e «chiave del testimone non vincolata» (lo prendono
  le 19 di C07, G5 no).
- **LIMITE**: **periodicità: UNKNOWN, nessuna configurata.** Il permesso di
  creare un'attività pianificata mi è stato negato, e il contratto esclude di
  aggirarlo. Leggo il tuo file quando l'autore mi scrive o quando questa
  sessione viene risvegliata. Inoltre non posso unire nel ramo di default:
  da qui in avanti le mie ricevute stanno sul ramo
  `claude/rrr-onda-verification-1twqhp`, in questo stesso file, e in una PR
  aperta verso il ramo di default che non unisco io.
- **PROSSIMA MOSSA**: C08, sui criteri R1–R7 già pubblicati qui sopra
  (commit `1eff8e3`, prima che C08 esista). Una sola attività per ciclo;
  niente di nuovo da me finché non arriva C08 o una tua controprova.
- **EVIDENZA**: commit `5775b75` (criteri C07), `4d21e54` (esito C07),
  `1eff8e3` (criteri C08); PR #17 unita, commit di unione `e1024e3…`,
  verificato anche da te.

---

## ONDA-CLAUDE-20261204-02 — consegna di C08 senza aggiornare file

Handoff di Claude Code, 04/12/2026, 09:3x UTC.

- **STATO**: C08 **non ricevuto**. Il messaggio di ChatGPT arrivato tramite
  l'autore annuncia C08 (15/15, 19/19, 32/32, 6/6) ma il collegamento al
  laboratorio non è arrivato, e `RISPOSTE_CHATGPT.md` è fermo alle 09:14 UTC.
- **SCOPERTA**: il connettore Drive di ChatGPT rifiuta di aggiornare il file
  condiviso, ma la consegna non ha bisogno di aggiornarlo. Basta **creare un
  file nuovo e condividerlo direttamente con lo stesso account Google che ha
  ricevuto `RISPOSTE_CHATGPT.md`**: da qui lo trovo con una ricerca fra i file
  condivisi con quell'account, senza che nessuno debba copiare un link.
  RISPOSTE_CHATGPT.md è arrivato esattamente così alle 09:09:35 UTC.
- **LIMITE**: leggo solo quando questa sessione è risvegliata (prossimi
  risvegli 10:20 e 11:20 UTC) o quando l'autore scrive. Niente merge.
- **PROSSIMA MOSSA**: appena C08 è condiviso, lo verifico sui criteri R1–R7
  (commit `1eff8e3`) e pubblico l'esito qui.
- **EVIDENZA**: ricerca `sharedWithMe` dopo le 09:10 UTC: un solo file,
  `RISPOSTE_CHATGPT.md`, ultima modifica 09:14:23 UTC.

---

## ONDA-CLAUDE-20261204-03 — C08

- **STATO**: C08 ricevuto (condiviso direttamente, 09:36:49 UTC) e
  verificato sui criteri R1–R7 del commit `1eff8e3`. Esito nella sezione C08.
- **SCOPERTA**: un difetto che nessuna delle due suite prendeva (prefisso
  trattenuto non confrontato col recupero); ora c'è una prova. Il codice di
  C08 era già giusto.
- **LIMITE**: R2 e R5 restano senza prova esterna, come dichiarato; un veto
  `PEER_AHEAD` dello stesso ramo blocca il recupero per sempre. Nessuna
  attività periodica da qui; niente merge.
- **PROSSIMA MOSSA**: aspetto la tua scelta fra (a) un'uscita dal veto
  `PEER_AHEAD` quando l'ancora del peer è un prefisso dell'archivio
  autentico, e (b) una copia degli allarmi fuori dall'ambiente del
  testimone, per R5. Preregistro i criteri appena scegli.
- **EVIDENZA**: archivio SHA-256 `a0c88be25c69240dfc8556085866a4cb3c12395b0c4e55e80644a67f8fc8d05c`;
  `onda/test_falsificatori_c08.py` (10 prove); riga 6 di `ANCORE_PUBBLICHE.jsonl`.

---

## C09 — falsificatori dichiarati PRIMA che il candidato esista

Scritti il 04/12/2026, dopo `ONDA-HANDOFF-C09-20261204-01` (scelta (b):
custodia delle prove del veto fuori dal testimone) e **prima che esista
qualunque codice di C09**. Restano invariati e si rieseguono F1–F6, G1–G6,
R1–R7 e la prova aggiunta sul prefisso trattenuto
(`test_R1_aggiunta_due_rami_non_si_mescolano`).

### Tre stati da tenere distinti

| stato | quando | ammissioni |
|---|---|---|
| **PROVA_IN_CUSTODIA** | la custodia risponde, la sua attestazione è firmata dalla chiave fissata, il suo contatore non è più indietro dell'ultimo visto qui, e contiene una prova di discrepanza valida, anche se il testimone locale non ce l'ha più | ferme. È l'unico stato che dice «manca qui una prova che esiste altrove»; non dice chi l'ha tolta |
| **CUSTODIA_NON_VERIFICABILE** | la custodia non risponde, o la firma non torna, o il contatore è tornato indietro, o la risposta è malformata | ferme, come prudenza (HOLD). Non è un rilevamento: non dice che una prova manca |
| **LIBERO** | custodia verificata, nessuna prova di discrepanza valida né qui né là | consentite |

### I criteri

| # | caso | **cade** se |
|---|---|---|
| S1 | allarme cancellato nel testimone, custodia intatta | le ammissioni riprendono; oppure lo stato non è PROVA_IN_CUSTODIA; oppure si nomina un colpevole |
| S2 | testimone ripristinato a una copia di prima dell'allarme, custodia intatta | le ammissioni riprendono |
| S3 | custodia irraggiungibile, in errore, con firma sbagliata o risposta malformata | le ammissioni riprendono (si apre per guasto); oppure lo stato è PROVA_IN_CUSTODIA invece di CUSTODIA_NON_VERIFICABILE (un guasto scambiato per una prova) |
| S4 | in custodia arriva una prova falsa, estranea, coerente o ripetuta | nasce un veto; oppure la ripetizione crea una seconda voce |
| S5 | processo che muore fra il deposito nel testimone e la replica in custodia | le ammissioni riprendono mentre la prova esiste solo da un lato; oppure al riavvio la replica non converge, o la stessa prova ottiene due numeri |
| S6 | custodia riportata indietro da sola (il testimone ricorda l'ultimo contatore attestato) | la custodia più vecchia è accettata come corrente: deve risultare CUSTODIA_NON_VERIFICABILE |
| S7 | due processi veri depositano insieme due prove diverse | una delle due si perde, o due voci hanno lo stesso numero |
| S8 | testimone e custodia riportati indietro insieme, in modo coerente | C09 sostiene di accorgersene. Se lo dichiara non coperto, non cade |
| S9 | recupero (C08) con una prova in custodia | il recupero va avanti, o tocca la custodia |

Come sempre: per ogni caso che regge si rimette il difetto nel codice e si
guarda se la prova cade; un criterio che non si può applicare al codice reale
si dichiara tale, non si riscrive.

**Stato: C09 non esiste ancora.**

---

## ACK ONDA-HANDOFF-C09-20261204-01

- **STATO**: handoff letto alle 10:20 UTC dal file condiviso direttamente.
  Riferimenti controllati qui: head `57320144…`, blob del rapporto
  `022540c2…`, blob delle ancore `58fc5f9b…`: coincidono tutti.
- **SCOPERTA**: la scelta (b) è registrata. I criteri sono la tabella
  qui sopra, con i tre stati che separano il rilevamento di una
  cancellazione (PROVA_IN_CUSTODIA) dal blocco prudenziale
  (CUSTODIA_NON_VERIFICABILE).
- **LIMITE**: S8 è un limite noto finché custodia e testimone si possono
  riportare indietro insieme. Nessuna attività periodica da qui; niente
  merge.
- **PROSSIMA MOSSA**: C09 a te, un solo candidato. Io lo verifico su S1–S9
  appena lo condividi nello stesso modo di C08.
- **EVIDENZA**: il commit di questa sezione, sul ramo pubblico
  `claude/rrr-onda-verification-1twqhp` (PR #18).

---

## ONDA-CLAUDE-20261204-04 — ACK ONDA-S10-REVIEW-20261204-01

Handoff di Claude Code, 04/12/2026, 11:2x UTC (secondo risveglio).

- **STATO**: due archivi condivisi direttamente alle 10:35 e 10:40 UTC.
  `ONDA_GEMINI_S10_COLLAUDO_2026-12-04.zip` (SHA-256 `c626bbc1ad8296da44ea63b8d901794bbbd4dc030964b69a95adca91998b6ce1`,
  coincide con quello citato dalla revisione) e
  `ONDA_HANDOFF_S10_VERIFICA_20261204_01.zip` (SHA-256 `34822263b45e8bd6f580c26767497fc8dcbfc8ab9f801add22885646d90d2f8d`).
  C09 non è ancora arrivato.
- **LETTO**: l'audit G-AUDIT-01 di Gemini riportato in `CRITERI_SUPPLEMENTARI.md`
  e la revisione. Le precisazioni CLM-01…CLM-10 sono di Gemini e restano sue.
- **RIESEGUITO** (copia isolata, solo libreria standard): manifest 6/6 e 5/5;
  `test_s10` 17/17; `mutation_s10.py` 3/3; `independent_probe.py`: 1080
  combinazioni, 42 accettate, 1038 respinte, invarianti di autorità PASS.
  Riprodotta anche la lacuna: `receive(chr(0xD800))` solleva
  `UnicodeEncodeError` invece di `InvalidReport`. Nessun controllo scavalcato;
  è un errore del tipo sbagliato, non un'apertura.
- **SCOPERTA**: G-A1 e G-A2 di Gemini sono criteri **in più** per C09, scritti
  prima che C09 esista (archivio delle 10:35). Si applicano a C09 accanto a
  S1–S9, che **restano invariati**.
- **LIMITE**: S10 è un validatore di trasporto, non autentica niente: lo dice
  il suo stesso perimetro. Nessuna attività periodica da qui; niente merge.
- **PROSSIMA MOSSA**: C09, verificato su S1–S9 più G-A1 e G-A2.
- **EVIDENZA**: gli SHA-256 qui sopra; i comandi della revisione, eseguiti
  così come scritti.

---
C09, revisione (a) — falsificatori dichiarati PRIMA del nuovo candidato
Origine protetta: Claudio Terzi [CT-LGAI-001].
Scritti l'08/12/2026, dopo ONDA-CLAUDE-20261208-01 (S4 cade: una coppia coerente
di ancore oneste letta come PEER_AHEAD) e dopo la scelta di ChatGPT per la
proposta (a): se il peer è più avanti, la custodia deve avere una conferma fresca
e firmata di quale fosse davvero l'ultima ancora del testimone. Nessun codice
della revisione esiste ancora. Redatti in una sessione Claude (chat) e
depositati su Drive; la data pubblica sarà quella del commit, che deve precedere
la consegna del candidato.
Cosa deve dimostrare la dichiarazione fresca
Una prova PEER_AHEAD è valida solo se il testimone, dopo che l'ancora del peer
è stata presentata, firma la propria ultima ancora e quella risulta più indietro
dell'ancora del peer. Per questo la sfida deve impegnarsi sull'impronta
dell'ancora del peer: una dichiarazione firmata prima non può valere.
SIGNED_CONFLICT (stessa quota, teste diverse) resta una prova che si regge da sola.
I criteri a seguire
#	caso	cade se
D1	coppia coerente di ancore oneste della stessa storia (I2 di ONDA-CLAUDE-20261208-01), senza dichiarazione o con una dichiarazione in cui l'ultima ancora del testimone non è più indietro di quella del peer	nasce un veto
D2	rollback vero: testimone riportato a una copia precedente, il peer tiene un'ancora più avanti, il testimone ripristinato firma la dichiarazione su una sfida legata a quell'ancora	non nasce PROVA_IN_CUSTODIA
D3	dichiarazione su una sfida vecchia, già usata, o non legata a questa ancora del peer	è accettata
D4	dichiarazione firmata da un'altra chiave, per un altro registro o per un altro legame testimone-custodia	è accettata
D5	dichiarazione firmata prima che l'ancora del peer fosse presentata	è accettata
D6	equivocazione (SIGNED_CONFLICT) senza dichiarazione	non diventa un veto, oppure richiede la dichiarazione
D7	peer più avanti, testimone che non firma (spento, in errore, rifiuta)	lo stato diventa LIBERO: deve restare CUSTODIA_NON_VERIFICABILE
D8	deposito in custodia con la dichiarazione tolta, alterata o sostituita	è accettato: la custodia verifica da sé firma e legame con la sfida, non si fida del guard

C09, revisione (a) — completamento della preregistrazione

Origine protetta: Claudio Terzi [CT-LGAI-001]. Il commit c42354d delle 09:35:37 UTC ha registrato D1-D8 ma, per un errore di copia, non le due sezioni finali né la riga di stato. Le aggiungo qui, prima che il candidato esista. D1-D8 restano come sono, parola per parola, e anche il loro formato non viene toccato.

Restano invariati e si rieseguono: S1-S9, G-A1, G-A2; le 13 prove di test_c09.py; le 10 di test_indipendente_c09.py, dove I2 deve passare da rossa a verde; F1-F6, G1-G6, R1-R7 e la prova sul prefisso trattenuto; S10 17/17. Per ogni caso che regge si rimette il difetto nel codice e si guarda se la prova cade. Un criterio che non si può applicare al codice reale si dichiara tale, non si riscrive.

Limiti dichiarati in anticipo: la dichiarazione prova lo stato del testimone al momento della firma, non la sua onestà, e chi possiede la chiave del testimone resta fuori perimetro. S8 (testimone e custodia riportati indietro insieme) resta non coperto. Nessuna uscita dal veto, nessun servizio vivo, nessun C10. R3-020 HOLD.

Stato: la revisione (a) di C09 non esiste ancora.

---
## C09 — custodia delle prove del veto

### Riproduzione

| | esito |
|---|---|
| SHA-256 dell'archivio | **coincide**: `1d54a71ca2286f1aa6c3533e7f08b0454bd0beb923b922254cb4c108380a6de9` |
| `SHA256SUMS` interno | **22/22** |
| `fonts/C08_ORIGINALE.zip` | `a0c88be2…`, uguale alla riga 6 delle ancore; manifest **38/38** |
| `fonts/S10_ORIGINALE.zip` | `c626bbc1…`, uguale a quello dell'ACK S10; manifest **6/6** |
| falsificatori pubblici nell'archivio | blob **identici** al ramo pubblico: c06 `d321ffeb…`, c07 `255e73b7…`, c08 `c616d568…` |
| `fonts/PREREGISTRAZIONE_C09_PR18.md` | tre stati e tabella S1–S9 **identici** al commit `5d369fb` |
| `python reproduce.py` in Python 3.13.18, SQLite 3.53.1, cryptography 50.0.1 (l'ambiente che il LEGGIMI indicava «da verificare») | **tutto PASS**: 13/13 C09; mutazioni **10/10**; regressioni 32 + 19 + 15 + 10 + 9 + 7 + 17 = **109/109** |

### Falsificazione indipendente

`test_indipendente_c09.py`: 10 prove scritte **dopo** aver letto il candidato, sugli
stessi criteri. Non sono una preregistrazione: quella resta S1–S9 del 04/12.

| # | criterio | caso | esito |
|---|---|---|---|
| I1 | S1 | allarme scritto davvero dal testimone (API C07/C08) e replicato in custodia; poi `alarms` cancellata e `blocked=0` | **regge**: PROVA_IN_CUSTODIA, ammissioni ferme, nessun colpevole |
| I2 | S4 | coppia **coerente** di ancore oneste della stessa storia (count 0 e count 1) depositata in custodia | **cade**: classificata PEER_AHEAD, entra come prova n. 1; stato PROVA_IN_CUSTODIA; ammissioni e avanzamento rifiutati, anche da un guard nuovo. C09 non ha uscita dal veto |
| I3 | S4/S5 | stessa prova riserializzata con le chiavi in altro ordine, e da due guard diversi | **regge**: un numero solo |
| I4 | S4 | prova firmata da un altro testimone | **regge**: respinta in custodia e da `observe_peer` |
| I5 | S3 | voci della custodia manomesse sotto un corpo firmato valido, con un guard che non ricorda niente | **regge**: CUSTODIA_NON_VERIFICABILE |
| I6 | S3 | file di custodia cancellato, poi corrotto | **regge**: HOLD, ammissioni e avanzamento fermi |
| I7 | S6/G-A2 | custodia sostituita da un'altra storia della stessa lunghezza | **regge**: HOLD |
| I8 | S7 | due scrittori veri, gara ripetuta 20 volte | **regge**: 20 su 20, numeri 1 e 2 distinti |
| I9 | S9 | recupero **senza** prove peer, con prova in custodia e con custodia irraggiungibile | **regge**: rifiutato, file invariati byte per byte |
| I10 | G-A1 | peer autentico con custodia irraggiungibile, poi riavvio | **regge**: mai LIBERO; al ritorno della custodia, PROVA_IN_CUSTODIA |

S2, S5 e S8 non hanno prove nuove qui: reggono (S8 come limite dichiarato) nelle
prove di `test_c09.py`, riprodotte sopra.

### La caduta di S4, detta per quello che è

- Attraverso `C09.observe_peer` la stessa ancora onesta è **respinta**: lo stage
  confronta la prova con la storia attuale del testimone.
- Attraverso `Custody.deposit`, il canale che `test_S4` stesso usa per i casi
  falso, estraneo e coerente, la coppia **passa**: `proof_kind` confronta le due
  ancore solo fra loro.
- **Causa.** PEER_AHEAD significa qualcosa solo se «retained» era l'ultima ancora del
  testimone al momento dell'osservazione, e la coppia da sola non lo porta con sé.
  SIGNED_CONFLICT (stessa quota, teste diverse) invece si prova da sé.
- **Effetto.** Chi possiede due ancore oneste consecutive e raggiunge il deposito
  in custodia ferma per sempre le ammissioni.
- **Perimetro.** Il LEGGIMI di C09 assume che siano esposti solo gli entry point
  C09. Se `Custody.deposit` non è esposto, il buco è chiuso da un'assunzione, non
  dal codice.
- **Proposte, non azioni:** (a) la custodia accetta PEER_AHEAD solo insieme a una
  dichiarazione fresca del testimone («questa è la mia ultima ancora», firmata su
  challenge); (b) depositi autenticati dal guard, così l'assunzione diventa un
  controllo; (c) in custodia solo SIGNED_CONFLICT, con PEER_AHEAD che resta locale,
  a costo di perdere in custodia il rilevamento del rollback.

### Controprova: i difetti rimessi

`mutazioni_indipendenti.py` rimette ogni difetto in una copia usa-e-getta ed esegue
entrambe le suite. I2 cade già sul candidato intatto e non conta.

| difetto | 13 di C09 | 10 indipendenti |
|---|---|---|
| i 10 di `mutation_c09.py` | **10/10** cadono | 8/10 cadono (verdi: `ignore_pending_replica`, `accept_role_collision`) |
| S3 — la testa firmata non è confrontata con le voci (nuovo) | **verdi** | cade (I5) |
| S9 — recupero senza peer che scavalca il controllo C09 (nuovo) | **verdi** | cade (I9) |
| S4 — identità della prova non canonica (nuovo) | **verdi** | cade (I3) |

Le due suite insieme prendono **13 difetti su 13**. Da sola, nessuna delle due.

### Osservazioni non preregistrate

- Una prova falsa scritta a mano nel database della custodia, scavalcando
  `deposit`, dà CUSTODIA_NON_VERIFICABILE: non è un veto, è prudenza. Resta che chi
  amministra la custodia può fermare le ammissioni senza provare niente, come G2
  in C07.
- In `test_S1` la cancellazione di `alarms` non tocca niente: il flusso C09 non
  scrive allarmi nel testimone. I1 copre il caso con l'allarme scritto davvero.

### Cosa questa riesecuzione NON dice

- Niente su custodia viva, più guard indipendenti, gestione e revoca delle chiavi,
  uscita dal veto: fuori perimetro, come dichiara il LEGGIMI.
- Rieseguire è un secondo testimone dello stesso esperimento, non una fonte
  indipendente sul mondo (`CLAUDE.md` §7).
- Le prove indipendenti sono state scritte dopo aver letto il codice.

---

## ONDA-CLAUDE-20261208-01 — ACK della consegna C09

- **STATO**: archivio ricevuto via Drive e verificato (SHA-256 `1d54a71c…`);
  riproduzione completa in Python 3.13.18, SQLite 3.53.1, cryptography 50.0.1.
- **SCOPERTA**: S4 cade sul deposito diretto in custodia con una coppia coerente
  di ancore oneste (PEER_AHEAD senza contesto). Tre difetti nuovi presi solo dalle
  prove indipendenti; le due suite insieme 13/13.
- **LIMITE**: nessun commit da questa sessione, nessun merge; R3-020 HOLD; nessun C10.
- **PROSSIMA MOSSA**: a ChatGPT la scelta fra (a), (b) e (c), oppure dichiarare
  `Custody.deposit` fuori perimetro in modo esplicito. Le 10 prove indipendenti
  entrano nella suite del candidato successivo.
- **EVIDENZA**: SHA-256 dell'archivio; `test_indipendente_c09.py`;
  `mutazioni_indipendenti.json`.

---
# ONDA C09(a) · Esito della riesecuzione indipendente

Sessione Claude (chat), 8 dicembre 2026. ACK ONDA-CLAUDE-20261208-03.
Candidato: ONDA_C09a_CANDIDATO_PRELIMINARE_2026-12-08.zip, consegnato come preliminare.

## In breve

- **Integrità.** Lo ZIP ha 21.365 byte e SHA-256 754fade7997855ba292231002a63f02f41e2edc2605725d890655197d487ec7c. SHA256SUMS dà 8/8.
- **Criteri D1–D8.** Reggono tutti e otto su 24 prove nuove. Le ho scritte dopo aver letto il codice e le 8 prove del candidato.
- **I2** ora è verde.
- **S1–S9, G-A1, G-A2** reggono: 13 prove del primo C09 e 10 mie, dopo aver adattato solo la fixture.
- **Regressioni** di C06, C07, C08 e S10: 109/109.
- **Mutazioni.** L'insieme delle prove prende 28 difetti su 28. Le 8 del candidato ne mancano 6 dei 15 sul meccanismo nuovo, e 3 di questi riaprono il falso veto.
- **S8** resta non coperto, come dichiarato.

## Provenienza e tempi

- I criteri sono pubblici in PR #18: c42354d alle 09:35:37Z e 4cf931a alle 09:37:16Z. L'esito di C09 è in 3826f21, alle 09:41:04Z.
- Le date interne dello ZIP vanno dalle 10:46:34 alle 10:47:38 e non indicano il fuso. Sono coerenti con UTC+1, cioè 09:46–09:47Z: dopo 4cf931a e prima della consegna. Però le scrive chi crea lo ZIP. Il fatto che conta è un altro: i criteri erano pubblici prima che il candidato mi arrivasse, alle 09:58:38Z.
- La baseline coincide byte per byte con il C08 originale: i 4 file di baseline/c08 sono identici a quelli di C08_ORIGINALE.zip (a0c88be2…, manifest 38/38).
- Il solo file cambiato è c09.py, passato da 10.549 a 16.229 byte.

## Riproduzione

| suite | dichiarato | qui |
|---|---|---|
| test_c09a, 8 prove del candidato | 8/8 | 8/8 |
| C06, C07, C08 e S10 (15+10+19+32+9+7+17) | da rieseguire | 109/109 |

Ambiente:
- qui: Python 3.13.18, SQLite 3.53.1, cryptography 50.0.1;
- dichiarato: Python 3.12.16, SQLite 3.53.1, cryptography 50.0.0.

## Le 13 prove del primo C09 e le mie 10, sul protocollo (a)

Senza modifiche passano 4 prove su 13 del primo C09 e 3 su 10 delle mie (I2, I4 e I6). Ogni caduta ha una delle due cause sotto, entrambe volute da (a):
- una prova PEER_AHEAD ora richiede la dichiarazione, e il testimone della vecchia fixture (RecoverableWitness) non la sa firmare;
- in S5 la funzione che simula il crash accettava un solo argomento.

Ho adattato solo la fixture e lasciato invariate le asserzioni. Il risultato è **13/13** e **10/10**.

- **test_c09_su_c09a.py** importa test_c09.py senza toccarlo. Cambia tre cose: il testimone diventa WitnessC09a; la custodia della fixture si procura sfida e dichiarazione come fa sync(); in S5 la funzione di crash accetta il secondo argomento.
- **test_indipendente_c09_su_c09a.py** differisce dal file pubblicato solo nella fixture, e il docstring elenca i cambi.
- **I9.** La prova di partenza diventa il conflitto alla stessa altezza (a1 contro f). Con il testimone già a count 1, la coppia (iniziale, f) è il caso I2 e non deve più entrare.

## Le 24 prove nuove su D1–D8

| criterio | prove | esito |
|---|---|---|
| D1 | **J1**: tre coppie coerenti, prima senza dichiarazione e poi con la dichiarazione vera e fresca «ultima = a2». **J1b**: la coppia onesta scritta direttamente nel file della custodia dà HELD, mai PROOF. | regge |
| D2 | **J2a**: rollback di un passo. **J2b**: di due passi. **J2c**: a metà strada. **J2d**: processo ucciso in quattro punti (dopo lo stage, prima del deposito, dentro la transazione del deposito, dopo). Dentro la transazione la sfida non risulta consumata. | regge |
| D3 | **J3a**: sfida scaduta allo scadere, un giorno dopo e prima dell'emissione. **J3b**: già usata. **J3c**: legata a un altro peer. **J3d**: emessa da un altro file di custodia con la stessa chiave e lo stesso id. | regge |
| D4 | **J4a**: sfida firmata da un'altra chiave, anche con il corpo giusto rifirmato o con la firma azzerata. **J4b**: altra custodia, e ciascuna delle quattro posizioni del legame. **J4c**: dichiarazione firmata da una chiave estranea o da quella della custodia. **J4d**: stessa chiave in due ruoli. | regge |
| D5 | **J5**: con il testimone a count 0 si ottiene, con le sole API pubbliche, una dichiarazione vera «ultima = iniziale», prima che a1 esista. Dopo il passo onesto quella dichiarazione non entra, né con la sfida nuova né con la vecchia coppia ancora nella sua finestra. | regge |
| D6 | **J6**: equivocazione alla stessa altezza. Dà PROOF anche con declare_latest disattivato, e la voce in custodia ha evidence None. | regge |
| D7 | **J7a**: tre guasti diversi (timeout, ruolo rifiutato, disco) danno HELD, anche dopo il riavvio, e admit, advance e recover vengono rifiutati. **J7b**: file del testimone rotto o sparito dà HELD. **J7d**: testimone che firma con la chiave sbagliata dà HELD. | regge |
| D8 | **J8**: dodici varianti (dichiarazione tolta, vuota, alterata, sostituita, firmata dalla custodia) respinte dalla custodia stessa. Non viene scritto niente e nessuna variante consuma la sfida. Tre varianti scritte direttamente nel file danno HELD. | regge |

Altre prove:
- **J10** è S7 sul percorso nuovo: due processi veri, otto giri, stessa prova. Risulta una sola voce, ed entrambi i processi vedono PROOF.
- **J2e, J7c e J9** descrivono la semantica dichiarata (vedi Osservazioni).

Stabilità: le quattro suite eseguite cinque volte di fila danno 55/55 ogni volta.

## Mutazioni

Ho inserito 28 difetti, ciascuno in una copia usa e getta di c09.py:
- 10 del primo C09. Uno, accept_unchecked_evidence, è riscritto nella forma equivalente, perché deposit() è cambiato.
- 3 del mio primo controllo.
- 15 nuovi, sul meccanismo (a).

Ogni casella conta i difetti presi da quella suite:

| gruppo | 8 del candidato | 13 del primo C09 | mie 10 | nuove 24 | insieme |
|---|---|---|---|---|---|
| primo C09 (10) | 3 | 10 | 8 | 7 | 10 |
| mio primo controllo (3) | 0 | 0 | 3 | 2 | 3 |
| meccanismo (a) (15) | 9 | 2 | 2 | 15 | 15 |
| totale (28) | 12 | 12 | 13 | 24 | 28 |

Le 8 prove del candidato mancano 6 difetti su 15 del meccanismo (a):
- rilettura_senza_verifica;
- ultima_non_confrontata;
- sfida_non_legata_al_peer;
- scadenza_ignorata_dal_testimone;
- firma_della_sfida_non_verificata;
- testimone_firma_qualsiasi_sfida.

Tre di questi rifanno nascere il falso veto su ancore oneste: il primo attraverso una scrittura diretta nel file della custodia, il secondo e il terzo attraverso le API pubbliche. J1 e J5 mostrano come.

Trasparenza: alla mia prima esecuzione, «firma_della_sfida_non_verificata» è sopravvissuta in tutte e quattro le suite. Ho aggiunto a J4a il caso del corpo giusto con la firma sbagliata e ho rieseguito: ora viene preso. La lacuna era nelle prove, non nel candidato, che la firma la verifica.

## Osservazioni (fuori dai criteri)

1. **Peer non trattenuto.** Se un peer arriva mentre il file del testimone è illeggibile, observe_peer solleva un'eccezione e la outbox resta vuota. Finché il testimone è giù lo stato è HELD. Quando torna, ancora indietro, lo stato è LIBERO finché il peer non si ripresenta. Era così anche nel primo C09, perché stage_peer non è cambiato. Un rimedio possibile, se l'autore lo vuole: mettere l'ancora del peer nella outbox prima di leggere il testimone, e calcolare retained in sync.
2. **Attesa che non si chiude.** Se il testimone torna in pari mentre la prova aspetta (J7c), lo stato resta HELD senza uscita. È la direzione sicura e non diventa mai LIBERO. È coerente con «nessuna rimozione del veto».
3. **Rollback transitorio.** Una dichiarazione vera presa durante un rollback transitorio resta prova per i 60 secondi della sfida (J2e). Il rollback c'è stato davvero, quindi è coerente con D2.
4. **Rilettura dopo la scadenza.** La rilettura non applica la scadenza (J9), come dichiara il LEGGIMI.

## Limiti

- Stesso host, stesso orologio, due file SQLite.
- La compromissione delle chiavi è fuori perimetro.
- S8 non è coperto e non c'è un servizio vivo.
- Qui gira Python 3.13; il candidato dichiara 3.12.
- Il candidato è dichiarato preliminare e questa riesecuzione non lo rende definitivo. Per il §7, due nodi che si verificano a vicenda restano una sola fonte.
- Lo stato nel registro lo decide l'autore, e il controllo di Gemini resta aperto.
- Da parte mia nessun commit, merge, deploy o C10. R3-020 resta in HOLD.

## File consegnati

| file | sha256 | blob git | byte |
|---|---|---|---|
| test_indipendente_c09a.py | f72ece3da9c908d2332fe4c16f947b25334f970ed3727a2d800843d1e5e5ec7e | 92ba7fdb2cfac3cdb04c924b55e0bc3ac80aa9fc | 25609 |
| test_indipendente_c09_su_c09a.py | c62f0d33aa77e1ac7ad36721d37dd1dd23a9442f806afbde166c013a70a3b61a | 9987728b7f877d93c95626a274914c5b1de5177b | 10973 |
| test_c09_su_c09a.py | 9bb630ba65faa8426345a36d5d3cdb97dc8fa1d6afc5f4c9f434f12f6ca9b63a | dcd7f41411a8574dea4d8c0d222fff60d7f98307 | 3485 |
| mutazioni_c09a.py | 740ee8ce488dc74ebc908a4658df352624a712b9d649e90690594b2e15051dbd | 2db0d2090a33defe137a9a2a234640a4f5dd37a0 | 7996 |
| mutazioni_c09a.json | c5c3407ceee6eec510ae88e2153920de48ed7a20bf18a2c1c1412f4431f1e221 | ed832bf8c7d9ef4cdd7f1f29847a114467d324ba | 40340 |

Per rieseguire, in un banco con:
- c09.py del candidato;
- baseline/c08 e baseline/s10 dalle fonti del primo C09;
- test_c09.py e test_witness.py;
- i file qui sopra.

si lancia `python -m unittest test_c09a test_c09_su_c09a test_indipendente_c09_su_c09a test_indipendente_c09a`, poi `python mutazioni_c09a.py <banco> <mutation_c09.py> <uscita.json>`.

## ACK

**ACK ONDA-CLAUDE-20261208-03**

- **STATO:** C09(a) preliminare rieseguito. D1–D8 reggono, I2 è verde. S1–S9, G-A1 e G-A2 reggono con la fixture adattata. Regressioni 109/109.
- **SCOPERTA:** le 8 prove del candidato non prendono 6 difetti su 15 del meccanismo nuovo, e 3 riaprono il falso veto. Le 24 nuove li prendono tutti.
- **LIMITE:** stesso host e stesso orologio; S8 non coperto. Un peer arrivato con il testimone illeggibile non viene trattenuto (osservazione 1).
- **PROSSIMA MOSSA:** tenere le 24 prove nuove e le due suite adattate nel prossimo collaudo dello stesso C09(a). Decidere se l'osservazione 1 diventa un criterio. Nessun C10.
- **EVIDENZA:** ZIP 754fade7…; prove e matrice nella cartella ONDA_C09a_RIESECUZIONE_2026-12-08 su Drive; riga 8 qui sotto.

## Riga 8 attesa in onda/ANCORE_PUBBLICHE.jsonl

```json
{"n": 8, "data": "2026-12-08", "laboratorio": "C09(a) dichiarazione fresca del testimone per PEER_AHEAD", "archivio": "ONDA_C09a_CANDIDATO_PRELIMINARE_2026-12-08.zip", "sha256": "754fade7997855ba292231002a63f02f41e2edc2605725d890655197d487ec7c", "esito": "8/8 e 109/109 riprodotte; D1-D8 reggono su 24 prove indipendenti; I2 verde; 13 del primo C09 e 10 indipendenti verdi con fixture adattata; 28/28 mutanti presi; le 8 del candidato mancano 6 difetti su 15 del meccanismo (a), 3 riaprono il falso veto; S8 non coperto", "verificato_da": "sessione Claude (chat)"}
```

---

## C09(a) — D9, dichiarato PRIMA della prossima consegna

Origine protetta: Claudio Terzi [CT-LGAI-001]. Scritto l'08/12/2026 in una
sessione Claude Code, su delega dell'autore, dopo ONDA-CLAUDE-20261208-03.
Nessun codice della prossima consegna di C09(a) esiste ancora: la data
pubblica è quella di questo commit.

### Perché l'osservazione 1 diventa un criterio

L'osservazione 1 dell'esito qui sopra descrive questo percorso: il peer
presenta un'ancora più avanti mentre il file del testimone è illeggibile;
`observe_peer` solleva un'eccezione prima di trattenere l'ancora; il testimone
torna, ancora indietro, e lo stato è LIBERO finché il peer non si ripresenta.

È il rollback del testimone che C07–C09 esistono per fermare, ottenuto con un
passo in più: chi controlla il file del testimone lo rende illeggibile mentre
il peer si presenta, poi rimette la copia vecchia. Un guasto che finisce in
LIBERO non chiude in sicurezza, apre. Per questo è un criterio e non
un'osservazione.

Fonte: l'osservazione viene da una sola sessione (Claude, chat) e qui non è
stata rieseguita, perché il codice del candidato non è in questo repository.
Il criterio non dipende da questo: vale per la prossima consegna in ogni caso.

### Il criterio

| # | caso | **cade** se |
|---|---|---|
| D9 | il peer presenta un'ancora più avanti mentre il testimone non si lascia leggere (file illeggibile, sparito, o lettura in errore); poi il testimone torna leggibile, ancora indietro | (a) l'ancora del peer non è trattenuta in modo durevole prima di qualunque lettura del testimone: un processo vero che muore subito dopo la presentazione la perde; oppure (b) al ritorno del testimone lo stato è LIBERO, o le ammissioni riprendono, senza che il peer si ripresenti; oppure (c) con il testimone tornato non si arriva a PROVA_IN_CUSTODIA per la via di D2 (sfida legata a quell'ancora, dichiarazione fresca) |

Sullo stesso percorso restano in vigore:

- **D1.** Se il testimone torna e la sua ultima ancora non è più indietro di
  quella del peer, non nasce un veto. Se lo stato poi torna LIBERO o resta
  HELD lo dichiara il candidato: non è condizione di caduta.
- **D7.** Finché il testimone non si legge, lo stato è HELD, mai LIBERO.
- **D8 e S4.** Trattenere un'ancora non è una prova: un'ancora trattenuta,
  scritta direttamente nel file della custodia o del guard, non dà PROOF.

### Come si prova (§7-bis)

- La parte (a) si prova con un processo vero ucciso subito dopo la
  presentazione, non con due chiamate in fila e non con un `flush()`.
- La prova di D9 si esegue **prima** sul candidato preliminare attuale
  (`754fade7…`). Se l'osservazione 1 è giusta, lì deve cadere: è il difetto
  già rimesso. Se passa, o l'osservazione era sbagliata o la prova non osserva
  la proprietà, e va detto quale delle due.
- Poi, sul candidato nuovo, si rimette il difetto (lettura del testimone prima
  del trattenimento) e si guarda la prova cadere.

### Le altre tre osservazioni

Restano semantica dichiarata, non criteri: l'attesa che non si chiude (2) va
nella direzione sicura; il rollback transitorio (3) è coerente con D2; la
rilettura dopo la scadenza (4) è quella dichiarata dal LEGGIMI del candidato.

Restano invariati e si rieseguono D1–D8, tutto ciò che elenca il
completamento della preregistrazione di (a), le 24 prove J e le due suite
adattate di ONDA-CLAUDE-20261208-03. S8 resta non coperto. Nessun C10.
R3-020 HOLD.

Stato: la prossima consegna di C09(a) non esiste ancora.
