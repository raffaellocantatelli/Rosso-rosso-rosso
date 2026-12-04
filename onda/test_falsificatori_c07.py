"""G1-G6: i falsificatori dichiarati prima di aprire C07, applicati a C07.

Origine protetta: Claudio Terzi [CT-LGAI-001]. Criteri pubblicati il
04/12/2026 alle 09:10:38 UTC (commit 5775b75 su raffaellocantatelli/
Rosso-rosso-rosso, onda/RIESECUZIONI_ONDA.md, sezione C07), prima di
estrarre il payload. I criteri non sono cambiati: qui sono tradotti in prove.
Le prove marcate `_dichiarato` documentano un comportamento che C07 scrive
gia' come non coperto: passano quando il comportamento e' quello dichiarato.

Si esegue dalla radice di C07, accanto a witness.py e test_witness.py:

    python -m unittest -v test_falsificatori_c07
"""
import shutil
import sqlite3
import unittest
from contextlib import closing

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import test_witness as tw

NOW = tw.NOW
from witness import Blocked, MonotoneWitness, r, sign
from anchor_gate import AnchoredAdmission, AnchorBlocked

ERRORI = (Blocked, AnchorBlocked, r.ReceiptError)


class FalsificatoriC07(unittest.TestCase):
    # Riuso dell'impianto di test_witness, senza ereditarne le 19 prove.
    setUp = tw.WitnessChecks.setUp
    reopen = tw.WitnessChecks.reopen
    envelope = tw.WitnessChecks.envelope
    pending = tw.WitnessChecks.pending
    advance = tw.WitnessChecks.advance
    committed = tw.WitnessChecks.committed

    def wsql(self, sql, args=()):
        with closing(sqlite3.connect(self.wp)) as db:
            with db:
                return db.execute(sql, args).fetchall()

    def bloccato(self):
        with self.assertRaises(ERRORI):
            self.gate.accept(self.envelope(), now=NOW)

    # --- G1: rollback selettivo del solo testimone --------------------------
    def test_G1_rollback_del_solo_testimone(self):
        self.committed()
        copia = self.root / "witness_1.db"
        shutil.copy(self.wp, copia)
        a2 = self.committed()                           # il peer tiene questa
        shutil.copy(copia, self.wp)                     # solo il testimone torna indietro
        w = self.reopen()
        gate = AnchoredAdmission(self.j, latest_anchor=w.latest, witness_key=w.public_key)
        with self.assertRaises(ERRORI):                 # il registro piu' avanti non passa
            gate.verify_head()
        with self.assertRaises(ERRORI):
            gate.accept(self.envelope(), now=NOW)
        # Riattestato, il testimone non puo' dire una cosa diversa: stesso successore.
        self.assertEqual(w.advance(self.jp, expected=w.latest()), a2)
        # E se il peer presenta a2 prima della riattestazione, e' un veto.
        shutil.copy(copia, self.wp)
        w = self.reopen()
        self.assertEqual(w.observe_peer(a2)["state"], "PEER_AHEAD")
        with self.assertRaises(Blocked):
            w.latest()

    # --- G2: database del testimone compromesso ------------------------------
    def test_G2_veto_cancellato_dichiarato(self):
        a1 = self.committed()
        self.assertEqual(self.w.observe_peer(sign(self.key, {**a1["checkpoint"], "head": "ab" * 32}))["veto"], True)
        with self.assertRaises(Blocked):
            self.w.latest()
        self.wsql("UPDATE meta SET blocked=0 WHERE singleton=1")
        # Dichiarato in C07: chi amministra il testimone toglie il veto e
        # niente se ne accorge, anche se l'allarme e' ancora li'.
        self.assertEqual(self.reopen().latest(), a1)
        self.assertEqual(len(self.wsql("SELECT * FROM alarms")), 1)

    # --- G3: conflitto a parita' di quota ------------------------------------
    def test_G3_conflitto_a_parita_di_quota(self):
        a1 = self.committed()
        rivale = sign(self.key, {**a1["checkpoint"], "head": "cd" * 32})
        self.assertEqual(self.w.observe_peer(rivale)["state"], "SIGNED_CONFLICT")
        for w in (self.w, self.reopen()):               # anche dopo un riavvio
            with self.assertRaises(Blocked):
                w.latest()
            with self.assertRaises(Blocked):
                w.advance(self.jp, expected=a1)
        self.bloccato()
        self.assertEqual(self.j.audit()["count"], 1)

    # --- G4: veto falso -------------------------------------------------------
    def test_G4_nessun_veto_senza_prova(self):
        a1 = self.committed()
        a2 = self.committed()
        altro = Ed25519PrivateKey.generate()
        self.assertEqual(self.w.observe_peer(a1)["veto"], False)                     # (a) piu' vecchia, coerente
        for falsa in (sign(altro, a2["checkpoint"]),                                 # (b) altra chiave
                      sign(self.key, {**a2["checkpoint"], "journal_id": "f" * 32})): # (c) altro registro
            with self.assertRaises(Blocked):
                self.w.observe_peer(falsa)
        self.assertEqual(self.w.observe_peer(a2)["state"], "MATCH")                  # (d) la stessa
        self.assertEqual(self.reopen().latest(), a2)                                 # nessun veto persistito
        self.assertEqual(self.wsql("SELECT * FROM alarms"), [])
        self.gate.accept(self.envelope(), now=NOW)                                   # si continua a scrivere

    # --- G5: revoca e rotazione ----------------------------------------------
    def test_G5_chiave_nuova_rifiutata(self):
        self.committed()
        with self.assertRaises(Blocked):
            self.reopen(key=Ed25519PrivateKey.generate())

    def test_G5_revoca_bloccata_dal_pin_dichiarato(self):
        self.committed()
        revocato = {k: {**v, "active": False} for k, v in self.trust.items()}
        # Dichiarato in C07: il pin non e' una revoca storicizzata. Revocare un
        # nodo cambia la policy, e il testimone non si apre piu'.
        with self.assertRaises(Blocked):
            self.reopen(trusted=revocato)
        # Al registro, la revoca vale: una busta del nodo revocato e' respinta.
        j = r.PeerReceiptJournal(self.jp, revocato)
        e = self.envelope()
        with self.assertRaises(r.ReceiptError):
            j.accept(e, now=NOW)

    # --- G6: indipendenza -----------------------------------------------------
    def test_G6_stesso_ambiente(self):
        # Testimone e registro sono due file nella stessa cartella dello stesso
        # processo: qualunque «indipendenza» qui e' di file, non di ambiente.
        self.assertEqual(self.wp.parent, self.jp.parent)
        self.assertNotEqual(self.wp.resolve(), self.jp.resolve())


if __name__ == "__main__":
    unittest.main(verbosity=2)
