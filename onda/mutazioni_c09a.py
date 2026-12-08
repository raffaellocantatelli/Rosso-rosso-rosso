"""Rimette i difetti in copie usa-e-getta di c09.py (revisione a) e guarda quale prova cade.

Difetti del primo C09 (ChatGPT): letti come dati da mutation_c09.py (ast.literal_eval,
niente exec). Uno solo non si applica piu' alla lettera perche' il codice di deposit()
e' cambiato: accept_unchecked_evidence, rimesso nella forma equivalente (vedi ADATTATI).
Difetti nuovi: i tre del primo controllo e quindici sul meccanismo (a).

Per ogni mutante si eseguono quattro suite: test_c09a (candidato, 8),
test_c09_su_c09a (13 del primo C09), test_indipendente_c09_su_c09a (le mie 10),
test_indipendente_c09a (le mie 24 nuove). Un mutante e' preso da una suite se fa
cadere almeno una prova che sul candidato intatto passa.

Uso: python3 mutazioni_c09a.py <banco> <mutation_c09.py del primo C09> <uscita.json>
"""
import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BANCO, LORO, USCITA = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
SRC = (BANCO / 'c09.py').read_text()
SUITE = ['test_c09a', 'test_c09_su_c09a', 'test_indipendente_c09_su_c09a', 'test_indipendente_c09a']

tree = ast.parse(LORO.read_text())
casi = next(ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) == 'CASES')
ADATTATI = {
    'accept_unchecked_evidence': ('        kind = proof_kind(proof, self.journal, self.witness_key)\n',
                                  '        kind = None\n'),
}
MUTANTI = []
for crit, label, old, new, _ in casi:
    if SRC.count(old) != 1:
        old, new = ADATTATI[label]
        label += ' (adattato)'
    MUTANTI.append(('primo C09', f'{crit} {label}', old, new))

MUTANTI += [('mio, primo controllo', n, o, w) for n, o, w in [
    ('S3 head_non_confrontata',
     'if body["head"] != chain[-1] or count >= len(chain) or chain[count] != known:',
     'if count >= len(chain) or chain[count] != known:'),
    ('S9 recupero_senza_peer_scavalca_C09',
     'return self._perform(lambda:self.witness.recover(journal_path,signed_archive=signed_archive))',
     'return self.witness.recover(journal_path,signed_archive=signed_archive)'),
    ('S4 identita_non_canonica',
     '        identity = digest(proof)\n        with tx(self.path) as db:',
     '        identity = hashlib.sha256(json.dumps(proof).encode()).hexdigest()\n        with tx(self.path) as db:'),
]]

MUTANTI += [('nuovo, meccanismo (a)', n, o, w) for n, o, w in [
    ('D1/D8 deposito_senza_verifica',
     '        if kind == "PEER_AHEAD":\n            c = check_witness(evidence, proof, self.binding)\n'
     '        elif evidence is not None:\n            raise Blocked("unexpected witness declaration")\n'
     '        identity = digest(proof)\n',
     '        kind = "ACCETTATA"\n        identity = digest(proof)\n'),
    ('D1/D8 rilettura_senza_verifica',
     '            check_witness(entry["evidence"], entry["proof"], binding)\n',
     '            pass\n'),
    ('D1 ultima_non_confrontata',
     ' or digest(d["latest"]) != digest(proof["retained"])', ''),
    ('D2 testimone_dichiara_il_peer_come_ultima',
     '            latest = copy.deepcopy(anchors[-1])', '            latest = copy.deepcopy(peer)'),
    ('D3/D5 sfida_non_legata_al_peer',
     '(CHALLENGE, list(binding), digest(peer))', '(CHALLENGE, list(binding), b["peer"])'),
    ('D3 nonce_non_consumato',
     '                if used.rowcount != 1:\n                    raise Blocked("challenge unknown or already consumed")\n',
     '                pass\n'),
    ('D3 scadenza_ignorata_dalla_custodia',
     '                if not c["issued"] <= now < c["until"]:\n                    raise Blocked("challenge expired")\n',
     '                pass\n'),
    ('D3 scadenza_ignorata_dal_testimone',
     '            if not b["issued"] <= int(time.time()) < b["until"]:\n                raise Blocked("challenge expired")\n',
     '            pass\n'),
    ('D4 legame_della_sfida_ignorato',
     '(b["format"], b["binding"], b["peer"]) != (CHALLENGE, list(binding), digest(peer))',
     '(b["format"], b["peer"]) != (CHALLENGE, digest(peer))'),
    ('D4 firma_della_sfida_non_verificata',
     '    b = checked_message(challenge, binding[3])', '    b = challenge["body"]'),
    ('D4 testimone_firma_qualsiasi_sfida',
     '        b = check_challenge(signed_challenge, peer, binding)', '        b = signed_challenge["body"]'),
    ('D4/D8 firma_della_dichiarazione_non_verificata',
     '    d = checked_message(evidence["declaration"], binding[2])', '    d = evidence["declaration"]["body"]'),
    ('D5 dichiarazione_non_legata_alla_sfida',
     'd["challenge"] != digest(challenge) or ', ''),
    ('D6 conflitto_chiede_dichiarazione',
     '        elif evidence is not None:\n            raise Blocked("unexpected witness declaration")\n'
     '        identity = digest(proof)\n',
     '        elif evidence is None:\n            raise Blocked("missing fresh witness declaration")\n'
     '        identity = digest(proof)\n'),
    ('D7 attesa_abbandonata_se_il_testimone_non_firma',
     '                        declaration = self.witness.declare_latest(challenge, proof["peer"])\n',
     '                        try:\n'
     '                            declaration = self.witness.declare_latest(challenge, proof["peer"])\n'
     '                        except Exception:\n'
     '                            db.execute("DELETE FROM outbox WHERE id=?", (id_,))\n'
     '                            continue\n'),
]]


