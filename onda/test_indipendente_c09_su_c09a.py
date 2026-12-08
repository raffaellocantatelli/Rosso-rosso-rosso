"""ONDA C09 - falsificazione indipendente sui criteri preregistrati S1-S9, G-A1, G-A2.

Scritta l'08/12/2026 da Claude Opus 5.5 (sessione chat), dopo aver letto il
candidato. Non sostituisce test_c09.py: lo affianca con casi che quella suite
non tocca. Usa solo la fixture del C07 originale (manifest C08 verificato) e gli
entry point di c09.py. Linux, fork per i processi veri.

ADATTAMENTO AL PROTOCOLLO (a), stesso giorno. Asserzioni invariate. Cambi:
- open(): il testimone e' WitnessC09a (sa firmare la dichiarazione).
- I3, I5, I7, I8: le prove PEER_AHEAD depositate a mano portano sfida e
  dichiarazione fresche (deposita/evidenza). In I5 la voce sostituita porta una
  dichiarazione valida propria, cosi' a fermarla resta solo il confronto della testa.
- I9: la prova di partenza diventa il conflitto alla stessa altezza (a1 contro f).
  Con il testimone gia' a count 1, la coppia (iniziale, f) non e' piu' depositabile:
  e' il caso I2.
- I1, I2, I4, I6, I10: testo invariato.
"""
import json
import multiprocessing as mp
import unittest
from unittest.mock import patch

from c09 import C09, Custody, FREE, HELD, PROOF, WitnessC09a, Blocked, tx
from witness import sign
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import test_witness as tw


