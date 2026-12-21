"""Offline fixture for both ISO namespace views and source identity refusal."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import importlib.util
spec = importlib.util.spec_from_file_location("extent", Path(__file__).resolve().parents[1]/"ros-image"/"extent.py")
extent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extent)
BLOCK, both, make, number = extent.BLOCK, extent.both, extent.make, extent.number


def record(b,p,start,size,label):
    b[p]=33+len(label)
    b[p+2:p+10]=both(start)
    b[p+10:p+18]=both(size)
    b[p+32]=len(label)
    b[p+33:p+33+len(label)]=label


class Layout(unittest.TestCase):
    def test_views(self):
        for codec in ["ascii","utf-16-be"]:
            self.exercise(codec)

    def exercise(self,codec):
        b=bytearray(27*BLOCK)
        for i,k in enumerate([1,2,255],16):
            p=i*BLOCK
            b[p:p+6]=bytes([k])+b"CD001"
            if k==255:
                break
            enc="ascii" if k==1 else codec
            start=19+(k-1)*3
            record(b,p+156,start,BLOCK,b"\0")
            for j,label in enumerate(["REACTOS","SYSTEM32","OLEAUT32.DLL;1"]):
                record(b,(start+j)*BLOCK,start+j+1 if j<2 else 26,BLOCK if j<2 else 3,label.encode(enc))
        b[26*BLOCK:26*BLOCK+3]=b"MZA"
        with TemporaryDirectory() as d:
            src,old,new,out=(Path(d)/x for x in ["src","old","new","out"])
            src.write_bytes(b)
            new.write_bytes(b"MZ"+bytes(BLOCK))
            old.write_bytes(b"MZB")
            with self.assertRaises(ValueError):
                make(src,old,new,out)
            self.assertFalse(out.exists())
            old.write_bytes(b"MZA")
            make(src,old,new,out)
            data=out.read_bytes()
            self.assertEqual(len(data),29*BLOCK)
            for i in [16,17]:
                self.assertEqual(number(data,i*BLOCK+80),29)
            for i in [21,24]:
                self.assertEqual(number(data,i*BLOCK+2),27)
                self.assertEqual(number(data,i*BLOCK+10),BLOCK+2)
            self.assertEqual(data[27*BLOCK:28*BLOCK+2],new.read_bytes())
            self.assertEqual(src.read_bytes(),b)

if __name__=="__main__":
    unittest.main()
