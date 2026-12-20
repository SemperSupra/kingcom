"""Insert a fixed synthetic probe into the public ReactOS LiveCD startup folder."""
import argparse
from pathlib import Path
import subprocess
from prepare import locate, run

p = argparse.ArgumentParser(description=__doc__)
p.add_argument("iso", type=Path)
p.add_argument("probe", type=Path)
p.add_argument("work", type=Path)
a = p.parse_args()
tree = a.work / "tree"
run("xorriso", "-osirrox", "on", "-indev", str(a.iso), "-extract", "/", str(tree))
programs = locate(tree, ["Profiles", "All Users", "Start Menu", "Programs"], True)
target = "/" + programs.relative_to(tree).as_posix() + "/Startup/KingCOM-probe.exe"
run("xorriso", "-indev", str(a.iso), "-outdev", str(a.work / "boot.iso"),
    "-boot_image", "any", "replay", "-map", str(a.probe), target, "-commit", "-end")
