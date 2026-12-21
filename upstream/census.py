"""Static marker inventory. No upstream code is imported, built or executed."""
import collections
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

REPOS = {"wine": "wine-mirror/wine", "reactos": "reactos/reactos"}
GROUPS = {
    "automation": "oleaut32 scrrun vbscript jscript",
    "embedding": "ole32 combase olepro32 oleacc olecli32 oledlg",
    "marshalling": "rpcrt4 actxprxy stdole2",
    "documents": "msxml3 msxml4 msxml6 windowscodecs gdiplus",
    "mail": "mapi32 inetcomm wab32",
}
MODULES = {m: group for group, names in GROUPS.items() for m in names.split()}
MARKERS = {
    "todo_wine_if": rb"\btodo_wine_if\b",
    "todo_wine": rb"\btodo_wine\b",
    "broken": rb"\bbroken\s*\(",
    "win_skip": rb"\bwin_skip\s*\(",
    "FIXME": rb"\bFIXME\b",
    "STUB": rb"\b(?:STUB|stub|Stub|UNIMPLEMENTED|UNIMPLEMENTED_ONCE)\b",
    "E_NOTIMPL": rb"\bE_NOTIMPL\b",
}
RX = re.compile(b"|".join(b"(?P<"+k.encode()+b">"+v+b")" for k,v in MARKERS.items()))
EXT = {".c",".h",".cpp",".cxx",".idl",".spec",".inl"}
CALL = re.compile(rb"\b([A-Za-z_]\w*)\s*\(")


def scope(path):
    parts = path.lower().split("/")
    module = next((p for p in parts[:-1] if p in MODULES), "")
    role = "test" if set(parts[:-1]) & {"tests","winetests","apitests","rostests"} else "source"
    return module, role


def hits(path, data):
    module, role = scope(path)
    lines = data.split(b"\n")
    seen = set()
    for pos, line in enumerate(lines):
        for marker in sorted({m.lastgroup for m in RX.finditer(line)}):
            tail = [x.strip() for x in lines[pos:pos+4] if x.strip()]
            context = b" ".join(tail[:2] if line.strip() in (b"todo_wine",b"todo_wine_if") else tail[:1])
            normalized = re.sub(rb"\s+",b" ",context)
            key = b"\0".join([module.encode(),role.encode(),Path(path).name.encode(),
                               marker.encode(),normalized])
            fingerprint = hashlib.sha256(key).hexdigest()
            if (pos,marker) in seen:
                continue
            seen.add((pos,marker))
            nearby = b"\n".join(lines[max(0,pos-6):pos+1])
            calls = [x for x in CALL.findall(nearby) if x not in
                     (b"if",b"ok",b"broken",b"todo_wine_if",b"win_skip",b"FIXME",b"return",b"sizeof")]
            hint = calls[-1].decode() if calls else ""
            yield dict(module=module,group=MODULES.get(module,"outside"),role=role,
                       path=path,line=pos+1,marker=marker,key=fingerprint,hint=hint)


def scan(name, root, rev, out):
    if name not in REPOS or not re.fullmatch("[0-9a-f]{40}",rev):
        raise ValueError("invalid source")
    def git(*args):
        return subprocess.check_output(["git","-C",str(root),*args])
    if git("rev-parse","HEAD").decode().strip()!=rev or git("status","--porcelain","--untracked-files=no"):
        raise ValueError("expected clean pinned checkout")
    counts, focus, modules = (collections.Counter() for _ in range(3))
    files = selected = 0
    out.mkdir(parents=True,exist_ok=True)
    with (out/"rows.jsonl").open("w") as stream:
        for raw in git("ls-files","-z").split(b"\0"):
            if not raw:
                continue
            path = raw.decode()
            p = root/path
            if p.suffix.lower() not in EXT or p.is_symlink() or not p.is_file():
                continue
            files += 1
            module, role = scope(path)
            if module:
                selected += 1
                modules[module] += 1
            data = p.read_bytes()
            if not RX.search(data):
                continue
            for row in hits(path,data):
                counts[row["marker"]] += 1
                if module:
                    focus[row["marker"]] += 1
                stream.write(json.dumps(row,sort_keys=True)+"\n")
    if files==0 or not modules["oleaut32"] or not focus["todo_wine"]:
        raise ValueError("missing Automation controls")
    summary = dict(schema=1,name=name,repo=REPOS[name],rev=rev,files=files,
                   focus_files=selected,modules=modules,tree=counts,focus=focus)
    (out/"summary.json").write_text(json.dumps(summary,sort_keys=True)+"\n")
    print("CENSUS="+json.dumps(summary,sort_keys=True))


if __name__=="__main__":
    scan(sys.argv[1],Path(sys.argv[2]),sys.argv[3],Path(sys.argv[4]))
