#!/usr/bin/env bash
set -eu
log=$1
target=$(sed -n 's/^\([^ #]*\/oleaut32_test\.exe\):.*/\1/p' Makefile | head -1)
test -n "$target"
make -j2 "$target" >"$RUNNER_TEMP/test-build.log" 2>&1 || { tail -80 "$RUNNER_TEMP/test-build.log"; exit 1; }
export WINEPREFIX
WINEPREFIX=$(mktemp -d "$RUNNER_TEMP/typelib-prefix.XXXXXX")
export WINEARCH=win64 WINEDEBUG=-all WINEDLLOVERRIDES='mscoree,mshtml='
set +e
timeout 600 xvfb-run -a ./wine "./$target" typelib >"$log" 2>&1
rc=$?
set -e
echo "$rc" >"$log.exit"
echo "typelib exit: $rc"
grep -E 'tests executed|Test failed:|Test succeeded inside todo block:' "$log" | head -40 || true
