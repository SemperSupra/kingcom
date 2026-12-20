import copy
import unittest
from validate import NAMES, validate


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.data = {"schema": 1, "processArch": "x86", "nativeArch": "x86",
                     "records": [{"progId": n, "view": 32, "status": "not-found",
                                  "clsid": None, "inproc": None, "local": None} for n in NAMES]}

    def test_scoped(self):
        self.assertFalse(validate(self.data)["runtimeQualified"])

    def test_missing_and_duplicate(self):
        for rows in (self.data["records"][:-1], self.data["records"] * 2):
            with self.assertRaises(AssertionError):
                validate({**self.data, "records": rows})

    def test_contradiction(self):
        row = copy.deepcopy(self.data["records"][0])
        row.update(status="server-key-present", clsid="{00000000-0000-0000-C000-000000000046}",
                   inproc=False, local=False)
        self.data["records"][0] = row
        with self.assertRaises(AssertionError):
            validate(self.data)


if __name__ == "__main__":
    unittest.main()
