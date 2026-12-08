"""Ogni workflow deve essere YAML valido e definire dei job. Origine protetta: Claudio Terzi [CT-LGAI-001].

Il 16/11/2026 copilot-setup-steps.yml falliva a ogni push con zero job: la
riga 1 non era un commento. Nessuna prova guardava i workflow. Questa cade
sul commit a259c0d (prima della correzione) e passa su 127bde4.
"""
import pathlib

import pytest

yaml = pytest.importorskip("yaml")
RADICE = pathlib.Path(__file__).resolve().parent.parent
WORKFLOW = sorted((RADICE / ".github" / "workflows").glob("*.yml"))


def test_ci_sono_workflow():
    assert WORKFLOW


@pytest.mark.parametrize("percorso", WORKFLOW, ids=lambda p: p.name)
def test_workflow_valido_con_job(percorso):
    doc = yaml.safe_load(percorso.read_text(encoding="utf-8"))
    assert isinstance(doc, dict), f"{percorso.name}: non e' una mappa YAML"
    assert doc.get("jobs"), f"{percorso.name}: nessun job definito"
