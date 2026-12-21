"""Verify the committed queue, optionally compare with a fresh Actions comparison directory."""
from pathlib import Path
from collections import Counter
import json
import re
import sys
from urllib.parse import quote


def read(d):
    summary=json.loads((d/"results.json").read_text())
    rows={}
    counts=Counter()
    for line in (d/"tests.tsv").read_text().splitlines():
        key,module,kind,hint,wine,ros=line.split("\t")
        if not re.fullmatch("[0-9a-f]{64}",key) or key in rows:
            raise ValueError("invalid or duplicate key")
        if kind not in ("todo_wine","todo_wine_if") or (wine,ros)==("-","-"):
            raise ValueError("invalid marker")
        side="both" if "-" not in (wine,ros) else ("wine" if ros=="-" else "reactos")
        counts[side]+=1
        rows[key]=(module,side,kind,hint,wine,ros)
    if counts!=summary["tests"]:
        raise ValueError("test coverage count mismatch")
    modules=Counter(v[0] for v in rows.values())
    if any(modules[m]!=v.get("expected_failure_markers",0) for m,v in summary["modules"].items()):
        raise ValueError("module mismatch")
    return rows


def diff(old,new):
    return {"added":sorted(new.keys()-old.keys()),"missing":sorted(old.keys()-new.keys()),
            "scope_changed":sorted(k for k in old.keys()&new.keys() if old[k][1]!=new[k][1]),
            "location_or_hint_changed":sum(old[k][3:]!=new[k][3:] for k in old.keys()&new.keys())}


if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]/"evidence"/"upstream"
    rows=read(root)
    if sys.argv[1:]==["--queue"]:
        summary=json.loads((root/"results.json").read_text())
        for case in json.loads((root/"queue.json").read_text()):
            row=rows[case["key"]]
            for name,locations in zip(["wine","reactos"],row[4:]):
                src=summary[name]
                case[name]=[]
                if locations!="-":
                    for loc in locations.split(";"):
                        path,lines=loc.rsplit(":",1)
                        for n in lines.split(","):
                            case[name].append(f'https://github.com/{src["repo"]}/blob/{src["rev"]}/{path}#L{n}')
            q=quote(case["query"])
            case["search"]=[
                "https://bugs.winehq.org/buglist.cgi?quicksearch=ALL%20"+q,
                "https://gitlab.winehq.org/wine/wine/-/merge_requests?scope=all&state=all&search="+q,
                "https://jira.reactos.org/issues/?jql=text%20~%20%22"+q+"%22",
                "https://github.com/reactos/reactos/pulls?q=is%3Apr%20"+q]
            print(json.dumps(case,sort_keys=True))
    elif len(sys.argv)>1:
        print(json.dumps(diff(rows,read(Path(sys.argv[1]))),sort_keys=True))
    else:
        print(json.dumps(Counter(v[0] for v in rows.values()),sort_keys=True))
