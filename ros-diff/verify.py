"""Exact Windows x86 reference from run 50702982315, job reference."""
import json

REFERENCE = json.loads('[{"schema":1,"scenario":"stdole2-kinds","name":"GUID","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":1},{"schema":1,"scenario":"stdole2-kinds","name":"OLE_TRISTATE","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":0},{"schema":1,"scenario":"stdole2-kinds","name":"IDispatch","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":3},{"schema":1,"scenario":"stdole2-kinds","name":"OLE_COLOR","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":6},{"schema":1,"scenario":"stdole2-kinds","name":"NoSuchKingComType","bind":"0x00000000","describe":"0x80004005","typeInfoPresent":false,"typeCompPresent":false,"kind":-1}]')
BASE = [dict(r, typeCompPresent=r["typeInfoPresent"]) for r in REFERENCE]


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate receipt key: " + key)
        result[key] = value
    return result


def same_json(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def verify(data):
    if not data.endswith(b"\n"):
        return None
    rows = [json.loads(line, object_pairs_hook=unique_object) for line in data.splitlines() if line.strip()]
    if not rows or rows[-1].get("scenario") != "done":
        return None
    for row in rows:
        print("X86_RECEIPT="+json.dumps(row), flush=True)
    terminal = rows[-1]
    error = terminal.get("error")
    if (set(terminal) != {"schema", "scenario", "exit", "error"}
            or type(terminal.get("schema")) is not int or terminal["schema"] != 1
            or type(terminal.get("exit")) is not int or terminal["exit"] != 0
            or type(error) is not int or not 0 <= error <= 0xffffffff
            or not same_json(rows[:-1], BASE + REFERENCE)):
        raise ValueError("unexpected baseline or candidate output")
    return 0
