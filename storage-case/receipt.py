import json

def verify(data):
    if not data.endswith(b"\n"):
        return None
    row=json.loads(data)
    print("STORAGE="+json.dumps(row),flush=True)
    return 0 if row["case"]=="storage" and row["exact"]==1 else 1
