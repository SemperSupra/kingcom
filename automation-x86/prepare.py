from pathlib import Path
src = Path("reactos-boot/run.py").read_text()
a = src.index("                    for line in bounded(result")
b = src.index("                elapsed =", a)
Path("automation-x86/guest.py").write_text(src[:a]+'''                    rows = [json.loads(x) for x in bounded(result,65536).splitlines()
                            if x.startswith(b'{"schema":1,') and x.endswith(b'}')]
                    if len(rows) == 2:
                        if [r["scenario"] for r in rows] != ["dictionary-smoke","dictionary-negative"]:
                            raise ValueError("unexpected scenarios")
                        for row in rows:
                            print("X86_RECEIPT="+json.dumps(row),flush=True)
                        return 0
'''+src[b:])
