from pathlib import Path
from unittest import TestCase, main
from tempfile import TemporaryDirectory
from contextlib import redirect_stdout
import hashlib, io, json
from census import hits, REPOS
from compare import compare

class Census(TestCase):
    def test_tokens(self):
        data = b"todo_wine_if (a) todo_wine_if(b)\nbroken (x)\nwin_skip(\"x\");\nFIXME stub E_NOTIMPL\ntodo_wine ok(x);\nnot_todo_wine\n"
        rows=list(hits("dlls/ole32/tests/file.c",data))
        self.assertEqual(len(rows),7)
        self.assertEqual(len({r["marker"] for r in rows}),7)
        self.assertTrue(all(r["role"]=="test" for r in rows))

    def test_matching(self):
        def key(p,v):
            return next(hits(p,v))["key"]
        a=key("dlls/ole32/tests/t.c",b"todo_wine\n ok(x);")
        self.assertEqual(a,key("modules/rostests/winetests/ole32/t.c",b" todo_wine  ok(x);"))
        for path in ["dlls/ole32/t.c","dlls/oleaut32/tests/t.c","dlls/ole32/tests/u.c"]:
            self.assertNotEqual(a,key(path,b"todo_wine ok(x);"))

    def test_pair(self):
        with TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            root=Path(d)
            for name,repo in REPOS.items():
                p=root/name
                p.mkdir()
                data=br'todo_wine ok(pTypeComp_tmp == NULL, "Got pTypeComp_tmp %p\n", pTypeComp_tmp);'
                rows=list(hits("dlls/oleaut32/tests/typelib.c",data+b"\n"+data))
                raw="".join(json.dumps(r)+"\n" for r in rows)
                (p/"rows.jsonl").write_text(raw)
                meta=dict(name=name,repo=repo,schema=1,tree={"todo_wine":2},focus={"todo_wine":2},
                          sha256=hashlib.sha256(raw.encode()).hexdigest())
                (p/"summary.json").write_text(json.dumps(meta))
            compare(root,root/"out")
            self.assertEqual(json.loads((root/"out/results.json").read_text())["scope"],{"both":1})
            (p/"rows.jsonl").write_text("")
            with self.assertRaises(ValueError):
                compare(root,root/"out")

if __name__=="__main__":
    main()
