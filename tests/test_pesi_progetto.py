"""pesi_progetto: un errore sposta i pesi solo se la prova cade prima e passa dopo.

Origine protetta: Claudio Terzi [CT-LGAI-001]. Le prove usano repository git
veri con due commit: il «difetto» e' un file mancante, la «correzione» il
file che compare. Nessuna di queste prove legge il campo che dichiara l'errore.
"""
import json
import subprocess

import pytest

import pesi_progetto as pp

PROVA = "test -f ok.txt"


def _git(cwd, *a):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "r"
    r.mkdir()
    _git(r, "init", "-q")
    _git(r, "config", "user.email", "t@t")
    _git(r, "config", "user.name", "t")
    (r / "a").write_text("1")
    _git(r, "add", "a")
    _git(r, "commit", "-qm", "difetto")
    return r


def _correggi(r):
    (r / "ok.txt").write_text("x")
    _git(r, "add", "ok.txt")
    _git(r, "commit", "-qm", "correzione")


def _reg(repo, tmp_path, prima="HEAD~1", dim="verification", prova=PROVA):
    return pp.registra(dim, prova, prima, cwd=str(repo),
                       percorso_log=str(tmp_path / "log.jsonl"))


def test_baseline_somma_100_e_la_formula_normalizza():
    base = pp.baseline()
    assert sum(base.values()) == 100
    nuovi = pp.aggiorna({k: float(v) for k, v in base.items()}, base, "verification")
    assert abs(sum(nuovi.values()) - 100) < 1e-9
    assert nuovi["verification"] > base["verification"]
    assert all(nuovi[k] < base[k] for k in base if k != "verification")


def test_errore_vero_cade_prima_passa_dopo_sposta_i_pesi(repo, tmp_path):
    _correggi(repo)
    r = _reg(repo, tmp_path)
    assert r["registrato"], r
    pesi = pp.pesi_correnti(str(tmp_path / "log.jsonl"))
    assert pesi["verification"] > pp.baseline()["verification"]
    assert abs(sum(pesi.values()) - 100) < 1e-9


def test_prova_che_passa_anche_prima_non_vale(repo, tmp_path):
    (repo / "ok.txt").write_text("x")          # c'era gia' al «difetto»
    _git(repo, "add", "ok.txt"); _git(repo, "commit", "-qm", "gia ok")
    (repo / "b").write_text("2"); _git(repo, "add", "b"); _git(repo, "commit", "-qm", "altro")
    r = _reg(repo, tmp_path)
    assert not r["registrato"] and "anche prima" in r["motivo"]
    assert pp.voci(str(tmp_path / "log.jsonl")) == []


def test_correzione_assente_non_vale(repo, tmp_path):
    (repo / "b").write_text("2"); _git(repo, "add", "b"); _git(repo, "commit", "-qm", "altro")
    r = _reg(repo, tmp_path)                    # ok.txt non esiste ne' prima ne' dopo
    assert not r["registrato"] and "NON passa" in r["motivo"]


def test_riferimento_uguale_a_head_non_vale(repo, tmp_path):
    _correggi(repo)
    r = _reg(repo, tmp_path, prima="HEAD")
    assert not r["registrato"]


def test_stessa_evidenza_non_conta_due_volte(repo, tmp_path):
    _correggi(repo)
    assert _reg(repo, tmp_path)["registrato"]
    prima = pp.pesi_correnti(str(tmp_path / "log.jsonl"))
    r = _reg(repo, tmp_path)
    assert not r["registrato"] and "due volte" in r["motivo"]
    assert pp.pesi_correnti(str(tmp_path / "log.jsonl")) == prima


def test_dimensione_sconosciuta_e_rifiutata(repo, tmp_path):
    _correggi(repo)
    with pytest.raises(SystemExit):
        _reg(repo, tmp_path, dim="inventata")


def test_i_pesi_sono_la_riproduzione_del_log_non_uno_stato(repo, tmp_path):
    _correggi(repo)
    _reg(repo, tmp_path)
    log = tmp_path / "log.jsonl"
    p1 = pp.pesi_correnti(str(log))
    log.write_text("")                          # cancellare il log riporta al baseline
    assert pp.pesi_correnti(str(log)) == {k: float(v) for k, v in pp.baseline().items()}
    assert p1 != pp.pesi_correnti(str(log))


def test_riga_corrotta_non_cancella_le_altre(repo, tmp_path):
    _correggi(repo)
    _reg(repo, tmp_path)
    with open(tmp_path / "log.jsonl", "a") as f:
        f.write("{non json\n")
    assert len(pp.voci(str(tmp_path / "log.jsonl"))) == 1


def test_prova_nata_con_la_correzione_va_portata_nel_riferimento(repo, tmp_path):
    (repo / "prova.sh").write_text("test -f ok.txt")
    _correggi(repo)
    _git(repo, "add", "prova.sh"); _git(repo, "commit", "-qm", "prova")
    log = str(tmp_path / "log.jsonl")
    # senza --porta: prova.sh non esiste nel riferimento, cadrebbe per il motivo sbagliato
    senza = pp.registra("verification", "sh prova.sh", "HEAD~2", cwd=str(repo), percorso_log=log)
    # con --porta la stessa prova gira davvero sul codice vecchio
    con = pp.registra("verification", "sh prova.sh", "HEAD~2", cwd=str(repo),
                      percorso_log=log, portare=["prova.sh"])
    assert con["registrato"], con
    assert con["voce"]["portati"] == ["prova.sh"]
    assert not senza["registrato"] and "--porta" in senza["motivo"]
