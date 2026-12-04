"""I sei falsificatori dichiarati prima di vedere C06, applicati a C06.

Origine protetta: Claudio Terzi [CT-LGAI-001]. Criteri depositati il
04/12/2026 alle 08:53 UTC (commit 2f80182, repository privato
R3-Protocollo-Oro-Rosso, onda_verifica/RIESECUZIONI_ONDA.md, sezione C06),
prima che l'archivio arrivasse. Qui i criteri NON sono cambiati: sono
tradotti in prove. Dove un criterio cade su qualcosa che C06 dichiara gia'
come non coperto, la prova lo registra come tale invece di nasconderlo.

Si esegue nella cartella del laboratorio C06, accanto ad anchor_gate.py:

    python -m unittest -v test_falsificatori_c06

Ogni nome di prova porta il numero del falsificatore. Le prove marcate
`_dichiarato_non_coperto` documentano una caduta che C06 ha gia' scritto
nel LEGGIMI: passano quando il comportamento e' quello dichiarato.
"""
import json
import os
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path

import test_candidate as base
from test_candidate import NOW, connection, v2
from anchor_gate import AnchoredAdmission, AnchorBlocked
from candidato import peer_receipts as module
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

QUI = Path(__file__).resolve().parent
ERRORI = (AnchorBlocked, v2.ReceiptError, module.ReceiptError)

# Un processo figlio: apre il registro, ammette UNA busta attraverso il
# cancello, stampa l'esito. Con "muori" esce con os._exit subito dopo la
# scrittura: niente chiusure ordinate, niente attestazione.
FIGLIO = textwrap.dedent('''
    import json, os, sys, time
    sys.path.insert(0, sys.argv[1])
    from candidato import peer_receipts as module
    from anchor_gate import AnchoredAdmission
    path, trust, ancora, busta, now, modo = sys.argv[2], json.loads(sys.argv[3]), json.loads(sys.argv[4]), json.loads(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
    j = module.PeerReceiptJournal(path, trust)
    g = AnchoredAdmission(j, latest_anchor=lambda: ancora, witness_key=sys.argv[8])
    if modo.startswith("attendi:"):
        segnale = modo.split(":", 1)[1]
        while not os.path.exists(segnale):
            time.sleep(0.001)
    try:
        r = g.accept(busta, now=now)
        print(json.dumps({"ok": True, "seq": r["seq"]}), flush=True)
    except Exception as e:
        print(json.dumps({"ok": False, "errore": type(e).__name__ + ": " + str(e)}), flush=True)
    if modo == "muori":
        os._exit(0)
''')


