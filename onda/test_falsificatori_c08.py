"""R1-R7: i falsificatori dichiarati prima che C08 esistesse, applicati a C08.

Origine protetta: Claudio Terzi [CT-LGAI-001]. Criteri pubblicati il
04/12/2026 alle 09:16:30 UTC (commit 1eff8e3 su raffaellocantatelli/
Rosso-rosso-rosso, onda/RIESECUZIONI_ONDA.md), prima che C08 esistesse.
Scritte senza guardare test_recovery.py di C08: due suite indipendenti sullo
stesso criterio vedono cose diverse (C05, C06, C07 lo hanno mostrato).
Le prove `_dichiarato` documentano un limite che C08 scrive gia'.

Si esegue dalla radice di C08, accanto a recoverable_witness.py:

    python -m unittest -v test_falsificatori_c08
"""
import json
import os
import sqlite3
import subprocess
import sys
import textwrap
import unittest
from contextlib import closing
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from recoverable_witness import RecoverableWitness, Blocked, r
from witness import sign
from anchor_gate import AnchoredAdmission, AnchorBlocked
import test_witness as tw

QUI = Path(__file__).resolve().parent
NOW = tw.NOW
ERRORI = (Blocked, AnchorBlocked, r.ReceiptError)


class FalsificatoriC08(unittest.TestCase):
    setUp = tw.WitnessChecks.setUp
    envelope = tw.WitnessChecks.envelope
    pending = tw.WitnessChecks.pending
    advance = tw.WitnessChecks.advance
    committed = tw.WitnessChecks.committed

    def apri(self):
        return RecoverableWitness(self.wp, journal_id=self.jid, trusted=self.trust, key=self.key)

    def wsql(self, sql, args=()):
        with closing(sqlite3.connect(self.wp)) as db:
            with db:
                return db.execute(sql, args).fetchall()

    def ancore(self):
        return [json.loads(s) for (s,) in self.wsql("SELECT signed FROM anchors ORDER BY count")]

    def fermo(self, w):
        with self.assertRaises(Blocked):
            w.latest()
        gate = AnchoredAdmission(self.j, latest_anchor=w.latest, witness_key=w.public_key)
        with self.assertRaises(ERRORI):
            gate.accept(self.envelope(), now=NOW)

    def indietro_di(self, k, totale):
        """Il testimone firma `totale` passi; poi torna indietro di k."""
        copie = []
        for _ in range(totale):
            copie.append(self.wp.read_bytes())
            self.committed()
        archivio = self.ancore()
        self.wp.write_bytes(copie[totale - k])
        return archivio

    # --- R1 ------------------------------------------------------------------
    def test_R1_recupero_di_tre_passi_con_le_firme_di_allora(self):
        archivio = self.indietro_di(3, 4)
        w = self.apri()
        self.assertEqual(w.latest()["checkpoint"]["count"], 1)
        self.assertEqual(w.recover(self.jp, signed_archive=archivio), archivio[-1])
        self.assertEqual(self.ancore(), archivio)        # byte per byte le firme di allora
        gate = AnchoredAdmission(self.j, latest_anchor=self.apri().latest, witness_key=w.public_key)
        self.assertTrue(gate.verify_head()["ok"])        # e si riparte
        gate.accept(self.envelope(), now=NOW)

    def test_R1_un_passo_intermedio_firmato_da_altri(self):
        archivio = self.indietro_di(3, 4)
        estraneo = Ed25519PrivateKey.generate()
        archivio[3] = sign(estraneo, archivio[3]["checkpoint"])
        with self.assertRaises(Blocked):
            self.apri().recover(self.jp, signed_archive=archivio)
        self.assertEqual(len(self.ancore()), 2)          # niente scritto

    def test_R1_archivio_autentico_ma_registro_riscritto(self):
        archivio = self.indietro_di(2, 3)
        # Si riscrive il registro ricalcolando la catena: firme dei nodi intatte,
        # ma le teste non sono piu' quelle che il testimone aveva firmato.
        with closing(sqlite3.connect(self.jp)) as db:
            db.row_factory = sqlite3.Row
            prev = r.GENESIS
            with db:
                for row in db.execute("SELECT * FROM peer_receipts ORDER BY seq").fetchall():
                    h = r._digest(prev, json.loads(row["body"]), row["signature"], journal_id=self.jid,
                                  seq=row["seq"], accepted_at=row["accepted_at"] + 1)
                    db.execute("UPDATE peer_receipts SET accepted_at=?, previous_hash=?, hash=? WHERE seq=?",
                               (row["accepted_at"] + 1, prev, h, row["seq"]))
                    prev = h
        with self.assertRaises(Blocked):
            self.apri().recover(self.jp, signed_archive=archivio)

    def test_R1_aggiunta_due_rami_non_si_mescolano(self):
        """Scritta DOPO aver letto il codice di C08 (non preregistrata): togliendo
        il confronto col prefisso trattenuto, ne' le 15 prove di C08 ne' le
        altre di questo file cadevano. Caso: il testimone ha firmato due rami
        (equivocazione dopo un rollback). Il testimone tiene il ramo A fino a
        quota 2; il registro e l'archivio dicono il ramo B fino a quota 3. Il
        recupero non deve aggiungere B3 sopra A1-A2: la storia sarebbe mescolata."""
        vuoto = self.jp.read_bytes()
        self.committed(); self.committed()              # ramo A: testimone a quota 2
        ramo_a = self.wp.read_bytes()
        self.jp.write_bytes(vuoto)                       # ramo B: altre ricevute dalla genesi
        archivio_b = [self.ancore()[0]]
        for n in (1, 2, 3):
            self.j.accept(self.envelope(), now=NOW)
            a = self.j.audit()
            archivio_b.append(sign(self.key, {k: a[k] for k in ("journal_format", "journal_id", "count", "head")}))
        self.wp.write_bytes(ramo_a)
        trattenuto = self.ancore()
        self.assertEqual(trattenuto[0], archivio_b[0])                      # stessa genesi
        self.assertNotEqual(trattenuto[1]["checkpoint"]["head"],              # due rami davvero
                            archivio_b[1]["checkpoint"]["head"])
        with self.assertRaises(Blocked):
            self.apri().recover(self.jp, signed_archive=archivio_b)
        self.assertEqual(len(self.ancore()), 3)

    # --- R2 ------------------------------------------------------------------
    def test_R2_rollback_congiunto_dichiarato_e_veto_col_peer(self):
        copie_w, copie_j = [], []
        for _ in range(3):
            copie_w.append(self.wp.read_bytes()); copie_j.append(self.jp.read_bytes())
            self.committed()
        archivio_vero = self.ancore()
        # Registro e testimone tornano indietro insieme a quota 1.
        self.wp.write_bytes(copie_w[2]); self.jp.write_bytes(copie_j[2])
        w = self.apri()
        archivio_vecchio = self.ancore()
        # Dichiarato: senza una prova fuori, il recupero sul ramo vecchio passa.
        self.assertEqual(w.recover(self.jp, signed_archive=archivio_vecchio), archivio_vecchio[-1])
        # Con l'ancora piu' avanti tenuta da un peer: veto, e il recupero si ferma.
        with self.assertRaises(Blocked):
            w.recover(self.jp, signed_archive=archivio_vecchio, peer_proofs=[archivio_vero[-1]])
        self.fermo(self.apri())

    # --- R3 ------------------------------------------------------------------
    def test_R3_veto_ricostruito_dalle_prove(self):
        a = self.committed()
        rivale = sign(self.key, {**a["checkpoint"], "head": "ef" * 32})
        self.assertTrue(self.apri().observe_peer(rivale)["veto"])
        self.wsql("UPDATE meta SET blocked=0 WHERE singleton=1")
        self.fermo(self.apri())

    # --- R4 ------------------------------------------------------------------
    def test_R4_allarmi_falsi_non_bloccano(self):
        a1 = self.committed()
        a2 = self.committed()
        estraneo = Ed25519PrivateKey.generate()
        falsi = [
            {**sign(self.key, {**a2["checkpoint"], "head": "aa" * 32}), "signature": "00" * 64},   # firma rotta
            sign(self.key, {**a2["checkpoint"], "journal_id": "e" * 32, "head": "bb" * 32}),      # altro registro
            sign(estraneo, {**a2["checkpoint"], "head": "cc" * 32}),                               # altra chiave
            a1,                                                                                    # autentica e coerente
        ]
        for i, f in enumerate(falsi):
            self.wsql("INSERT INTO alarms(reason, signed) VALUES(?, ?)", (f"FALSO_{i}", r.canonical(f).decode()))
        self.wsql("INSERT INTO alarms(reason, signed) VALUES('ROTTO', '{non json')")
        self.wsql("UPDATE meta SET blocked=1 WHERE singleton=1")        # anche il flag dice «bloccato»
        w = self.apri()
        self.assertEqual(w.latest(), a2)
        AnchoredAdmission(self.j, latest_anchor=w.latest, witness_key=w.public_key).accept(self.envelope(), now=NOW)

    # --- R5 ------------------------------------------------------------------
    def test_R5_allarme_cancellato_dichiarato(self):
        a = self.committed()
        self.apri().observe_peer(sign(self.key, {**a["checkpoint"], "head": "dd" * 32}))
        self.fermo(self.apri())
        self.wsql("DELETE FROM alarms")
        # Dichiarato in C08: senza una copia fuori, la cancellazione non si vede.
        self.assertEqual(self.apri().latest(), a)

    # --- R6 ------------------------------------------------------------------
    def test_R6_processo_che_muore_a_meta_del_recupero(self):
        archivio = self.indietro_di(3, 4)
        prima = self.wp.read_bytes()
        figlio = textwrap.dedent('''
            import json, os, sys
            sys.path.insert(0, sys.argv[1])
            import recoverable_witness as rw
            from witness import r
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            from cryptography.hazmat.primitives import serialization
            key = serialization.load_pem_private_key(sys.argv[5].encode(), None)
            originale = rw.RecoverableWitness._insert_recovered
            fatti = []
            def muori_dopo_il_primo(self, db, n, signed):
                originale(self, db, n, signed)
                fatti.append(n)
                if len(fatti) == 1:
                    os._exit(0)          # a meta' della transazione, senza commit
            rw.RecoverableWitness._insert_recovered = muori_dopo_il_primo
            w = rw.RecoverableWitness(sys.argv[2], journal_id=sys.argv[3], trusted=json.loads(sys.argv[4]), key=key)
            w.recover(sys.argv[6], signed_archive=json.loads(sys.argv[7]))
        ''')
        from cryptography.hazmat.primitives import serialization
        pem = self.key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                     serialization.NoEncryption()).decode()
        p = subprocess.run([sys.executable, "-c", figlio, str(QUI), str(self.wp), self.jid, json.dumps(self.trust),
                            pem, str(self.jp), json.dumps(archivio)], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.wp.read_bytes(), prima, "il recupero interrotto ha lasciato traccia")
        w = self.apri()
        self.assertEqual(w.recover(self.jp, signed_archive=archivio), archivio[-1])     # converge
        conte = [c for (c,) in self.wsql("SELECT count FROM anchors")]
        self.assertEqual(len(conte), len(set(conte)))                                  # una testa per quota
        self.assertEqual(self.ancore(), archivio)

    # --- R7 ------------------------------------------------------------------
    def test_R7_il_recupero_non_aggira_il_veto(self):
        archivio = self.indietro_di(2, 3)
        w = self.apri()
        a = w.latest()
        w.observe_peer(sign(self.key, {**a["checkpoint"], "head": "12" * 32}))
        allarmi = self.wsql("SELECT reason, signed FROM alarms")
        with self.assertRaises(Blocked):
            self.apri().recover(self.jp, signed_archive=archivio)
        self.assertEqual(self.wsql("SELECT reason, signed FROM alarms"), allarmi)   # non cancellati
        self.assertEqual(len(self.ancore()), len(archivio) - 2)                     # niente recuperato
        self.fermo(self.apri())


if __name__ == "__main__":
    unittest.main(verbosity=2)
