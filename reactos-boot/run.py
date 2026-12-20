"""Run an isolated ReactOS guest and classify bounded serial observations."""
import argparse
import json
from pathlib import Path
import subprocess
import time


def classify(data):
    lower = data.lower()
    return {"serialBytes": len(data), "reactosMentioned": b"reactos" in lower,
            "kernelMentioned": b"ntoskrnl" in lower,
            "bugcheckMentioned": b"bugcheck" in lower or b"bug check" in lower}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("iso", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("--seconds", type=int, default=420)
    a = p.parse_args()
    debug, result = a.work / "debug.log", a.work / "result.log"
    cmd = ["qemu-system-i386", "-accel", "tcg", "-m", "1024", "-smp", "1",
           "-nic", "none", "-vga", "std", "-display", "none", "-monitor", "none",
           "-serial", "file:" + str(debug), "-serial", "file:" + str(result),
           "-cdrom", str(a.iso), "-boot", "d", "-no-reboot"]
    with (a.work / "qemu.log").open("wb") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=log)
        try:
            until = time.monotonic() + a.seconds
            while time.monotonic() < until and proc.poll() is None:
                if result.exists():
                    for line in result.read_bytes()[:65536].splitlines():
                        if line.startswith(b'{"schema":1,'):
                            import sys
                            sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
                            from validate import validate
                            print(json.dumps({"status": "observed", "census": validate(json.loads(line)),
                                              "boot": classify(debug.read_bytes()[:1048576] if debug.exists() else b"")}))
                            return 0
                time.sleep(2)
            print(json.dumps({"status": "unobserved", "guestExit": proc.poll(),
                              "boot": classify(debug.read_bytes()[:1048576] if debug.exists() else b"")}))
            return 1
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()


if __name__ == "__main__":
    raise SystemExit(main())
