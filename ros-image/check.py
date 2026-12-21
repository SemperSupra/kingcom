"""Compare exact guest receipts against Windows run 50709898415."""
import json
import os
from pathlib import Path


def verify(data):
    if not data.endswith(b"\n"):
        return None
    rows = [json.loads(line) for line in data.splitlines() if line.strip()]
    if not rows or rows[-1].get("case") != "done":
        return None
    for row in rows:
        print("SYSTEM_RECEIPT="+json.dumps(row), flush=True)
    ref = json.loads(Path(__file__).with_name("windows.json").read_text())
    mode = os.environ["IMAGE"]
    if mode not in ("stock", "base", "trial"):
        raise ValueError(mode)
    if mode != "trial":
        for row in ref[3:7]:
            row["typeCompPresent"] = True
        ref[9]["extra"] = 1
    if rows != ref:
        raise ValueError("unexpected rows: "+str([i for i in range(max(len(rows), len(ref)))
                          if rows[i:i+1] != ref[i:i+1]]))
    return 0
