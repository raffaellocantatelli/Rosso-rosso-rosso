"""Rimette i difetti in copie usa-e-getta di c09.py e guarda quale suite cade.

Difetti di ChatGPT: letti come dati da mutation_c09.py (ast.literal_eval, niente exec).
Difetti nuovi: tre, scritti qui. Per ognuno si eseguono le 13 prove di test_c09.py
e le 10 di test_indipendente_c09.py. I2 cade gia' sul candidato intatto: non conta.

Uso: python3 mutazioni_indipendenti.py <cartella di lavoro C09> <mutation_c09.py>
"""
import ast
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

WORK, THEIRS = Path(sys.argv[1]), Path(sys.argv[2])
SRC = (WORK / 'c09.py').read_text()

tree = ast.parse(THEIRS.read_text())
cases = next(ast.literal_eval(n.value) for n in tree.body
             if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', None) == 'CASES')
MUTATIONS = [(f'{crit} {label}', old, new) for crit, label, old, new, _ in cases]
MUTATIONS += [
    ('S3 head_non_confrontata (nuova)',
     'if body["head"] != chain[-1] or count >= len(chain) or chain[count] != known:',
     'if count >= len(chain) or chain[count] != known:'),
    ('S9 recupero_senza_peer_scavalca_C09 (nuova)',
     'return self._perform(lambda:self.witness.recover(journal_path,signed_archive=signed_archive))',
     'return self.witness.recover(journal_path,signed_archive=signed_archive)'),
    ('S4 identita_non_canonica (nuova)',
     '        identity = digest(proof)\n        with tx(self.path) as db:',
     '        identity = hashlib.sha256(json.dumps(proof).encode()).hexdigest()\n        with tx(self.path) as db:'),
]


def run(cwd, module):
    p = subprocess.run([sys.executable, '-m', 'unittest', module], cwd=cwd,
                       capture_output=True, text=True, timeout=600)
    out = p.stdout + p.stderr
    ran = re.search(r'Ran (\d+) test', out)
    return (int(ran.group(1)) if ran else 0), set(re.findall(r'^(?:FAIL|ERROR): (\w+)', out, re.M))


def copy_with(src_text):
    tmp = Path(tempfile.mkdtemp(prefix='c09-mut-'))
    shutil.copytree(WORK, tmp / 'w', ignore=shutil.ignore_patterns('__pycache__'))
    (tmp / 'w' / 'c09.py').write_text(src_text)
    return tmp


base = copy_with(SRC)
_, base_theirs = run(base / 'w', 'test_c09')
_, base_mine = run(base / 'w', 'test_indipendente_c09')
shutil.rmtree(base)
print('candidato intatto - cadono:', sorted(base_theirs) or 'nessuna', '|', sorted(base_mine) or 'nessuna')

rows = []
for name, old, new in MUTATIONS:
    assert SRC.count(old) == 1, name
    tmp = copy_with(SRC.replace(old, new))
    n1, f1 = run(tmp / 'w', 'test_c09')
    n2, f2 = run(tmp / 'w', 'test_indipendente_c09')
    shutil.rmtree(tmp)
    theirs, mine = sorted(f1 - base_theirs), sorted(f2 - base_mine)
    rows.append({'difetto': name, 'test_c09': theirs, 'indipendenti': mine})
    print(f'{name:48} | 13 C09: {"CADE" if theirs else "verde":5} | 10 indip.: {"CADE" if mine else "verde":5} | {mine}')

Path('mutazioni_indipendenti.json').write_text(json.dumps(rows, indent=2, ensure_ascii=False) + '\n')
