#!/bin/bash
set -euo pipefail
cd "$RUNNER_TEMP"
src=$1
xorriso -osirrox on -indev "$src" -extract / tree
find tree -iname '*oleaut*'
target=$(find tree -type f -ipath '*/system32/oleaut32.dll' -printf '/%P\n')
test -n "$target"
test "$(echo "$target" | wc -l)" = 1
echo "System component $target"
case "$IMAGE" in
  stock)
    cp "$src" live.iso
    xorriso -osirrox on -indev "$src" -extract "$target" expect.bin
    ;;
  base|trial)
    cp "probe-drive/$IMAGE.dll" expect.bin
    xorriso -indev "$src" -outdev live.iso -boot_image any replay -joliet on -map expect.bin "$target" -commit -end
    ;;
  *) exit 2;;
esac
xorriso -osirrox on -indev live.iso -extract "$target" check.bin
cmp expect.bin check.bin
sha256sum live.iso expect.bin
truncate -s 64M probe.raw
printf 'label: dos\n, , c\n' | sfdisk probe.raw >/dev/null
mkfs.vfat -F 32 --offset=2048 probe.raw >/dev/null
mcopy -i probe.raw@@1048576 probe-drive/probe.exe expect.bin ::