class Falsificatori(unittest.TestCase):
    envelope = base.Checks.envelope
    add = base.Checks.add
    sql = base.Checks.sql
    anchor = base.Checks.anchor

    def setUp(self):
        base.Checks.setUp(self)
        self.witness = Ed25519PrivateKey.generate()
        self.pub = self._pub(self.witness)
        self.external = self.sign(self.anchor())
        self.gate = AnchoredAdmission(self.j, latest_anchor=lambda: self.external, witness_key=self.pub)

    @staticmethod
    def _pub(chiave):
        return chiave.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()

    def sign(self, checkpoint, key=None):
        msg = module.canonical({"purpose": "R3-ANCHOR/1", "checkpoint": checkpoint})
        return {"checkpoint": checkpoint, "signature": (key or self.witness).sign(msg).hex()}

    def figlio(self, busta, ancora, modo="normale", now=NOW):
        return subprocess.Popen(
            [sys.executable, "-c", FIGLIO, str(QUI), str(self.path), json.dumps(self.trust),
             json.dumps(ancora), json.dumps(busta), str(now), modo, self.pub],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def esito(self, p):
        out, err = p.communicate(timeout=60)
        righe = [r for r in out.splitlines() if r.strip()]
        self.assertTrue(righe, err)
        return json.loads(righe[-1])

    def righe(self):
        with connection(self.path) as c:
            return [json.loads(r[0]) for r in c.execute("select body from peer_receipts order by seq")]

    # --- F1: interruzione fra scrittura e attestazione -------------------
    def test_F1_processo_che_muore_dopo_la_scrittura(self):
        e1 = self.envelope(self.j)
        r = self.esito(self.figlio(e1, self.external, modo="muori"))
        self.assertTrue(r["ok"], r)

        # Riapertura: un processo nuovo, oggetti nuovi.
        j = module.PeerReceiptJournal(self.path, self.trust)
        gate = AnchoredAdmission(j, latest_anchor=lambda: self.external, witness_key=self.pub)
        self.assertEqual(len(self.righe()), 1, "la ricevuta scritta e' andata persa")
        with self.assertRaises(AnchorBlocked):          # non risulta attestata
            gate.verify_head()
        with self.assertRaises(ERRORI):                 # e niente si scrive sopra
            gate.accept(self.envelope(j), now=NOW)
        self.assertEqual(len(self.righe()), 1)

        # Non bloccato per sempre: il testimone attesta la testa corrente.
        self.external = self.sign({k: j.audit()[k] for k in ("journal_format", "journal_id", "count", "head")})
        self.assertTrue(gate.verify_head()["ok"])
        gate.accept(self.envelope(j), now=NOW)
        sfide = [b["challenge"] for b in self.righe()]
        self.assertEqual(len(sfide), 2)
        self.assertEqual(sfide.count(e1["challenge"]), 1, "la ricevuta interrotta e' stata duplicata")

    # --- F2: rollback congiunto di database e ancora ---------------------
    def test_F2_rollback_congiunto_dichiarato_non_coperto(self):
        self.gate.accept(self.envelope(self.j), now=NOW)
        a1 = self.sign(self.anchor())
        istantanea = self.path.read_bytes()
        self.external = a1
        self.gate.accept(self.envelope(self.j), now=NOW)
        a2 = self.sign(self.anchor())                   # il peer tiene questa
        self.external = a2
        self.assertEqual(self.gate.verify_head()["count"], 2)

        self.path.write_bytes(istantanea)               # database indietro...
        self.external = a1                              # ...e ancora indietro
        j = module.PeerReceiptJournal(self.path, self.trust)
        gate = AnchoredAdmission(j, latest_anchor=lambda: self.external, witness_key=self.pub)
        # C06 lo dichiara: senza una fonte esterna questo caso non si vede.
        self.assertEqual(gate.verify_head()["count"], 1)
        # Ma l'ancora che il peer tiene in mano lo dimostra da sola.
        self.assertTrue(rollback_dimostrato(a1, [a2], self.pub))

    # --- F3: perdita del testimone ----------------------------------------
    def test_F3a_testimone_assente_blocca(self):
        for lettore in (lambda: None, lambda: (_ for _ in ()).throw(OSError("perso"))):
            gate = AnchoredAdmission(self.j, latest_anchor=lettore, witness_key=self.pub)
            with self.assertRaises(AnchorBlocked):
                gate.verify_head()
            with self.assertRaises(ERRORI):
                gate.accept(self.envelope(self.j), now=NOW)
        self.assertEqual(len(self.righe()), 0)

    def test_F3b_testimone_nuovo_firma_storia_riscritta_dichiarato_non_coperto(self):
        self.gate.accept(self.envelope(self.j), now=NOW)
        self.external = self.sign(self.anchor())
        # Chi scrive nel database riscrive accepted_at e ricalcola la catena.
        with connection(self.path) as c:
            c.row_factory = __import__("sqlite3").Row
            r = c.execute("select * from peer_receipts").fetchone()
            h = v2._digest(v2.GENESIS, json.loads(r["body"]), r["signature"], journal_id=self.j.journal_id,
                           seq=1, accepted_at=r["accepted_at"] + 3600)
            c.execute("update peer_receipts set accepted_at=?, hash=?", (r["accepted_at"] + 3600, h))
        with self.assertRaises(AnchorBlocked):          # col testimone vecchio si vede
            self.gate.verify_head()
        # Il testimone si perde; uno nuovo firma cio' che il registro dice oggi.
        nuovo = Ed25519PrivateKey.generate()
        a = self.sign({k: self.j.audit()[k] for k in ("journal_format", "journal_id", "count", "head")}, nuovo)
        gate = AnchoredAdmission(self.j, latest_anchor=lambda: a, witness_key=self._pub(nuovo))
        # Nessuna traccia del cambio di testimone: la storia riscritta passa.
        self.assertTrue(gate.verify_head()["ok"])

    # --- F4: revoca -----------------------------------------------------------
    def test_F4a_ricevuta_firmata_dopo_la_revoca(self):
        e = self.envelope(self.j)                       # sfida emessa prima della revoca
        revocato = json.loads(json.dumps(self.trust)); revocato["node-a"]["active"] = False
        j = module.PeerReceiptJournal(self.path, revocato)
        gate = AnchoredAdmission(j, latest_anchor=lambda: self.external, witness_key=self.pub)
        with self.assertRaises(ERRORI):
            gate.accept(e, now=NOW)

    def test_F4b_la_storia_prima_della_revoca_resta_valida(self):
        self.gate.accept(self.envelope(self.j), now=NOW)
        self.external = self.sign(self.anchor())
        revocato = json.loads(json.dumps(self.trust)); revocato["node-a"]["active"] = False
        j = module.PeerReceiptJournal(self.path, revocato)
        gate = AnchoredAdmission(j, latest_anchor=lambda: self.external, witness_key=self.pub)
        self.assertTrue(gate.verify_head()["ok"])

    def test_F4c_revoca_annullabile_dalla_configurazione_dichiarato_non_coperto(self):
        revocato = json.loads(json.dumps(self.trust)); revocato["node-a"]["active"] = False
        j = module.PeerReceiptJournal(self.path, revocato)
        with self.assertRaises(ERRORI):
            j.issue_challenge("node-a", "HEARTBEAT", now=NOW)
        # La revoca vive nella configurazione dell'host, non nel registro:
        # rimettere True la annulla e niente ne resta.
        j = module.PeerReceiptJournal(self.path, self.trust)
        gate = AnchoredAdmission(j, latest_anchor=lambda: self.external, witness_key=self.pub)
        gate.accept(self.envelope(j), now=NOW)
        self.assertEqual(len(self.righe()), 1)

    # --- F5: due scrittori veri sulla stessa testa -------------------------
    def test_F5_due_processi_sulla_stessa_ancora(self):
        segnale = Path(self.tmp.name) / "via"
        processi = [self.figlio(self.envelope(self.j), self.external, modo=f"attendi:{segnale}") for _ in range(2)]
        segnale.write_text("1")
        esiti = [self.esito(p) for p in processi]
        self.assertEqual(sum(e["ok"] for e in esiti), 1, esiti)
        self.assertTrue(any(not e["ok"] for e in esiti), "lo sconfitto deve ricevere un errore")
        self.assertEqual(len(self.righe()), 1)

    # --- F6: riuso di una ricevuta dopo un riavvio -------------------------
    def test_F6_stessa_busta_dopo_un_riavvio(self):
        e = self.envelope(self.j)
        self.assertTrue(self.esito(self.figlio(e, self.external))["ok"])
        self.external = self.sign(self.anchor())
        self.sql("update peer_challenges set used=0 where nonce=?", (e["challenge"],))
        r = self.esito(self.figlio(e, self.external))   # processo nuovo, stessa busta
        self.assertFalse(r["ok"], r)
        self.assertEqual(len(self.righe()), 1)


def rollback_dimostrato(ancora_corrente, ancore_viste, chiave_testimone):
    """Capacita' combinata, NON parte di C06: chi tiene un'ancora firmata piu'
    avanti di quella che il registro mostra oggi prova un rollback, o un
    ramo, senza fidarsi di nessuno. Basta la firma del testimone."""
    cur = ancora_corrente["checkpoint"]
    for vista in ancore_viste:
        cp = vista["checkpoint"]
        try:
            module._verify_ed25519(chiave_testimone,
                                   module.canonical({"purpose": "R3-ANCHOR/1", "checkpoint": cp}),
                                   vista["signature"])
        except Exception:
            continue                                     # un'ancora non firmata non prova niente
        if cp["journal_id"] != cur["journal_id"]:
            continue
        if cp["count"] > cur["count"] or (cp["count"] == cur["count"] and cp["head"] != cur["head"]):
            return True
    return False


if __name__ == "__main__":
    unittest.main(verbosity=2)
