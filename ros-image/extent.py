"""Append one replacement extent to the pinned LiveCD, retaining boot layout."""
import struct
import sys
from pathlib import Path

BLOCK = 2048

def both(n):
    return struct.pack("<I",n)+struct.pack(">I",n)

def number(data, pos):
    n = struct.unpack_from("<I",data,pos)[0]
    if data[pos:pos+8] != both(n):
        raise ValueError("inconsistent extent")
    return n

def entry(data, root, name, encoding):
    pos = number(data,root+2)*BLOCK
    end = pos+number(data,root+10)
    found = []
    while pos < end:
        size = data[pos]
        if size == 0:
            pos = (pos//BLOCK+1)*BLOCK
            continue
        if size < 34 or pos+size>end:
            raise ValueError("directory record")
        length = data[pos+32]
        raw = bytes(data[pos+33:pos+33+length])
        # Type 2 includes both ISO 9660 enhanced and Joliet views.
        if raw.lower() in {token.encode(codec) for token in (name,name+";1",name+".;1")
                          for codec in ("ascii","utf-16-be")}:
            found.append(pos)
        pos += size
    if len(found)!=1:
        raise ValueError((encoding,name,found))
    return found[0]

def make(src, original, new, dest):
    data = bytearray(Path(src).read_bytes())
    before = Path(original).read_bytes()
    after = Path(new).read_bytes()
    if not after.startswith(b"MZ") or before==after or len(data)%BLOCK:
        raise ValueError("unexpected payload")
    offset=len(data)//BLOCK
    sectors=(len(after)+BLOCK-1)//BLOCK
    changed=set()
    for i in range(16,32):
        p=i*BLOCK
        if data[p+1:p+6]!=b"CD001":
            raise ValueError("not ISO9660")
        kind=data[p]
        if kind==255:
            break
        if kind not in (1,2):
            continue
        enc="primary" if kind==1 else "supplementary"
        root=p+156
        for part in ["reactos","system32","oleaut32.dll"]:
            root=entry(data,root,part,enc)
        if root not in changed:
            start=number(data,root+2)*BLOCK
            length=number(data,root+10)
            if data[start:start+length]!=before:
                raise ValueError("wrong source component")
            data[root+2:root+10]=both(offset)
            data[root+10:root+18]=both(len(after))
            changed.add(root)
        data[p+80:p+88]=both(offset+sectors)
        print("Updated directory",enc,root)
    if not changed:
        raise ValueError("no component")
    with open(dest,"xb") as out:
        out.write(data)
        out.write(after)
        out.write(bytes(sectors*BLOCK-len(after)))

if __name__=="__main__":
    make(*sys.argv[1:])
