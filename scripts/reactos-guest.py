"""Drive a disposable QEMU guest. Output only validated probe data or a bounded failure."""
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from validate import validate

iso, disk, work = map(Path, sys.argv[1:4])
monitor, serial = work / "monitor.sock", work / "serial.log"
cmd = ["qemu-system-i386", "-accel", "tcg", "-m", "768", "-smp", "1",
       "-display", "none", "-monitor", f"unix:{monitor},server,nowait",
       "-serial", f"file:{serial}", "-drive", f"file={disk},format=raw,if=ide,index=0",
       "-cdrom", str(iso), "-boot", "d", "-no-reboot"]
keys = {" ": "spc", ":": "shift-semicolon", "\\": "backslash", ".": "dot", "-": "minus"}

def send(sock, key):
    sock.sendall(("sendkey " + key + "\n").encode())
    time.sleep(0.18)

def screen_summary(elapsed):
    # The guest is freshly created from a public image with synthetic inputs.
    # OCR is diagnostic only and never qualifies the census.
    image = work / "screen.ppm"
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(5)
        sock.connect(str(monitor))
        sock.sendall(f"screendump {image}\n".encode())
        time.sleep(2)
    if image.exists():
        result = subprocess.run(["tesseract", str(image), "stdout", "--psm", "11"],
                                capture_output=True, text=True, timeout=20)
        print(f"Guest screen at {int(elapsed)}s: {result.stdout[:1200]!r}", flush=True)

def attempt():
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(5)
        sock.connect(str(monitor))
        send(sock, "meta_l-r")
        time.sleep(3)
        for char in r"c:\probe.exe --serial":
            send(sock, keys.get(char, char))
        send(sock, "ret")

with (work / "qemu.log").open("wb") as log:
    proc = subprocess.Popen(cmd, stdout=log, stderr=log)
    try:
        start = time.monotonic()
        attempts = 0
        screens = 0
        next_boot_key = 1
        while time.monotonic() - start < 340:
            if proc.poll() is not None:
                raise SystemExit("ReactOS VM exited before a result")
            if serial.exists():
                raw = serial.read_bytes()
                for line in raw.splitlines():
                    marker = line.find(b'{"schema":1,')
                    if marker >= 0 and line.endswith(b"}"):
                        data = json.loads(line[marker:])
                        print(json.dumps({"summary": validate(data), "registrations": data["records"]}, sort_keys=True))
                        sys.exit(0)
            elapsed = time.monotonic() - start
            if elapsed >= next_boot_key and next_boot_key <= 12 and monitor.exists():
                with socket.socket(socket.AF_UNIX) as sock:
                    sock.settimeout(5)
                    sock.connect(str(monitor))
                    send(sock, "spc")
                next_boot_key += 1
            if screens < 3 and elapsed >= (80, 160, 260)[screens] and monitor.exists():
                screen_summary(elapsed)
                screens += 1
            if elapsed >= 110 + attempts * 90 and attempts < 3 and monitor.exists():
                attempt()
                attempts += 1
            time.sleep(1 if elapsed < 15 else 5)
        raise SystemExit("ReactOS census not observed before deadline")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
