"""Experimental Wine stdole BindType output behavior, scoped to a public fixture."""
from pathlib import Path
import re
import sys

source = Path(sys.argv[1])
text = source.read_text()
start = text.index("static HRESULT WINAPI ITypeLibComp_fnBindType(")
end = text.index("static const ITypeCompVtbl", start)
function = text[start:end]
pattern = r"\*ppTComp = &info->ITypeComp_iface;\s*ITypeComp_AddRef\(\*ppTComp\);"
updated, count = re.subn(pattern, "*ppTComp = NULL;", function)
if count != 1:
    raise SystemExit("Unexpected upstream source shape")
source.write_text(text[:start] + updated + text[end:])
