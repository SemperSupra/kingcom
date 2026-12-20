"""Promote two now-passing upstream BindType expectations in the experiment."""
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text()
old = 'todo_wine ok(pTypeComp_tmp == NULL, "Got pTypeComp_tmp %p\\n", pTypeComp_tmp);'
if text.count(old) != 2:
    raise SystemExit("Unexpected upstream test shape")
path.write_text(text.replace(old, old.removeprefix("todo_wine ")))
