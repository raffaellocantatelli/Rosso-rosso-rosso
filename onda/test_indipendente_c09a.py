"""ONDA C09(a) - falsificazione indipendente sui criteri preregistrati D1-D8.

Scritta l'08/12/2026 da Claude Opus 5.5 (sessione chat), dopo la consegna del
candidato preliminare. I criteri sono quelli pubblicati prima del codice
(c42354d alle 09:35:37Z, 4cf931a alle 09:37:16Z, PR #18). Usa la fixture del
C07 originale e gli entry point di c09.py. Le dichiarazioni del testimone si
ottengono con WitnessC09a.declare_latest. La chiave del testimone si usa a mano
solo in due punti, detti nel test: J6, per simulare l'equivocazione, e J4a,
per mettere alla prova il solo guard con una sfida dalla firma falsa. Linux,
fork per i processi veri.

Mappa: J1 D1 · J2 D2 · J3 D3 · J4 D4 · J5 D5 · J6 D6 · J7 D7 · J8 D8.
J2e, J7c e J9 descrivono la semantica dichiarata (rollback transitorio,
attesa che non si chiude, rilettura dopo la scadenza): non sono criteri.
J10 e' S7 sul nuovo percorso.
"""
import json
import multiprocessing as mp
import os
import unittest
from unittest.mock import patch

from c09 import (C09, Custody, WitnessC09a, FREE, HELD, PROOF, Blocked, tx, r,
                 canonical, digest, append_entry, check_challenge, signed_message,
                 TTL_SECONDS, DECLARATION)
from witness import sign, public_hex
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import test_witness as tw

CID = 'lab-c09'
Rifiutata = r.ReceiptError          # Blocked ne e' una sottoclasse


