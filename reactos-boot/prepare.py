"""Prepare a disposable derivative of the pinned public ReactOS LiveCD."""
import argparse
from pathlib import Path
import re
import subprocess


def run(*args):
    subprocess.run(args, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def locate(root, parts, directory=False):
    current = root
    for part in parts:
        matches = [p for p in current.iterdir() if p.name.casefold() == part.casefold()]
        if len(matches) != 1:
            raise ValueError("Missing or ambiguous ISO component: " + part)
        current = matches[0]
    if directory != current.is_dir():
        raise ValueError("Unexpected ISO component type")
    return current


def prepare(iso, probe, work):
    tree = work / "tree"
    run("xorriso", "-osirrox", "on", "-indev", str(iso), "-extract", "/", str(tree))
    boot = locate(tree, ["freeldr.ini"])
    unattend = locate(tree, ["reactos", "unattend.inf"])
    startup = locate(tree, ["Profiles", "All Users", "Start Menu", "Programs"], True)
    ini = boot.read_text(encoding="latin-1")
    if not re.search(r"(?im)^\[LiveCD_Debug\]\s*\n(?:[^\[]*?)/DEBUGPORT=COM1", ini):
        raise ValueError("Expected serial-debug boot entry missing")
    ini, n = re.subn(r"(?im)^DefaultOS\s*=.*$", "DefaultOS=LiveCD_Debug", ini)
    ini, m = re.subn(r"(?im)^TimeOut\s*=.*$", "TimeOut=0", ini)
    if n != 1 or m != 1:
        raise ValueError("Unexpected boot configuration")
    answer, n = re.subn(r"(?im)^UnattendSetupEnabled\s*=.*$", "UnattendSetupEnabled = yes",
                         unattend.read_text(encoding="latin-1"))
    if n != 1:
        raise ValueError("Unexpected unattended configuration")
    newboot, newanswer = work / "freeldr.ini", work / "unattend.inf"
    newboot.write_text(ini, encoding="latin-1")
    newanswer.write_text(answer, encoding="latin-1")
    boot_path = "/" + boot.relative_to(tree).as_posix()
    answer_path = "/" + unattend.relative_to(tree).as_posix()
    startup_path = "/" + startup.relative_to(tree).as_posix() + "/Startup/KingCOM-probe.exe"
    out = work / "boot.iso"
    run("xorriso", "-indev", str(iso), "-outdev", str(out), "-boot_image", "any", "replay",
        "-rm", boot_path, answer_path, "--", "-map", str(newboot), boot_path,
        "-map", str(newanswer), answer_path, "-map", str(probe), startup_path,
        "-commit", "-end")
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("iso", type=Path)
    p.add_argument("probe", type=Path)
    p.add_argument("work", type=Path)
    a = p.parse_args()
    prepare(a.iso, a.probe, a.work)