def esegui(cwd, modulo):
    try:
        p = subprocess.run([sys.executable, '-m', 'unittest', modulo], cwd=cwd,
                           capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        return {'esito': 'TIMEOUT', 'fail': [], 'error': []}
    out = p.stdout + p.stderr
    ran = re.search(r'Ran (\d+) test', out)
    return {'esito': 'OK' if p.returncode == 0 else 'CADUTA', 'eseguite': int(ran.group(1)) if ran else 0,
            'fail': sorted(set(re.findall(r'^FAIL: (\w+)', out, re.M))),
            'error': sorted(set(re.findall(r'^ERROR: (\w+)', out, re.M)))}


def prova(testo):
    tmp = Path(tempfile.mkdtemp(prefix='c09a-mut-'))
    try:
        shutil.copytree(BANCO, tmp / 'w', ignore=shutil.ignore_patterns('__pycache__', '*.json'))
        (tmp / 'w' / 'c09.py').write_text(testo)
        return {s: esegui(tmp / 'w', s) for s in SUITE}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


intatto = prova(SRC)
base = {s: set(v['fail']) | set(v['error']) for s, v in intatto.items()}
print('candidato intatto:', {s: (v['esito'], v.get('eseguite')) for s, v in intatto.items()})

for _, nome, old, _new in MUTANTI:
    assert SRC.count(old) == 1, nome


def uno(m):
    origine, nome, old, new = m
    r = prova(SRC.replace(old, new))
    prese = {s: {'fail': sorted(set(v['fail']) - base[s]), 'error': sorted(set(v['error']) - base[s]),
                 'timeout': v['esito'] == 'TIMEOUT'} for s, v in r.items()}
    return {'origine': origine, 'difetto': nome, 'suite': prese,
            'preso_da_asserzione': {s: bool(v['fail']) for s, v in prese.items()},
            'preso': {s: bool(v['fail'] or v['error'] or v['timeout']) for s, v in prese.items()}}


with ThreadPoolExecutor(max_workers=2) as ex:
    righe = list(ex.map(uno, MUTANTI))

breve = {'test_c09a': 'cand8', 'test_c09_su_c09a': 'C09-13', 'test_indipendente_c09_su_c09a': 'mie10',
         'test_indipendente_c09a': 'nuove24'}
for x in righe:
    celle = ' '.join(f"{breve[s]}:{'CADE' if x['preso_da_asserzione'][s] else ('err' if x['preso'][s] else '-')}"
                     for s in SUITE)
    print(f"{x['difetto'][:58]:58} | {celle}")
USCITA.write_text(json.dumps({'intatto': intatto, 'mutanti': righe}, indent=2, ensure_ascii=False) + '\n')
print('mutanti:', len(righe), '| presi da almeno una asserzione:',
      sum(any(x['preso_da_asserzione'].values()) for x in righe))