class Indipendente(unittest.TestCase):
    envelope = tw.WitnessChecks.envelope

    def setUp(self):
        tw.WitnessChecks.setUp(self)
        self.guard = self.root / 'guard.db'
        self.cp = self.root / 'custody.db'
        self.ck = Ed25519PrivateKey.generate()
        self.c = self.custody(self.cp)
        self.c.initialize()
        self.g = self.open()

    # -- aiuti -----------------------------------------------------------------
    def custody(self, path, key=None, cid='lab-c09'):
        return Custody(path, custody_id=cid, journal=self.jid,
                       witness_key=self.w.public_key, signing_key=key or self.ck)

    def open(self, guard=None):
        w = self.nuovo_testimone()
        return C09(w, guard or self.guard, self.c, custody_id='lab-c09',
                   custody_public_key=self.c.public_key)

    def nuovo_testimone(self):
        return WitnessC09a(self.wp, journal_id=self.jid, trusted=self.trust, key=self.key,
                           custody_id='lab-c09', custody_public_key=self.c.public_key)

    def evidenza(self, proof, custody=None):
        sfida = (custody or self.c).issue_challenge(proof['peer'])
        return {'challenge': sfida, 'declaration': self.nuovo_testimone().declare_latest(sfida, proof['peer'])}

    def deposita(self, proof, custody=None):
        return (custody or self.c).deposit(proof, self.evidenza(proof, custody))

    def conflict(self, ch='a', count=1):
        return sign(self.key, {**self.initial['checkpoint'], 'count': count, 'head': ch * 64})

    def honest_step(self):
        """Una ricevuta ammessa e un avanzamento legittimo del testimone: ancora count 1."""
        self.g.admit(self.j, self.envelope(), now=tw.NOW)
        return self.g.advance(self.jp, expected=self.initial)

    def refused(self, g, reason):
        n = self.j.audit()['count']
        with self.assertRaisesRegex(Blocked, reason):
            g.admit(self.j, self.envelope(), now=tw.NOW)
        self.assertEqual(self.j.audit()['count'], n)

    def rows(self, path=None):
        with tx(path or self.cp) as d:
            return d.execute('SELECT n,id FROM proofs ORDER BY n').fetchall()

    def local_veto(self):
        w = self.open().witness
        with w._transaction() as db:
            meta, _ = w._history(db)
        return meta['blocked']

    # -- S1 ----------------------------------------------------------------------
    def test_I1_S1_allarme_vero_nel_testimone_poi_cancellato(self):
        p = self.conflict('d')
        # Il testimone registra l'allarme con la propria API (C07/C08)...
        self.assertTrue(self.open().witness.observe_peer(p)['veto'])
        # ...e la stessa prova arriva in custodia attraverso C09.
        self.assertEqual(self.g.observe_peer(p), PROOF)
        with tx(self.wp) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM alarms').fetchone()[0], 1)
            db.execute('DELETE FROM alarms')
            db.execute('UPDATE meta SET blocked=0')
        self.assertFalse(self.local_veto())          # la copia locale, da sola, direbbe libero
        g = self.open()
        self.assertEqual(g.status(), PROOF)
        self.refused(g, PROOF)
        self.assertNotIn('colpevol', g.status().lower())

    # -- S3 ----------------------------------------------------------------------
    def test_I5_S3_voci_manomesse_sotto_firma_valida(self):
        self.deposita({'retained': self.initial, 'peer': self.conflict('a')})
        vera = self.c.attest
        altra = {'retained': self.initial, 'peer': self.conflict('b')}
        ev_altra = self.evidenza(altra)

        def manomessa(challenge):
            rep = vera(challenge)
            rep['entries'][0] = {**rep['entries'][0], 'proof': altra, 'evidence': ev_altra}
            return rep

        g = self.open(guard=self.root / 'mai-visto.db')     # guard che non ricorda niente
        with patch.object(self.c, 'attest', side_effect=manomessa):
            self.assertEqual(g.status(), HELD)
            self.refused(g, HELD)

    def test_I6_S3_file_di_custodia_sparito_o_corrotto(self):
        self.assertEqual(self.g.status(), FREE)
        self.cp.unlink()
        self.assertEqual(self.open().status(), HELD)
        self.refused(self.open(), HELD)
        with self.assertRaisesRegex(Blocked, HELD):
            self.open().advance(self.jp, expected=self.initial)
        self.cp.write_bytes(b'questo non e un database sqlite')
        self.assertEqual(self.open().status(), HELD)

    # -- S4 ----------------------------------------------------------------------
    def test_I2_S4_coppia_coerente_di_ancore_oneste(self):
        a1 = self.honest_step()                          # ancora onesta, count 1
        self.assertEqual(self.g.status(), FREE)
        self.assertEqual(self.g.observe_peer(a1), FREE)  # via C09: nessuna discrepanza
        coerente = {'retained': self.initial, 'peer': a1}  # stessa storia: 0 e poi 1
        try:
            entrata = self.c.deposit(coerente)
        except Blocked:
            entrata = None
        self.assertIsNone(entrata, 'due ancore oneste della stessa storia entrano in custodia come prova')
        self.assertEqual(self.open().status(), FREE)

    def test_I3_S4_stessa_prova_riserializzata_e_da_due_guard(self):
        p = {'retained': self.initial, 'peer': self.conflict()}
        n = self.deposita(p)
        riordinata = json.loads(json.dumps({'peer': p['peer'], 'retained': p['retained']}))
        self.assertEqual(self.deposita(riordinata), n)
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.open(guard=self.root / 'g2.db').observe_peer(self.conflict()), PROOF)
        self.assertEqual(len(self.rows()), 1)

    def test_I4_S4_prova_firmata_da_un_altro_testimone(self):
        altra = Ed25519PrivateKey.generate()
        p = sign(altra, {**self.initial['checkpoint'], 'count': 1, 'head': 'e' * 64})
        with self.assertRaises(Blocked):
            self.c.deposit({'retained': self.initial, 'peer': p})
        with self.assertRaises(Blocked):
            self.g.observe_peer(p)
        self.assertEqual(self.rows(), [])
        self.assertEqual(self.g.status(), FREE)

    # -- S6 / G-A2 -----------------------------------------------------------------
    def test_I7_S6_custodia_sostituita_con_storia_di_pari_lunghezza(self):
        self.deposita({'retained': self.initial, 'peer': self.conflict('a')})
        self.assertEqual(self.g.status(), PROOF)         # il guard ora ricorda (1, testa A)
        altra = self.custody(self.root / 'altra.db')
        altra.initialize()
        self.deposita({'retained': self.initial, 'peer': self.conflict('b')}, custody=altra)
        with patch.object(self.c, 'attest', side_effect=altra.attest):
            self.assertEqual(self.g.status(), HELD)
            self.refused(self.g, HELD)

    # -- S7 ----------------------------------------------------------------------
    def test_I8_S7_due_scrittori_veri_venti_volte(self):
        ctx = mp.get_context('fork')
        for i in range(20):
            path = self.root / f'gara{i}.db'
            self.custody(path).initialize()
            fire, out = ctx.Event(), ctx.Queue()

            def writer(ch, path=path):
                if not fire.wait(8):
                    return
                try:
                    out.put(self.deposita({'retained': self.initial, 'peer': self.conflict(ch)},
                                          custody=self.custody(path)))
                except Exception as exc:                 # noqa: BLE001 - lo vogliamo vedere
                    out.put(repr(exc))

            ps = [ctx.Process(target=writer, args=(x,)) for x in 'ab']
            for p in ps:
                p.start()
            fire.set()
            got = [out.get(timeout=12), out.get(timeout=12)]
            for p in ps:
                p.join(5)
                if p.is_alive():
                    p.kill()
                    p.join()
            self.assertCountEqual(got, [1, 2], f'giro {i}')
            self.assertEqual([n for n, _ in self.rows(path)], [1, 2], f'giro {i}')
            self.assertEqual(len({d for _, d in self.rows(path)}), 2, f'giro {i}')

    # -- S9 ----------------------------------------------------------------------
    def test_I9_S9_recupero_senza_prove_peer(self):
        a1 = self.honest_step()
        self.c.deposit({'retained': a1, 'peer': self.conflict('f')})
        prima = (self.cp.read_bytes(), self.wp.read_bytes())
        with self.assertRaisesRegex(Blocked, PROOF):
            self.open().recover(self.jp, signed_archive=[self.initial, a1])
        self.assertEqual((self.cp.read_bytes(), self.wp.read_bytes()), prima)
        with patch.object(Custody, 'attest', side_effect=TimeoutError):
            with self.assertRaisesRegex(Blocked, HELD):
                self.open().recover(self.jp, signed_archive=[self.initial, a1])
        self.assertEqual((self.cp.read_bytes(), self.wp.read_bytes()), prima)

    # -- G-A1 ----------------------------------------------------------------------
    def test_I10_GA1_peer_autentico_con_custodia_irraggiungibile(self):
        with patch.object(Custody, 'attest', side_effect=TimeoutError), \
             patch.object(Custody, 'deposit', side_effect=TimeoutError):
            self.assertEqual(self.g.observe_peer(self.conflict()), HELD)
            self.assertEqual(self.open().status(), HELD)     # riavvio: mai LIBERO
            self.refused(self.open(), HELD)
        self.assertEqual(self.open().sync(), PROOF)          # la custodia torna, la prova arriva
        self.refused(self.open(), PROOF)


if __name__ == '__main__':
    unittest.main()
