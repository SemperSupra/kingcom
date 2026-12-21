"""Join matching marker lines, never infer the number of defects."""
from collections import Counter, defaultdict
from pathlib import Path
import hashlib
import json
import sys
from census import REPOS


def load(root, name):
    d = root/name
    meta = json.loads((d/"summary.json").read_text())
    if meta["repo"] != REPOS[name] or meta["name"]!=name or meta["schema"]!=1:
        raise ValueError("unexpected source")
    if hashlib.sha256((d/"rows.jsonl").read_bytes()).hexdigest()!=meta["sha256"]:
        raise ValueError("receipt digest mismatch")
    rows = defaultdict(list)
    totals,focus = Counter(),Counter()
    for line in (d/"rows.jsonl").read_text().splitlines():
        r = json.loads(line)
        totals[r["marker"]] += 1
        if not r["module"]:
            continue
        focus[r["marker"]] += 1
        rows[r["key"]].append(r)
    if totals != meta["tree"] or focus != meta["focus"]:
        raise ValueError("incomplete inventory")
    return meta,rows


def compare(root, target):
    wm,w = load(root,"wine")
    rm,r = load(root,"reactos")
    rows = []
    controls = []
    bymodule = defaultdict(Counter)
    for k in sorted(w.keys()|r.keys()):
        row = (w.get(k) or r[k])[0]
        scope = "both" if k in w and k in r else ("wine" if k in w else "reactos")
        module = row["module"]
        marker = row["marker"]
        bymodule[module][scope] += 1
        if row["role"]=="test" and marker in ("todo_wine","todo_wine_if"):
            bymodule[module]["expected_failure_markers"] += 1
        item = dict(key=k,module=module,group=row["group"],marker=marker,role=row["role"],
                    scope=scope,hint=row["hint"],status="untriaged",
                    wine=[[a["path"],a["line"]] for a in w.get(k,[])],
                    reactos=[[a["path"],a["line"]] for a in r.get(k,[])])
        rows.append(item)
        if k=="332352ce38f09840d3f0075bc965f9c66fe9084b43dc980a156197fa4ab60665" and scope=="both":
            for name in ("wine","reactos"):
                if len({n for p,n in item[name] if p.endswith("/typelib.c")})==2:
                    controls.append(name)
    if set(controls)!={"wine","reactos"}:
        raise ValueError("pinned BindType controls changed, review before updating")
    target.mkdir(exist_ok=True,parents=True)
    (target/"inventory.jsonl").write_text("".join(json.dumps(a,sort_keys=True)+"\n" for a in rows))
    out = dict(schema=1,wine=wm,reactos=rm,unique=len(rows),modules=bymodule,
               scope=Counter(a["scope"] for a in rows),
               tests=Counter(a["scope"] for a in rows if a["role"]=="test" and a["marker"].startswith("todo_wine")))
    (target/"results.json").write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    print("RESULT="+json.dumps(out,sort_keys=True))
    index = []
    for row in rows:
        if row["role"]!="test" or not row["marker"].startswith("todo_wine"):
            continue
        def places(name):
            paths = defaultdict(list)
            for path,line in row[name]:
                paths[path].append(str(line))
            return ";".join(p+":"+ ",".join(ns) for p,ns in paths.items()) or "-"
        record = [row[k] for k in ("key","module","marker","hint")]+[places("wine"),places("reactos")]
        index.append("\t".join(record))
        print("INDEX="+json.dumps(record,separators=(",",":")))
    (target/"tests.tsv").write_text("\n".join(index)+"\n")
    for module in ("oleaut32","ole32","combase","scrrun","msxml3","mapi32"):
        choices = [x for x in rows if x["module"]==module and x["scope"]=="both" and x["role"]=="test"
                   and x["marker"].startswith("todo_wine")]
        for x in sorted(choices,key=lambda a:(not a["hint"].startswith(("I","Co","Stg","Safe","Var")),a["wine"][0]))[:6]:
            print("REVIEW="+json.dumps([module,x["hint"],x["wine"][0],x["reactos"][0]]))


if __name__=="__main__":
    compare(Path(sys.argv[1]),Path(sys.argv[2]))
