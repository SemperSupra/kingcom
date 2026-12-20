"""Bounded disposable ReactOS guest experiment with public-only screen diagnostics."""
import json
import base64
import os
import re
import socket
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path

iso, disk, work = map(Path, sys.argv[1:4])
monitor, serial = work / "monitor.sock", work / "serial.log"


def command(text):
    def prompt(sock):
        result = b""
        while b"(qemu)" not in result:
            part = sock.recv(4096)
            if not part:
                raise RuntimeError("monitor disconnected")
            result += part
            if len(result) > 65536:
                raise RuntimeError("monitor response too large")
        return result
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(5)
        sock.connect(str(monitor))
        prompt(sock)
        sock.sendall((text + "\n").encode())
        return prompt(sock)


def key(value):
    command("sendkey " + value)
    time.sleep(0.25)


def png(ppm, max_width=None):
    raw = ppm.read_bytes()
    match = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", raw)
    if not match:
        raise ValueError("unexpected screen format")
    w, h = map(int, match.groups())
    pixels = raw[match.end():]
    if w > 1920 or h > 1200 or len(pixels) != w*h*3:
        raise ValueError("unexpected screen size")
    if max_width and w > max_width:
        nw, nh = max_width, max(1, h * max_width // w)
        pixels = b"".join(pixels[((y*h//nh)*w + x*w//nw)*3:((y*h//nh)*w + x*w//nw)*3+3]
                          for y in range(nh) for x in range(nw))
        w, h = nw, nh
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
    rows = b"".join(b"\0" + pixels[i:i+w*3] for i in range(0, len(pixels), w*3))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", w,h,8,2,0,0,0))
            + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))


def capture(label):
    image = work / ("screen-" + str(label) + ".ppm")
    command("screendump " + str(image))
    time.sleep(2)
    if image.exists():
        screens = work / "screens"
        screens.mkdir(exist_ok=True)
        (screens / ("screen-" + str(label) + ".png")).write_bytes(png(image))
        print("Captured public guest screen", label, flush=True)
        if os.environ.get("REACTOS_SCREEN_PREVIEW") == "1" and label in (30, 90, 180, 240):
            preview = png(image, 480)
            if len(preview) <= 32768:
                print("GUEST_PREVIEW_" + str(label) + "=" + base64.b64encode(preview).decode(), flush=True)


cmd = ["qemu-system-i386", "-accel", "tcg", "-m", "768", "-smp", "1",
       "-nic", "none", "-vga", "std", "-vnc", f"unix:{work / 'vnc.sock'}", "-monitor", f"unix:{monitor},server,nowait",
       "-serial", f"file:{serial}", "-drive", f"file={disk},format=raw,if=ide,index=0",
       "-cdrom", str(iso), "-boot", "d", "-no-reboot"]
with (work / "qemu.log").open("wb") as log:
    proc = subprocess.Popen(cmd, stdout=log, stderr=log)
    try:
        start = time.monotonic()
        done = set()
        while time.monotonic()-start < 260:
            if proc.poll() is not None:
                break
            elapsed = time.monotonic()-start
            if serial.exists():
                for line in serial.read_bytes().splitlines():
                    marker = line.find(b'{"schema":1,')
                    if marker >= 0 and line.endswith(b"}"):
                        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
                        from validate import validate
                        data = json.loads(line[marker:])
                        print("GUEST_CENSUS=" + json.dumps(validate(data), sort_keys=True), flush=True)
                        sys.exit(0)
            if monitor.exists():
                if elapsed < 9 and int(elapsed) not in done:
                    key("spc")
                    done.add(int(elapsed))
                for t in (25, 45):
                    if elapsed >= t and t not in done:
                        key("ret")
                        done.add(t)
                for t in (5, 30, 90, 180, 240):
                    if elapsed >= t and t not in done:
                        capture(t)
                        done.add(t)
                if elapsed >= 60 and 60 not in done:
                    reply = command("info status")
                    state = re.search(rb"VM status: ([a-z -]+)", reply)
                    print("Guest VM state", state.group(1).decode() if state else "unknown", flush=True)
                    done.add(60)
                if elapsed >= 110 and 110 not in done:
                    key("meta_l-r")
                    time.sleep(3)
                    for ch in r"c:\probe.exe --serial":
                        key({" ": "spc", ":": "shift-semicolon", "\\": "backslash",
                             ".": "dot", "-": "minus"}.get(ch, ch))
                    key("ret")
                    done.add(110)
            time.sleep(1)
        raise SystemExit("ReactOS census unobserved")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
