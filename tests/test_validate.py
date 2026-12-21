import copy
import json
from pathlib import Path
import tempfile
import unittest
from validate import NAMES, read_result, validate


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.data = {"schema": 1, "processArch": "x86", "nativeArch": "x86",
                     "records": [{"progId": n, "view": 32, "status": "not-found",
                                  "clsid": None, "inproc": None, "local": None} for n in sorted(NAMES)]}

    def test_scoped(self):
        self.assertFalse(validate(self.data)["runtimeQualified"])
        self.assertEqual(validate(self.data)["records"], len(NAMES))

    def test_64_bit_host_views(self):
        self.data.update(nativeArch="x64")
        self.data["records"] += [{**row, "view": 64} for row in self.data["records"]]
        self.assertEqual(validate(self.data)["records"], 2 * len(NAMES))

    def test_missing_and_duplicate(self):
        for rows in (self.data["records"][:-1], self.data["records"] * 2):
            with self.subTest(count=len(rows)), self.assertRaises(ValueError):
                validate({**self.data, "records": rows})

    def test_contradiction(self):
        row = copy.deepcopy(self.data["records"][0])
        row.update(status="server-key-present", clsid="{00000000-0000-0000-C000-000000000046}",
                   inproc=False, local=False)
        self.data["records"][0] = row
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_strict_json_types(self):
        for key, bad in (("schema", True), ("schema", 1.0), ("schema", "1"),
                         ("records", {}), ("processArch", []), ("nativeArch", None)):
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                validate({**self.data, key: bad})
        for key, bad in (("view", 32.0), ("view", "32"), ("view", True),
                         ("progId", []), ("status", {})):
            with self.subTest(key=key, bad=bad), self.assertRaises(ValueError):
                rows = copy.deepcopy(self.data["records"])
                rows[0][key] = bad
                validate({**self.data, "records": rows})

    def test_server_flags(self):
        row = self.data["records"][0]
        row.update(status="server-key-present", clsid="{00000000-0000-0000-C000-000000000046}",
                   inproc=True, local=False)
        self.assertEqual(validate(self.data)["statuses"]["server-key-present"], 1)
        row["inproc"] = 1
        with self.assertRaises(ValueError):
            validate(self.data)

    def test_result_parser(self):
        raw = json.dumps(self.data, separators=(",", ":"))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "probe.log"
            p.write_text("launcher diagnostic\n" + raw + "\n")
            self.assertEqual(read_result(p)["summary"], validate(self.data))
            for bad in (raw.replace('"schema":1,', '"schema":1,"schema":1,', 1),
                        raw.replace('"view":32,', '"view":32,"view":32,', 1),
                        raw.replace('"schema":1,', '"schema":true,', 1),
                        raw + "\n" + raw,
                        raw + "\n" + raw.replace('"schema":1,', '"schema":2,', 1),
                        "launcher diagnostic"):
                p.write_text(bad)
                with self.subTest(result=bad[:100]), self.assertRaises(ValueError):
                    read_result(p)


if __name__ == "__main__":
    unittest.main()
