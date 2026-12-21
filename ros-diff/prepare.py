from pathlib import Path
src = Path("reactos-boot/run.py").read_text()
a = src.index("                    for line in bounded(result")
b = src.index("                elapsed =", a)
Path("ros-diff/guest.py").write_text(src[:a]+'''                    rows = [json.loads(x) for x in bounded(result,65536).splitlines()
                            if x.startswith(b'{"schema":1,') and x.endswith(b'}')]
                    if rows and rows[-1]["scenario"]=="done":
                        for row in rows:
                            print("X86_RECEIPT="+json.dumps(row),flush=True)
                        expected=json.loads('[{"schema":1,"scenario":"stdole2-kinds","name":"GUID","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":1},{"schema":1,"scenario":"stdole2-kinds","name":"OLE_TRISTATE","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":0},{"schema":1,"scenario":"stdole2-kinds","name":"IDispatch","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":3},{"schema":1,"scenario":"stdole2-kinds","name":"OLE_COLOR","bind":"0x00000000","describe":"0x00000000","typeInfoPresent":true,"typeCompPresent":false,"kind":6},{"schema":1,"scenario":"stdole2-kinds","name":"NoSuchKingComType","bind":"0x00000000","describe":"0x80004005","typeInfoPresent":false,"typeCompPresent":false,"kind":-1}]')
                        base=[dict(r,typeCompPresent=r["typeInfoPresent"]) for r in expected]
                        if rows[-1]["exit"] or rows[:-1]!=base+expected:
                            raise ValueError("baseline or trial disagrees with expected differential")
                        return 0
'''+src[b:])
