"""Re-introduce each known defect into a temp copy of dark_pool.py and check that the tests catch it.

Usage: python mutations.py   (exit code 1 if any mutation survives)
"""
import pathlib, shutil, subprocess, sys, tempfile
src = pathlib.Path(__file__).resolve().parent
survivors = 0
M = {
 "M1 market orders rest, priced at 1.0 (v0 bug 1)": [
   ("            if order_type is OrderType.LIMIT:\n                self._books", "            if True:\n                order.price = order.price or Decimal(1)\n                self._books")],
 "M2 partially filled orders skipped (v0 bug 2)": [
   ("            if resting.owner == incoming.owner:", "            if resting.status is Status.PARTIALLY_FILLED:\n                continue\n            if resting.owner == incoming.owner:")],
 "M3 execute at incoming price (v0 pricing)": [
   ("            price = resting.price  #", "            price = incoming.price or resting.price  #")],
 "M4 no self-trade prevention": [
   ("                continue  # self-trade prevention", "                pass  # self-trade prevention")],
 "M5 no price-improvement refund": [
   ("            self.ledger.unlock(buy.owner, quote, reserved - cost)", "            pass")],
 "M6 no time priority": [
   ("key=lambda o: (o.price, o.seq)", "key=lambda o: (o.price, -o.seq)")],
 "M7 no funds check": [
   ("        if self._available[(owner, asset)] < amount:\n            raise", "        if False:\n            raise")],
 "M8 market buy ignores budget": [
   ("                qty = min(qty, affordable)", "                pass")],
}
for name, reps in M.items():
    d = pathlib.Path(tempfile.mkdtemp())
    for f in ("dark_pool.py","commitment.py","test_dark_pool.py"): shutil.copy(src/f, d/f)
    code = (d/"dark_pool.py").read_text()
    for a,b in reps:
        assert code.count(a)==1, (name,a); code = code.replace(a,b)
    (d/"dark_pool.py").write_text(code)
    r = subprocess.run([sys.executable,"-m","pytest","-q","-p","no:cacheprovider","-x","--no-header","test_dark_pool.py"],cwd=d,capture_output=True,text=True)
    failed = [l.split("::")[1].split(" ")[0] for l in r.stdout.splitlines() if l.startswith("FAILED")]
    survivors += r.returncode == 0
    print(("CAUGHT " if r.returncode else "MISSED ")+name, failed)
sys.exit(1 if survivors else 0)
