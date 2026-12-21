import unittest
import json
import copy
from contextlib import redirect_stdout
from io import StringIO
from verify import BASE, REFERENCE, verify

class TestReceipt(unittest.TestCase):
    def check(self,rows,exit_code=0):
        data=b"".join(json.dumps(r).encode()+b"\n" for r in rows+[dict(schema=1,scenario="done",exit=exit_code,error=0)])
        with redirect_stdout(StringIO()):
            self.assertIsNone(verify(data[:-1]))
            return verify(data)

    def test_pair(self):
        self.assertEqual(self.check(BASE+REFERENCE),0)

    def test_reject(self):
        for rows in [BASE*2,REFERENCE*2,REFERENCE+BASE,BASE+REFERENCE[:-1],BASE+REFERENCE*2]:
            with self.assertRaises(ValueError):
                self.check(rows)
        with self.assertRaises(ValueError):
            self.check(BASE+REFERENCE,1)

    def grade(self, rows, terminal=None, duplicate=False):
        if terminal is None:
            terminal = dict(schema=1, scenario="done", exit=0, error=0)
        data = b"".join(json.dumps(r).encode()+b"\n" for r in rows+[terminal])
        if duplicate:
            data = data.replace(b'"schema": 1', b'"schema": 999, "schema": 1', 1)
        with redirect_stdout(StringIO()):
            return verify(data)

    def test_strict_receipt_types_and_duplicate_keys(self):
        rows = BASE + REFERENCE
        self.assertEqual(self.grade(rows), 0)
        for i, key, value in [(0, "typeCompPresent", 1), (5, "kind", True), (5, "schema", 1.0)]:
            changed = copy.deepcopy(rows)
            changed[i][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.grade(changed)
        with self.assertRaises(ValueError):
            self.grade(rows, duplicate=True)

    def test_terminal_contract(self):
        rows = BASE + REFERENCE
        good = dict(schema=1, scenario="done", exit=0, error=0)
        for key in ("schema", "exit", "error"):
            bad = dict(good)
            del bad[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                self.grade(rows, bad)
        for key, value in [("schema", True), ("schema", 2), ("exit", False),
                           ("exit", ""), ("error", False), ("error", -1),
                           ("error", 2**32), ("error", 0.0), ("extra", 1)]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.grade(rows, dict(good, **{key: value}))
        for error in (0, 2**32-1):
            self.assertEqual(self.grade(rows, dict(good, error=error)), 0)

if __name__=="__main__":
    unittest.main()
