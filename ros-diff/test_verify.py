import unittest
import json
from contextlib import redirect_stdout
from io import StringIO
from verify import BASE, REFERENCE, verify

class TestReceipt(unittest.TestCase):
    def check(self,rows,exit_code=0):
        data=b"".join(json.dumps(r).encode()+b"\n" for r in rows+[dict(scenario="done",exit=exit_code)])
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

if __name__=="__main__":
    unittest.main()
