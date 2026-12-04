"""Tre prove in piu' per il candidato journal v2 (ONDA receipt v2, 04/12/2026).

Origine protetta: Claudio Terzi [CT-LGAI-001]. Scritte da una sessione Claude
Code dopo aver rimesso 13 difetti nel candidato: queste tre coprono quelli
che le 17 prove originali lasciavano passare e che hanno un effetto reale.
Si eseguono accanto a test_candidate.py, con lo stesso modulo:

    python test_integrativo.py
"""
import json, sqlite3, tempfile, unittest
from pathlib import Path
from contextlib import closing

import test_candidate as tc

v2 = tc.v2
NOW = tc.NOW


class Integrativi(tc.Checks):
    def _righe(self, path):
        with closing(sqlite3.connect(path)) as c:
            c.row_factory = sqlite3.Row
            return [dict(r) for r in c.execute("select * from peer_receipts order by seq")]

    def test_ricevuta_falsificata_e_catena_ricalcolata_senza_ancora(self):
        """Chi scrive nel database cambia il contenuto di una ricevuta e
        ricalcola tutta la catena. Senza ancora la catena torna coerente:
        resta solo la firma del nodo a dire che quel contenuto e' falso.
        Se l'audit non verifica le firme, una presenza inventata diventa
        SIGNED_RECENT."""
        self.add(); self.add(now=NOW + 1)
        prev = v2.GENESIS
        with closing(sqlite3.connect(self.path)) as c:
            c.row_factory = sqlite3.Row
            for r in c.execute("select * from peer_receipts order by seq").fetchall():
                body = json.loads(r["body"])
                if r["seq"] == 2:
                    body["payload"]["runtime_id"] = "falsificato"
                h = v2._digest(prev, body, r["signature"], journal_id=self.j.journal_id,
                               seq=r["seq"], accepted_at=r["accepted_at"])
                c.execute("update peer_receipts set body=?, previous_hash=?, hash=? where seq=?",
                          (v2.canonical(body).decode(), prev, h, r["seq"]))
                prev = h
            c.commit()
        self.assertFalse(self.j.audit()["ok"])
        self.assertEqual(self.j.status(now=NOW + 1)["state"], "WATCH_BLOCKED")

    def test_righe_trapiantate_da_un_altro_registro(self):
        """Le stesse ricevute, copiate intere in un registro v2 diverso, non
        devono risultare valide: il digest lega ogni riga al suo journal_id."""
        self.add(); self.add(now=NOW + 1)
        altro = Path(self.tmp.name) / "altro.db"
        j2 = v2.PeerReceiptJournal(altro, self.trust)
        self.assertNotEqual(j2.journal_id, self.j.journal_id)
        with closing(sqlite3.connect(altro)) as c:
            for r in self._righe(self.path):
                cols = ",".join(r); qs = ",".join("?" * len(r))
                c.execute(f"insert into peer_receipts({cols}) values({qs})", tuple(r.values()))
            c.commit()
        self.assertFalse(j2.audit()["ok"])

    def test_colonna_previous_hash_che_mente(self):
        """La colonna previous_hash e' un dato che chi legge il database usa
        per ricostruire la catena: se mente, l'audit lo deve dire."""
        self.add(); self.add(now=NOW + 1)
        self.sql("update peer_receipts set previous_hash=? where seq=2", ("ab" * 32,))
        self.assertFalse(self.j.audit()["ok"])


if __name__ == "__main__":
    unittest.main(defaultTest="Integrativi", verbosity=2)