class D(unittest.TestCase):
    envelope = tw.WitnessChecks.envelope

    def setUp(self):
        tw.WitnessChecks.setUp(self)
        self.guard = self.root / 'guard.db'
        self.cp = self.root / 'custody.db'
        self.ck = Ed25519PrivateKey.generate()
        self.c = self.custodia(self.cp)
        self.c.initialize()
        self.g = self.apri()

    # -- aiuti -------------------------------------------------------------------
    def custodia(self, path, key=None, cid=CID):
        return Custody(path, custody_id=cid, journal=self.jid,
                       witness_key=self.w.public_key, signing_key=key or self.ck)

    def dichiarante(self, cid=CID):
        return WitnessC09a(self.wp, journal_id=self.jid, trusted=self.trust, key=self.key,
                           custody_id=cid, custody_public_key=self.c.public_key)

    def apri(self, guard=None, custody=None):
        return C09(self.dichiarante(), guard or self.guard, custody or self.c,
                   custody_id=CID, custody_public_key=self.c.public_key)

    def ultima(self):
        w = self.dichiarante()
        with w._transaction() as db:
            return w._history(db)[1][-1]

    def passo_onesto(self):
        prima = self.ultima()
        self.g.admit(self.j, self.envelope(), now=tw.NOW)
        return self.g.advance(self.jp, expected=prima)

    def rollback(self, passi=1):
        """Rollback vero: copia del file del testimone, passi onesti, poi la copia torna al suo posto."""
        copia = self.wp.read_bytes()
        ancore = [self.passo_onesto() for _ in range(passi)]
        self.wp.write_bytes(copia)
        return ancore

    def sfida_e_dichiarazione(self, peer, custody=None, cid=CID):
        sfida = (custody or self.c).issue_challenge(peer)
        return {'challenge': sfida, 'declaration': self.dichiarante(cid).declare_latest(sfida, peer)}

    def righe(self, path=None):
        with tx(path or self.cp) as d:
            return d.execute('SELECT n,id FROM proofs ORDER BY n').fetchall()

    def sfide_aperte(self):
        with tx(self.cp) as d:
            return d.execute('SELECT COUNT(*) FROM challenges').fetchone()[0]

    def voci(self):
        with tx(self.cp) as d:
            return [json.loads(x[0]) for x in d.execute('SELECT entry FROM proofs ORDER BY n')]

    def inietta(self, proof, evidence):
        """Scrittura diretta nel file della custodia, senza passare da deposit()."""
        with tx(self.cp) as db:
            prima = [json.loads(x[0]) for x in db.execute('SELECT entry FROM proofs ORDER BY n')]
            e = append_entry(prima, proof, evidence)
            db.execute('INSERT INTO proofs VALUES (?,?,?)', (e['n'], digest(proof), canonical(e).decode()))

    def svuota(self):
        with tx(self.cp) as db:
            db.execute('DELETE FROM proofs')

    def rifiuta(self, g, motivo):
        n = self.j.audit()['count']
        with self.assertRaisesRegex(Blocked, motivo):
            g.admit(self.j, self.envelope(), now=tw.NOW)
        self.assertEqual(self.j.audit()['count'], n)

    # -- D1 ----------------------------------------------------------------------
    def test_J1_D1_coppie_coerenti_senza_o_con_dichiarazione_non_indietro(self):
        a1 = self.passo_onesto()
        a2 = self.passo_onesto()
        for p in ({'retained': self.initial, 'peer': a1}, {'retained': a1, 'peer': a2},
                  {'retained': self.initial, 'peer': a2}):
            nome = f"{p['retained']['checkpoint']['count']}->{p['peer']['checkpoint']['count']}"
            with self.subTest(coppia=nome, dichiarazione='nessuna'), self.assertRaises(Rifiutata):
                self.c.deposit(p)
            ev = self.sfida_e_dichiarazione(p['peer'])          # vera e fresca: "ultima = a2"
            self.assertEqual(ev['declaration']['body']['latest'], a2)
            with self.subTest(coppia=nome, dichiarazione='vera, non indietro'), self.assertRaises(Rifiutata):
                self.c.deposit(p, ev)
        self.assertEqual(self.righe(), [])
        for x in (self.initial, a1, a2):
            self.assertEqual(self.g.observe_peer(x), FREE)
        self.assertEqual(self.apri(self.root / 'nuovo.db').status(), FREE)
        self.assertEqual(self.righe(), [])

    def test_J1b_D1_coppia_coerente_scritta_nel_file_non_diventa_prova(self):
        a1 = self.passo_onesto()
        ev = self.sfida_e_dichiarazione(a1)                     # vera, dice "ultima = a1"
        for i, evidence in enumerate((None, ev)):
            with self.subTest(dichiarazione=evidence is not None):
                self.inietta({'retained': self.initial, 'peer': a1}, evidence)
                g = self.apri(self.root / f'mai-visto-{i}.db')
                self.assertNotEqual(g.status(), PROOF)
                self.assertEqual(g.status(), HELD)
                self.rifiuta(g, HELD)
                self.svuota()
        self.assertEqual(self.apri().status(), FREE)

    # -- D2 ----------------------------------------------------------------------
    def test_J2a_D2_rollback_di_un_passo(self):
        (a1,) = self.rollback(1)
        self.assertEqual(self.ultima(), self.initial)
        self.assertEqual(self.g.observe_peer(a1), PROOF)
        self.assertEqual(len(self.righe()), 1)
        g = self.apri(self.root / 'mai-visto.db')
        self.assertEqual(g.status(), PROOF)
        self.rifiuta(g, PROOF)
        with self.assertRaisesRegex(Blocked, PROOF):
            g.advance(self.jp, expected=self.initial)

    def test_J2b_D2_rollback_di_due_passi(self):
        a1, a2 = self.rollback(2)
        self.assertEqual(self.g.observe_peer(a2), PROOF)
        self.assertEqual(self.g.observe_peer(a1), PROOF)
        self.assertEqual(len(self.righe()), 2)

    def test_J2c_D2_rollback_a_meta_strada(self):
        a1 = self.passo_onesto()
        copia = self.wp.read_bytes()
        a2 = self.passo_onesto()
        self.wp.write_bytes(copia)                              # torna a count 1
        self.assertEqual(self.g.observe_peer(a1), FREE)         # a1 lo conosce ancora
        self.assertEqual(self.g.observe_peer(a2), PROOF)
        self.assertEqual(self.voci()[0]['proof']['retained'], a1)

    def test_J2d_D2_processo_che_muore_in_quattro_punti(self):
        (a1,) = self.rollback(1)
        ctx = mp.get_context('fork')

        def figlio(fase):
            g = self.apri()
            if fase == 'dopo-stage':
                g.stage_peer(a1)
                os._exit(71)
            if fase == 'dentro-deposito':                       # nonce gia' cancellato, voce non ancora scritta
                def muori(*a, **k):
                    os._exit(74)
                patch('c09.append_entry', side_effect=muori).start()
            else:
                vero = self.c.deposit

                def muori(proof, evidence=None):
                    if fase == 'dopo-deposito':
                        vero(proof, evidence)
                    os._exit(72 if fase == 'prima-deposito' else 73)
                self.c.deposit = muori
            g.sync()
            os._exit(0)

        attesi = {'dopo-stage': (71, HELD, 0), 'prima-deposito': (72, HELD, 0),
                  'dentro-deposito': (74, HELD, 0), 'dopo-deposito': (73, PROOF, 1)}
        for fase in ('dopo-stage', 'prima-deposito', 'dentro-deposito', 'dopo-deposito'):
            aperte = self.sfide_aperte()
            p = ctx.Process(target=figlio, args=(fase,))
            p.start()
            p.join(20)
            if p.is_alive():
                p.kill()
                p.join()
                self.fail('figlio bloccato')
            codice, stato, n = attesi[fase]
            self.assertEqual(p.exitcode, codice, fase)
            self.assertEqual(self.apri().status(), stato, fase)
            self.assertEqual(len(self.righe()), n, fase)
            if fase == 'dentro-deposito':                       # la transazione morta non ha consumato la sfida
                self.assertEqual(self.sfide_aperte(), aperte + 1)
        self.assertEqual(self.apri().sync(), PROOF)
        self.assertEqual(len(self.righe()), 1)
        with tx(self.guard) as db:
            self.assertEqual(db.execute('SELECT replicated FROM outbox').fetchall(), [(1,)])

    def test_J2e_semantica_rollback_transitorio_vale_finche_la_sfida_e_aperta(self):
        copia = self.wp.read_bytes()
        a1 = self.passo_onesto()
        attuale = self.wp.read_bytes()
        self.wp.write_bytes(copia)                              # indietro
        ev = self.sfida_e_dichiarazione(a1)                     # vera: "ultima = iniziale"
        self.wp.write_bytes(attuale)                            # il file giusto torna
        p = {'retained': self.initial, 'peer': a1}
        with patch('c09.time.time', return_value=ev['challenge']['body']['until']):
            with self.assertRaisesRegex(Blocked, 'expired'):
                self.c.deposit(p, ev)
        self.assertEqual(self.c.deposit(p, ev), 1)
        self.assertEqual(self.g.status(), PROOF)

    # -- D3 ----------------------------------------------------------------------
    def test_J3a_D3_sfida_scaduta_o_non_ancora_valida(self):
        (a1,) = self.rollback(1)
        p = {'retained': self.initial, 'peer': a1}
        ev = self.sfida_e_dichiarazione(a1)
        b = ev['challenge']['body']
        self.assertEqual(b['until'] - b['issued'], TTL_SECONDS)
        for t in (b['until'], b['until'] + 86400, b['issued'] - 1):
            with self.subTest(secondi=t - b['issued']), patch('c09.time.time', return_value=t):
                with self.assertRaisesRegex(Blocked, 'expired'):
                    self.c.deposit(p, ev)
                with self.assertRaisesRegex(Blocked, 'expired'):
                    self.dichiarante().declare_latest(ev['challenge'], a1)
        self.assertEqual(self.righe(), [])
        with patch('c09.time.time', return_value=b['until'] - 1):
            self.assertEqual(self.c.deposit(p, ev), 1)

    def test_J3b_D3_sfida_gia_usata(self):
        (a1,) = self.rollback(1)
        p = {'retained': self.initial, 'peer': a1}
        ev = self.sfida_e_dichiarazione(a1)
        self.assertEqual(self.c.deposit(p, ev), 1)
        self.assertEqual(self.sfide_aperte(), 0)
        with self.assertRaisesRegex(Blocked, 'consumed'):
            self.c.deposit(p, ev)
        rifatta = self.dichiarante().declare_latest(ev['challenge'], a1)
        with self.assertRaisesRegex(Blocked, 'consumed'):
            self.c.deposit(p, {'challenge': ev['challenge'], 'declaration': rifatta})
        self.assertEqual(len(self.righe()), 1)

    def test_J3c_D3_sfida_legata_a_un_altro_peer(self):
        (a1,) = self.rollback(1)
        sfida = self.c.issue_challenge(self.initial)            # sfida vera, ma su "iniziale"
        d = self.dichiarante().declare_latest(sfida, self.initial)
        with self.assertRaises(Rifiutata):
            self.dichiarante().declare_latest(sfida, a1)
        with self.assertRaises(Rifiutata):
            self.c.deposit({'retained': self.initial, 'peer': a1}, {'challenge': sfida, 'declaration': d})
        self.assertEqual(self.righe(), [])

    def test_J3d_D3_sfida_emessa_da_un_altro_file_di_custodia(self):
        (a1,) = self.rollback(1)
        gemella = self.custodia(self.root / 'gemella.db')      # stessa chiave, stesso id
        gemella.initialize()
        ev = self.sfida_e_dichiarazione(a1, custody=gemella)
        p = {'retained': self.initial, 'peer': a1}
        with self.assertRaisesRegex(Blocked, 'unknown'):
            self.c.deposit(p, ev)
        self.assertEqual(self.righe(), [])
        self.assertEqual(gemella.deposit(p, ev), 1)             # nel file che l'ha emessa vale

    # -- D4 ----------------------------------------------------------------------
    def test_J4a_D4_sfida_firmata_da_unaltra_chiave(self):
        (a1,) = self.rollback(1)
        falsa = self.custodia(self.root / 'falsa.db', key=Ed25519PrivateKey.generate())
        falsa.initialize()
        sfida = falsa.issue_challenge(a1)
        with self.assertRaises(Rifiutata):
            self.dichiarante().declare_latest(sfida, a1)
        buona = self.sfida_e_dichiarazione(a1)
        with self.assertRaises(Rifiutata):
            self.c.deposit({'retained': self.initial, 'peer': a1},
                           {'challenge': sfida, 'declaration': buona['declaration']})
        self.assertEqual(self.righe(), [])
        # corpo giusto (legame, peer, nonce, finestra), firma sbagliata: aggiunto dopo la prima
        # corsa delle mutazioni, in cui "firma della sfida non verificata" restava viva ovunque
        vera = self.c.issue_challenge(a1)
        for nome, falsa_firma in (('rifirmata', signed_message(Ed25519PrivateKey.generate(), vera['body'])),
                                  ('azzerata', {**vera, 'sig': '00' * 64})):
            with self.subTest(firma=nome):
                with self.assertRaises(Rifiutata):
                    self.dichiarante().declare_latest(falsa_firma, a1)
                # al solo guard: dichiarazione fabbricata con la chiave del testimone
                corpo = {'format': DECLARATION, 'challenge': digest(falsa_firma), 'latest': self.initial}
                self.inietta({'retained': self.initial, 'peer': a1},
                             {'challenge': falsa_firma, 'declaration': signed_message(self.key, corpo)})
                self.assertEqual(self.apri(self.root / f'mai-visto-{nome}.db').status(), HELD)
                self.svuota()

    def test_J4b_D4_altra_custodia_o_altro_legame(self):
        (a1,) = self.rollback(1)
        estranea = self.custodia(self.root / 'estranea.db', cid='altra-custodia')
        estranea.initialize()
        sfida = estranea.issue_challenge(a1)
        with self.assertRaises(Rifiutata):
            self.dichiarante().declare_latest(sfida, a1)
        d = self.dichiarante(cid='altra-custodia').declare_latest(sfida, a1)
        with self.assertRaises(Rifiutata):
            self.c.deposit({'retained': self.initial, 'peer': a1}, {'challenge': sfida, 'declaration': d})
        ev = self.sfida_e_dichiarazione(a1)
        legame = self.c.binding
        for i in range(4):
            storto = list(legame)
            storto[i] = '7' * len(legame[i])
            with self.subTest(posizione=i), self.assertRaises(Rifiutata):
                check_challenge(ev['challenge'], a1, tuple(storto))
        self.assertEqual(self.righe(), [])

    def test_J4c_D4_dichiarazione_firmata_da_unaltra_chiave(self):
        a1 = self.passo_onesto()                                # testimone onesto, nessun rollback
        sfida = self.c.issue_challenge(a1)
        corpo = {'format': DECLARATION, 'challenge': digest(sfida), 'latest': self.initial}
        for nome, chiave in (('estranea', Ed25519PrivateKey.generate()), ('custodia', self.ck)):
            with self.subTest(chiave=nome), self.assertRaises(Rifiutata):
                self.c.deposit({'retained': self.initial, 'peer': a1},
                               {'challenge': sfida, 'declaration': signed_message(chiave, corpo)})
        self.assertEqual(self.righe(), [])
        self.assertEqual(self.g.status(), FREE)

    def test_J4d_D4_ruoli_con_la_stessa_chiave(self):
        with self.assertRaises(Blocked):
            WitnessC09a(self.wp, journal_id=self.jid, trusted=self.trust, key=self.key,
                        custody_id=CID, custody_public_key=self.w.public_key)
        with self.assertRaises(Blocked):
            self.custodia(self.root / 'x.db', key=self.key)

    # -- D5 ----------------------------------------------------------------------
    def test_J5_D5_dichiarazione_firmata_prima_che_il_peer_fosse_presentato(self):
        # Testimone a count 0: con le sole API pubbliche si ottiene una dichiarazione
        # vera "ultima = iniziale" (sfida A sul peer "iniziale"), prima che a1 esista.
        sfida_a = self.c.issue_challenge(self.initial)
        d_a = self.dichiarante().declare_latest(sfida_a, self.initial)
        self.assertEqual(d_a['body']['latest'], self.initial)
        a1 = self.passo_onesto()                                # poi il testimone avanza, onesto
        sfida_b = self.c.issue_challenge(a1)                    # presentazione vera di a1
        p = {'retained': self.initial, 'peer': a1}
        for nome, ev in (('dichiarazione vecchia, sfida nuova', {'challenge': sfida_b, 'declaration': d_a}),
                         ('coppia vecchia, ancora nella finestra', {'challenge': sfida_a, 'declaration': d_a})):
            with self.subTest(nome), self.assertRaises(Rifiutata):
                self.c.deposit(p, ev)
        self.assertEqual(self.righe(), [])
        self.assertEqual(self.g.observe_peer(a1), FREE)
        self.assertEqual(self.apri(self.root / 'nuovo.db').status(), FREE)

    # -- D6 ----------------------------------------------------------------------
    def test_J6_D6_conflitto_alla_stessa_altezza_senza_dichiarazione(self):
        a1 = self.passo_onesto()
        doppia = sign(self.key, {**a1['checkpoint'], 'head': 'e' * 64})   # equivocazione simulata
        with patch.object(WitnessC09a, 'declare_latest', side_effect=AssertionError('non deve servire')):
            self.assertEqual(self.g.observe_peer(doppia), PROOF)
        (voce,) = self.voci()
        self.assertIsNone(voce['evidence'])
        self.assertEqual(self.c.deposit({'retained': a1, 'peer': doppia}), 1)
        self.assertEqual(self.apri(self.root / 'nuovo.db').status(), PROOF)

    # -- D7 ----------------------------------------------------------------------
    def test_J7a_D7_testimone_che_non_firma_resta_hold(self):
        (a1,) = self.rollback(1)
        for guasto in (TimeoutError('lento'), Blocked('ruolo non disponibile'), OSError('disco')):
            with self.subTest(guasto=repr(guasto)), \
                 patch.object(WitnessC09a, 'declare_latest', side_effect=guasto):
                self.assertEqual(self.g.observe_peer(a1), HELD)
                self.assertEqual(self.g.status(), HELD)
                g = self.apri()                                 # riavvio
                self.assertEqual(g.status(), HELD)
                self.rifiuta(g, HELD)
                with self.assertRaisesRegex(Blocked, HELD):
                    g.advance(self.jp, expected=self.initial)
                with self.assertRaisesRegex(Blocked, HELD):
                    g.recover(self.jp, signed_archive=[self.initial])
        self.assertEqual(self.righe(), [])
        self.assertEqual(self.apri().sync(), PROOF)             # il testimone torna, la prova entra

    def test_J7b_D7_file_del_testimone_illeggibile_o_sparito(self):
        (a1,) = self.rollback(1)
        self.assertTrue(self.g.stage_peer(a1))
        buono = self.wp.read_bytes()
        self.wp.write_bytes(b'questo non e un database')
        self.assertEqual(self.g.sync(), HELD)
        self.assertEqual(self.g.status(), HELD)                 # guard gia' aperto, file sotto rotto
        self.wp.unlink()
        self.assertEqual(self.g.sync(), HELD)
        self.assertEqual(self.g.status(), HELD)
        self.wp.write_bytes(buono)
        self.assertEqual(self.g.sync(), PROOF)

    def test_J7c_semantica_testimone_tornato_in_pari_mentre_la_prova_attendeva(self):
        copia = self.wp.read_bytes()
        a1 = self.passo_onesto()
        attuale = self.wp.read_bytes()
        self.wp.write_bytes(copia)
        with patch.object(WitnessC09a, 'declare_latest', side_effect=TimeoutError):
            self.assertEqual(self.g.observe_peer(a1), HELD)
        self.wp.write_bytes(attuale)
        self.assertEqual(self.g.sync(), HELD)                   # niente dichiarazione "indietro": niente veto
        self.assertEqual(self.righe(), [])
        self.assertEqual(self.apri().status(), HELD)            # ma nemmeno LIBERO

    def test_J7d_D7_testimone_che_firma_con_la_chiave_sbagliata(self):
        (a1,) = self.rollback(1)
        vera = WitnessC09a.declare_latest

        def storta(self_w, sfida, peer):
            d = vera(self_w, sfida, peer)
            return signed_message(Ed25519PrivateKey.generate(), d['body'])
        with patch.object(WitnessC09a, 'declare_latest', storta):
            self.assertEqual(self.g.observe_peer(a1), HELD)
            self.assertEqual(self.apri().status(), HELD)
        self.assertEqual(self.righe(), [])

    # -- D8 ----------------------------------------------------------------------
    def test_J8_D8_dichiarazione_tolta_alterata_o_sostituita(self):
        (a1,) = self.rollback(1)
        p = {'retained': self.initial, 'peer': a1}
        ev = self.sfida_e_dichiarazione(a1)
        altra = self.sfida_e_dichiarazione(a1)                  # altra sfida valida, stesso peer
        d, s = ev['declaration'], ev['challenge']
        casi = {
            'tolta': None,
            'vuota': {},
            'solo la sfida': {'challenge': s},
            'firma azzerata': {**ev, 'declaration': {**d, 'sig': '00' * 64}},
            'ultima cambiata': {**ev, 'declaration': {**d, 'body': {**d['body'], 'latest': a1}}},
            'sfida cambiata nel corpo': {**ev, 'declaration': {**d, 'body': {**d['body'], 'challenge': '0' * 64}}},
            'campo in piu': {**ev, 'declaration': {**d, 'body': {**d['body'], 'nota': 'x'}}},
            'formato cambiato': {**ev, 'declaration': {**d, 'body': {**d['body'], 'format': DECLARATION + 'x'}}},
            'nonce cambiato': {**ev, 'challenge': {**s, 'body': {**s['body'], 'nonce': '1' * 64}}},
            'dichiarazione di un altra sfida': {**ev, 'declaration': altra['declaration']},
            'sfida di un altra dichiarazione': {**ev, 'challenge': altra['challenge']},
            'firmata dalla custodia': {**ev, 'declaration': signed_message(self.ck, d['body'])},
        }
        for nome, evidence in casi.items():
            with self.subTest(nome), self.assertRaises(Rifiutata):
                self.c.deposit(p, evidence)
        self.assertEqual(self.righe(), [])
        for nome in ('ultima cambiata', 'firma azzerata', 'tolta'):
            with self.subTest('scritta nel file: ' + nome):
                self.inietta(p, casi[nome])
                self.assertEqual(self.apri(self.root / f'mai-visto-{len(nome)}.db').status(), HELD)
                self.svuota()
        self.assertEqual(self.c.deposit(p, ev), 1)              # nessun tentativo ha consumato la sfida
        self.assertEqual(self.g.status(), PROOF)

    # -- semantica dichiarata e S7 sul nuovo percorso ------------------------------
    def test_J9_semantica_rilettura_dopo_la_scadenza_resta_prova(self):
        (a1,) = self.rollback(1)
        self.assertEqual(self.g.observe_peer(a1), PROOF)
        fine = self.voci()[0]['evidence']['challenge']['body']['until']
        with patch('c09.time.time', return_value=fine + 86400):
            self.assertEqual(self.apri(self.root / 'domani.db').status(), PROOF)

    def test_J10_S7_due_processi_veri_sulla_stessa_prova(self):
        (a1,) = self.rollback(1)
        ctx = mp.get_context('fork')
        for giro in range(8):
            cpath = self.root / f'gara{giro}.db'
            self.custodia(cpath).initialize()
            via, esito = ctx.Event(), ctx.Queue()

            def scrittore(lato, cpath=cpath, giro=giro):
                if not via.wait(8):
                    return
                try:
                    g = self.apri(self.root / f'g{giro}{lato}.db', custody=self.custodia(cpath))
                    esito.put(g.observe_peer(a1))
                except Exception as exc:                        # noqa: BLE001
                    esito.put(repr(exc))
            ps = [ctx.Process(target=scrittore, args=(x,)) for x in 'ab']
            for x in ps:
                x.start()
            via.set()
            stati = [esito.get(timeout=20), esito.get(timeout=20)]
            for x in ps:
                x.join(5)
                if x.is_alive():
                    x.kill()
                    x.join()
            self.assertEqual(stati, [PROOF, PROOF], f'giro {giro}')
            self.assertEqual([n for n, _ in self.righe(cpath)], [1], f'giro {giro}')


if __name__ == '__main__':
    unittest.main()
