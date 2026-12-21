"""Exact Windows x86 reference from run 50702982315, job reference."""
import json

REFERENCE = json.loads('[{"schema":1,"scenario":"stdole2-kinds","name":"GUID","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":1},{"schema":1,"scenario":"stdole2-kinds","name":"OLE_TRISTATE","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":0},{"schema":1,"scenario":"stdole2-kinds","name":"IDispatch","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":3},{"schema":1,"scenario":"stdole2-kinds","name":"OLE_COLOR","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":6},{"schema":1,"scenario":"stdole2-kinds","name":"NoSuchKingComType","bind":"0x00000000","describe":"0x80004005","typeInfoPresent":false,"typeCompPresent":false,"kind":-1}]')
BASE = [dict(r, typeCompPresent=r["typeInfoPresent"]) for r in REFERENCE]


def verify(data):
    if not data.endswith(b"\n"):
        return None
    rows = [json.loads(line) for line in data.splitlines() if line.strip()]
    if not rows or rows[-1].get("scenario") != "done":
        return None
    for row in rows:
        print("X86_RECEIPT="+json.dumps(row), flush=True)
    if rows[-1]["exit"] or rows[:-1] != BASE + REFERENCE:
        raise ValueError("unexpected baseline or candidate output")
    return 0
