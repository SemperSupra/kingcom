"""Offline regression controls for the fixed, system-linked guest receipt."""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import check


class GuestTests(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads(Path(__file__).with_name("windows.json").read_text())

    def grade(self, rows, mode="trial", complete=True):
        data = b"".join(json.dumps(row).encode()+b"\n" for row in rows)
        with patch.dict(os.environ, IMAGE=mode), contextlib.redirect_stdout(io.StringIO()):
            return check.verify(data if complete else data[:-1])

    def test_controls(self):
        self.assertEqual(self.grade(self.rows), 0)
        self.assertIsNone(self.grade(self.rows, complete=False))
        self.assertIsNone(self.grade(self.rows[:-1]))
        for mode in ["stock", "base"]:
            with self.assertRaises(ValueError):
                self.grade(self.rows, mode)
        for row in self.rows[3:7]:
            row["typeCompPresent"] = True
        self.rows[9]["extra"] = 1
        for mode in ["stock", "base"]:
            self.assertEqual(self.grade(self.rows, mode), 0)
        with self.assertRaises(ValueError):
            self.grade(self.rows)

    def test_all_fields(self):
        count = 0
        for i, row in enumerate(self.rows):
            for key in row:
                if key=="case" and i==len(self.rows)-1:
                    continue
                changed = copy.deepcopy(self.rows)
                changed[i][key] = None
                with self.subTest(index=i, field=key), self.assertRaises(ValueError):
                    self.grade(changed)
                count += 1
        print("Rejected field mutations", count)

    def test_nested_and_duplicate(self):
        self.rows[2]["events"][4]["scode"]="0x00000000"
        with self.assertRaises(ValueError):
            self.grade(self.rows)
        self.setUp()
        with self.assertRaises(ValueError):
            self.grade(self.rows[:2]+self.rows[1:])
        with self.assertRaises(ValueError):
            self.grade(self.rows[1:])

    def test_strict_receipt_types(self):
        for path, value in [((0, "verified"), True), ((1, "exists"), 1),
                            ((2, "events", 4, "wcode"), False),
                            ((3, "kind"), 1.0), ((10, "rc"), False)]:
            changed = copy.deepcopy(self.rows)
            node = changed
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.grade(changed)

    def test_duplicate_keys(self):
        data = b"".join(json.dumps(row).encode()+b"\n" for row in self.rows)
        for old, new in [(b'"schema": 1', b'"schema": 999, "schema": 1'),
                         (b'"wcode": 0', b'"wcode": 1, "wcode": 0')]:
            changed = data.replace(old, new, 1)
            self.assertNotEqual(data, changed)
            with patch.dict(os.environ, IMAGE="trial"), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(ValueError):
                    check.verify(changed)

if __name__=="__main__":
    unittest.main()
