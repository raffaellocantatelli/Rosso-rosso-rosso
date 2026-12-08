#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pesi di decisione del progetto — R3_INFINITY_ADAPTIVE 2.2, eseguito.

Origine protetta: Claudio Terzi [CT-LGAI-001].

    python pesi_progetto.py --stato
    python pesi_progetto.py --registra --dimensione verification \\
        --prova "python -m pytest tests/test_x.py -q" --prima <ref-git> \\
        --nota "..."

Un errore sposta i pesi solo se e' VERIFICATO: lo strumento esegue la prova
due volte, una sul codice di riferimento (--prima: deve CADERE) e una su
HEAD (deve PASSARE). Chi dichiara l'errore non decide se e' un errore
(CLAUDE.md §7-bis: un test va provato rimettendo il difetto).

I pesi non sono uno stato scritto a mano: sono la riproduzione del registro
append-only `output/pesi_log.jsonl` a partire dal baseline. La stessa
evidenza non vale due volte, altrimenti un errore solo spingerebbe i pesi
all'infinito: l'eco di CLAUDE.md §4.

Governano la priorita' delle decisioni di progetto. Non toccano
autorizzazioni, CLAUDE.md o integrita'.
"""
import argparse
import hashlib
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

RADICE = os.path.dirname(os.path.abspath(__file__))
PROTOCOLLO = os.path.join(RADICE, "memoria", "PROTOCOLLO_ADATTIVO_R3.json")
LOG = os.path.join(RADICE, "output", "pesi_log.jsonl")

ATTUALE, BASE, TARGET = 0.90, 0.05, 0.05


def baseline(percorso=PROTOCOLLO):
    with open(percorso, "r", encoding="utf-8") as f:
        pesi = json.load(f)["weights"]
    assert sum(pesi.values()) == 100, "il baseline deve sommare 100"
    return pesi


def aggiorna(correnti, base, dimensione):
    """Un passo della formula, con error_target one-hot e normalizzazione a 100."""
    if dimensione not in base:
        raise ValueError(f"dimensione sconosciuta: {dimensione}")
    nuovi = {}
    for k in base:
        target = 100.0 if k == dimensione else 0.0
        nuovi[k] = ATTUALE * correnti[k] + BASE * base[k] + TARGET * target
    tot = sum(nuovi.values())
    return {k: v * 100.0 / tot for k, v in nuovi.items()}


def voci(percorso=LOG):
    if not os.path.exists(percorso):
        return []
    out = []
    with open(percorso, "r", encoding="utf-8") as f:
        for riga in f:
            try:
                out.append(json.loads(riga))
            except json.JSONDecodeError:
                continue  # una riga corrotta non cancella le altre
    return out


def pesi_correnti(percorso_log=LOG, percorso_prot=PROTOCOLLO):
    base = baseline(percorso_prot)
    pesi = {k: float(v) for k, v in base.items()}
    for v in voci(percorso_log):
        pesi = aggiorna(pesi, base, v["dimensione"])
    return pesi


def _esegui(cmd, cwd):
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=900)
    return r.returncode


def _rev(rif, cwd):
    r = subprocess.run(["git", "rev-parse", "--verify", rif + "^{commit}"],
                       cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"riferimento git non valido: {rif}")
    return r.stdout.strip()


def verifica_errore(prova, prima, cwd=RADICE, portare=()):
    """Esegue la prova sul riferimento (deve cadere) e su HEAD (deve passare).

    `portare`: file (relativi) copiati da HEAD nel checkout del riferimento prima
    di eseguire: serve quando la prova nasce insieme alla correzione. Senza,
    una prova che non esiste ancora «cade» per il motivo sbagliato.
    Ritorna (esito, dettaglio, commit_prima, commit_dopo)."""
    c_prima, c_dopo = _rev(prima, cwd), _rev("HEAD", cwd)
    if c_prima == c_dopo:
        return False, "il riferimento coincide con HEAD: nessuna correzione da provare", c_prima, c_dopo
    tmp = tempfile.mkdtemp(prefix="pesi_wt_")
    wt = os.path.join(tmp, "wt")
    subprocess.run(["git", "worktree", "add", "--detach", wt, c_prima],
                   cwd=cwd, check=True, capture_output=True)
    try:
        for rel in portare:
            dst = os.path.join(wt, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(cwd, rel), dst)
        assenti = [t for t in shlex.split(prova)
                   if t.endswith((".py", ".sh", ".js")) and os.path.isfile(os.path.join(cwd, t))
                   and not os.path.exists(os.path.join(wt, t))]
        if assenti:
            return (False, "la prova usa file che nel riferimento non esistono (%s): "
                    "senza --porta «cadrebbe» per il motivo sbagliato" % ", ".join(assenti),
                    c_prima, c_dopo)
        rc_prima = _esegui(prova, wt)
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", wt], cwd=cwd, capture_output=True)
    if rc_prima == 0:
        return False, "la prova PASSA anche prima della correzione: non prova quell'errore", c_prima, c_dopo
    rc_dopo = _esegui(prova, cwd)
    if rc_dopo != 0:
        return False, "la prova NON passa su HEAD: la correzione non c'e' ancora", c_prima, c_dopo
    return True, "cade prima, passa dopo", c_prima, c_dopo


def registra(dimensione, prova, prima, nota="", cwd=RADICE, percorso_log=LOG,
             percorso_prot=PROTOCOLLO, portare=()):
    base = baseline(percorso_prot)
    if dimensione not in base:
        raise SystemExit(f"dimensione sconosciuta: {dimensione}")
    ok, dettaglio, c_prima, c_dopo = verifica_errore(prova, prima, cwd, portare)
    evidenza = hashlib.sha256(f"{prova}|{c_prima}|{dimensione}".encode()).hexdigest()
    if ok and any(v.get("evidenza") == evidenza for v in voci(percorso_log)):
        ok, dettaglio = False, "evidenza gia' registrata: non vale due volte"
    if not ok:
        return {"registrato": False, "motivo": dettaglio}
    pesi = pesi_correnti(percorso_log, percorso_prot)
    voce = {
        "ts": datetime.now(timezone.utc).isoformat(), "dimensione": dimensione,
        "prova": prova, "commit_prima": c_prima, "commit_dopo": c_dopo,
        "evidenza": evidenza, "nota": nota, "portati": list(portare),
        "pesi_prima": {k: round(v, 4) for k, v in pesi.items()},
    }
    voce["pesi_dopo"] = {k: round(v, 4) for k, v in aggiorna(pesi, base, dimensione).items()}
    os.makedirs(os.path.dirname(percorso_log), exist_ok=True)
    with open(percorso_log, "a", encoding="utf-8") as f:
        f.write(json.dumps(voce, ensure_ascii=False) + "\n")
    return {"registrato": True, "voce": voce}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--stato", action="store_true")
    p.add_argument("--registra", action="store_true")
    p.add_argument("--dimensione")
    p.add_argument("--prova")
    p.add_argument("--prima", help="riferimento git sul quale la prova deve cadere")
    p.add_argument("--porta", nargs="*", default=[],
                   help="file da HEAD copiati nel riferimento (la prova nata con la correzione)")
    p.add_argument("--nota", default="")
    a = p.parse_args(argv)
    if a.registra:
        if not (a.dimensione and a.prova and a.prima):
            p.error("--registra richiede --dimensione, --prova, --prima")
        r = registra(a.dimensione, a.prova, a.prima, a.nota, portare=a.porta)
        print("REGISTRATO" if r["registrato"] else f"RIFIUTATO: {r['motivo']}")
        return 0 if r["registrato"] else 1
    base, pesi = baseline(), pesi_correnti()
    n = len(voci())
    print(f"errori verificati registrati: {n}")
    for k in base:
        print(f"  {k:<26} baseline {base[k]:>5.1f}   attuale {pesi[k]:>6.2f}")
    print(f"  totale {sum(pesi.values()):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
