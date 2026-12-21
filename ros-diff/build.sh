#!/bin/bash
set -euo pipefail
out="$RUNNER_TEMP/probe-drive"
mkdir -p "$out"
cd upstream
test "$(git rev-parse HEAD)" = 822e8647792a2c43f033e3e00ed273d59f163c7b
export ROS_ARCH=i386
bash configure.sh -DENABLE_ROSTESTS=OFF -DGCC_WERROR=OFF -DENABLE_PCH=OFF
build=output-MinGW-i386
compile() {
    if ! ninja -j4 -C "$build" oleaut32 > "$RUNNER_TEMP/build.log" 2>&1; then
        grep -iE 'error:|failed:|undefined reference|fatal error' "$RUNNER_TEMP/build.log" | head -40 || :
        tail -20 "$RUNNER_TEMP/build.log"
        exit 1
    fi
    cp "$build/dll/win32/oleaut32/oleaut32.dll" "$out/$1.dll"
    sha256sum "$out/$1.dll"
}
compile base
python3 - <<'PY'
from pathlib import Path
p=Path("dll/win32/oleaut32/typelib.c")
src=p.read_bytes()
a=src.index(b'static HRESULT WINAPI ITypeLibComp_fnBindType(')
b=src.index(b'static const ITypeCompVtbl tlbtcvt =',a)
old=b'*ppTComp = &info->ITypeComp_iface;\n    ITypeComp_AddRef(*ppTComp);'
assert src[a:b].count(old)==1
p.write_bytes(src[:a]+src[a:b].replace(old,b'*ppTComp = NULL;')+src[b:])
PY
git diff --check
git diff -- dll/win32/oleaut32/typelib.c
compile trial
if cmp -s "$out/base.dll" "$out/trial.dll"; then exit 1; fi
