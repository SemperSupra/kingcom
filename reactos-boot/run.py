"""Run an isolated ReactOS guest and classify bounded boot observations."""
import argparse
import json
from pathlib import Path
import re
import socket
import subprocess
import time


def classify(data):
    lower = data.lower()
    return {"serialBytes": len(data), "reactosMentioned": b"reactos" in lower,
            "kernelMentioned": b"ntoskrnl" in lower,
            "bugcheckMentioned": b"bugcheck" in lower or b"bug check" in lower}


def bounded(path, limit=1048576):
    if not path.exists():
        return b""
    with path.open("rb") as f:
        return f.read(limit)


def monitor(path, command):
    def prompt(sock):
        response = b""
        while b"(qemu)" not in response:
            chunk = sock.recv(4096)
            if not chunk or len(response) > 65536:
                raise RuntimeError("Monitor unavailable")
            response += chunk
        return response
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(5)
        sock.connect(str(path))
        prompt(sock)
        sock.sendall((command + "\n").encode())
        return prompt(sock)


def screen(work, label):
    path = work / ("screen-" + str(label) + ".ppm")
    reply = monitor(work / "monitor.sock", "screendump " + str(path))
    if b"Error" in reply or not path.exists():
        return {"capture": "failed"}
    raw = bounded(path, 8 * 1024 * 1024)
    header = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", raw)
    if not header:
        return {"capture": "invalid"}
    w, h = map(int, header.groups())
    pixels = raw[header.end():]
    if w > 1920 or h > 1200 or len(pixels) != w*h*3:
        return {"capture": "invalid"}
    sample = pixels[::max(3, (len(pixels)//10000)//3*3)]
    result = {"capture": "observed", "width": w, "height": h,
              "nonzeroSamples": sum(x != 0 for x in sample),
              "distinctSamples": len(set(sample))}
    try:
        ocr = subprocess.run(["tesseract", str(path), "stdout", "--psm", "6"], capture_output=True,
                             timeout=20, check=False).stdout.lower()
        result["screenText"] = re.sub(rb"[^a-zA-Z0-9 .:/()_-]+", b" ", ocr)[:240].decode("ascii").strip()
        result["markers"] = [s for s in ("reactos", "freeloader", "setup", "language",
                              "boot", "error", "disk", "press", "operating", "keyboard", "next", "livecd", "finish", "start", "open", "run")
                             if s.encode() in ocr]
    except (OSError, subprocess.TimeoutExpired):
        result["markers"] = []
    path.unlink(missing_ok=True)
    return result


def boot_catalog(iso):
    p = subprocess.run(["xorriso", "-indev", str(iso), "-report_el_torito", "plain"],
                       capture_output=True, timeout=30, check=False)
    report = p.stdout + p.stderr
    return {"readable": p.returncode == 0, "elTorito": b"El Torito boot img" in report}


def main(verify=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("iso", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("--seconds", type=int, default=420)
    p.add_argument("--legacy-hardware", action="store_true")
    p.add_argument("--enter-menu", action="store_true")
    p.add_argument("--drive-live", action="store_true")
    p.add_argument("--probe-disk", type=Path)
    a = p.parse_args()
    debug, result, bios = (a.work / n for n in ("debug.log", "result.log", "bios.log"))
    monitor_path = a.work / "monitor.sock"
    cmd = ["qemu-system-i386", "-accel", "tcg", "-m", "1024", "-smp", "1",
           "-nic", "none", "-vga", "std", "-vnc", "unix:" + str(a.work / "vnc.sock"),
           "-monitor", "unix:" + str(monitor_path) + ",server,nowait",
           "-chardev", "file,id=bios,path=" + str(bios),
           "-device", "isa-debugcon,iobase=0x402,chardev=bios",
           "-serial", "file:" + str(debug), "-serial", "file:" + str(result),
           "-cdrom", str(a.iso), "-boot", "d", "-no-reboot"]
    if a.legacy_hardware:
        cmd[1:1] = ["-machine", "pc", "-cpu", "pentium3"]
        if not a.probe_disk:
            disk = a.work / "blank-disk.raw"
            with disk.open("wb") as f:
                f.truncate(1024 * 1024 * 1024)
            cmd[1:1] = ["-drive", "file=" + str(disk) + ",format=raw,if=ide,index=0"]
        cmd[cmd.index("std")] = "cirrus"
    if a.probe_disk:
        if not a.probe_disk.is_file():
            raise ValueError("Missing fixed probe disk")
        cmd[1:1] = ["-drive", "file=" + str(a.probe_disk) + ",format=raw,if=ide,index=0"]
    catalog = boot_catalog(a.iso)
    def bios_observation():
        data = bounded(bios)
        lines = [line.strip() for line in data.splitlines() if
                 any(word in line.lower() for word in (b"booting", b"boot failed", b"bootable", b"cdrom", b"cd-rom"))]
        return {"bytes": len(data), "bootMessages": [
            re.sub(rb"[^a-zA-Z0-9 .:/()_-]+", b" ", line)[:160].decode("ascii").strip()
            for line in lines[-12:]]}
    observations = []
    with (a.work / "qemu.log").open("wb") as log:
        proc = subprocess.Popen(cmd, stdout=log, stderr=log)
        try:
            start = time.monotonic()
            todo = list(range(5, a.seconds, 15)) if a.drive_live else [5, 30, 90, 180, 300]
            selected = False
            advances = 0
            launch_stage = 0
            last_action = 0
            boot_keys = [1, 2, 3, 4] if a.probe_disk else []
            while time.monotonic() - start < a.seconds and proc.poll() is None:
                if result.exists() and verify is not None:
                    rc = verify(bounded(result, 65536))
                    if rc is not None:
                        return rc
                elif result.exists() and bounded(result, 65536).endswith(b"\n"):
                    for line in bounded(result, 65536).splitlines():
                        if line.startswith(b'{"schema":1,'):
                            import sys
                            sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
                            from validate import validate
                            print(json.dumps({"status": "observed", "census": validate(json.loads(line)),
                                              "boot": classify(bounded(debug)), "catalog": catalog,
                                              "screens": observations}))
                            return 0
                elapsed = time.monotonic() - start
                if boot_keys and elapsed >= boot_keys[0] and monitor_path.exists():
                    boot_keys.pop(0)
                    monitor(monitor_path, "sendkey spc")
                if todo and elapsed >= todo[0] and monitor_path.exists():
                    label = todo.pop(0)
                    try:
                        observation = screen(a.work, label)
                    except (OSError, RuntimeError, subprocess.TimeoutExpired):
                        observation = {"capture": "failed"}
                    observations.append({"seconds": label, **observation})
                    if a.enter_menu and not selected and "operating" in observation.get("markers", []):
                        monitor(monitor_path, "sendkey ret")
                        selected = True
                    markers = observation.get("markers", [])
                    if a.drive_live and not selected and "operating" in markers:
                        monitor(monitor_path, "sendkey ret")
                        selected = True
                        last_action = elapsed
                    if a.drive_live and elapsed - last_action >= 20:
                        if advances < 5 and re.search(r"run.{0,12}reactos.{0,10}live", observation.get("screenText", "")):
                            monitor(monitor_path, "sendkey ret")
                            advances += 1
                            last_action = elapsed
                        elif advances < 5 and "keyboard" in markers and (
                                "next" in markers or "livecd" in markers):
                            monitor(monitor_path, "sendkey ret")
                            advances += 1
                            last_action = elapsed
                        elif a.probe_disk and launch_stage == 0 and advances and elapsed > 90 and "keyboard" not in markers:
                            reply = monitor(monitor_path, "sendkey meta_l-r")
                            if b"unknown" not in reply.lower():
                                launch_stage = 1
                                last_action = elapsed
                        elif a.probe_disk and launch_stage == 1 and ("open" in markers or "run" in markers):
                            keys = {"c":"c", ":":"shift-semicolon", "\\":"backslash", ".":"dot"}
                            for char in "c:\\probe.exe":
                                monitor(monitor_path, "sendkey " + keys.get(char, char))
                                time.sleep(0.18)
                            monitor(monitor_path, "sendkey ret")
                            launch_stage = 2
                            last_action = elapsed
                time.sleep(0.5 if boot_keys else 2)
            qlog = bounded(a.work / "qemu.log", 16384).lower()
            errors = [name for needle, name in ((b"could not open", "open-failed"),
                (b"invalid", "invalid-option"), (b"not supported", "unsupported"),
                (b"failed", "failed"), (b"error", "error")) if needle in qlog]
            print(json.dumps({"status": "unobserved", "guestExit": proc.poll(), "qemuErrors": errors,
                              "boot": classify(bounded(debug)), "bios": bios_observation(),
                              "catalog": catalog, "screens": observations[-12:]}))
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
