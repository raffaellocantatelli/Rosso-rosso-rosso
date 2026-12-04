# Le prove in questa cartella si eseguono dentro le cartelle dei laboratori
# ONDA (accanto a test_candidate.py e anchor_gate.py), non da qui: pytest le
# salta, invece di fallire sugli import che qui non esistono.
collect_ignore_glob = ["test_*.py"]
