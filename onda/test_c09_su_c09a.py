"""Le 13 prove del primo C09 (test_c09.py, invariato) rieseguite sul protocollo (a).

Scritto l'08/12/2026 da Claude Opus 5.5 (sessione chat). Non modifica test_c09.py:
lo importa e cambia solo la fixture, in tre punti.

1. Il testimone dato a C09 e' WitnessC09a, che sa firmare la dichiarazione.
2. La custodia della fixture, quando riceve una prova PEER_AHEAD senza
   dichiarazione, se la procura come fa sync(): emette la sfida, la fa firmare
   al testimone, poi deposita. La verifica resta tutta in Custody.deposit.
   Le prove false o estranee di S4 cadono prima, in proof_kind.
3. S5: la funzione che simula la morte del processo accetta il secondo
   argomento (proof, evidence). Il resto del test e' copiato riga per riga.

Le asserzioni sono quelle originali.
"""
import multiprocessing as mp
import os

import test_c09 as originale
from c09 import C09, Custody, WitnessC09a, HELD, PROOF, proof_kind, tx
from witness import public_hex


class CustodiaFixture(Custody):
    dichiarante = None

    def deposit(self, proof, evidence=None):
        if evidence is None and self.dichiarante is not None:
            try:
                tipo = proof_kind(proof, self.journal, self.witness_key)
            except Exception:
                tipo = None
            if tipo == 'PEER_AHEAD':
                sfida = self.issue_challenge(proof['peer'])
                evidence = {'challenge': sfida,
                            'declaration': self.dichiarante().declare_latest(sfida, proof['peer'])}
        return super().deposit(proof, evidence)


class Checks(originale.Checks):
    def nuovo_testimone(self):
        return WitnessC09a(self.wp, journal_id=self.jid, trusted=self.trust, key=self.key,
                           custody_id='lab-c09', custody_public_key=public_hex(self.ck))

    def store(self, path, *, key=None, custody_id='lab-c09'):
        c = CustodiaFixture(path, custody_id=custody_id, journal=self.jid,
                            witness_key=self.w.public_key, signing_key=key or self.ck)
        c.dichiarante = self.nuovo_testimone
        return c

    def open(self, custody=None, key=None):
        return C09(self.nuovo_testimone(), self.guard, custody or self.c, custody_id='lab-c09',
                   custody_public_key=key or self.c.public_key)

    def test_S5_real_exit_before_replica_and_after_replica_before_ack(self):
        ctx=mp.get_context('fork')
        def run_crash(before):
            g=self.open()
            if before:
                g.stage_peer(self.conflict())
                os._exit(73)
            original=self.c.deposit
            def stop(proof, evidence=None):          # unico cambio: il secondo argomento
                original(proof, evidence)
                os._exit(74)
            self.c.deposit=stop
            g.sync()
        for before in (True,False):
            p=ctx.Process(target=run_crash,args=(before,));p.start();p.join(15)
            if p.is_alive():p.kill();p.join();self.fail('child timeout')
            self.assertEqual(p.exitcode,73 if before else 74)
            self.rejects_admission(self.open(),HELD if before else PROOF)
            self.assertEqual(len(self.rows()),0 if before else 1)
        self.assertEqual(self.open().sync(),PROOF)
        self.assertEqual(self.open().sync(),PROOF)
        self.assertEqual([x[0] for x in self.rows()],[1])
        with tx(self.guard) as db:
            self.assertEqual(db.execute('SELECT replicated FROM outbox').fetchall(),[(1,)])
