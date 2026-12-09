"""Drive the emulated PS/2 device through QMP; observe app delivery and actual scanout."""
import time
import capture
from pathlib import Path


def verify(stream, output, serial):
    if "hardware spoof wrong owner unearned capture bounds and stale lease passed" not in serial:
        raise RuntimeError("Pointer authority probes missing")
    log = output / "serial.log"
    position = [40, 40]

    def text():
        return log.read_text(encoding="utf-8", errors="replace")

    def wait(marker, offset):
        deadline = time.monotonic() + 12
        while marker not in text()[offset:]:
            if time.monotonic() > deadline:
                raise RuntimeError(f"Missing pointer evidence: {marker}; logs: {output}")
            time.sleep(0.02)

    def event(app, pointer, kind, x, y, buttons):
        return f"app={app} id={pointer} kind={kind} x={x} y={y} buttons={buttons}"

    def send(events):
        capture.command(stream, "input-send-event", {"events": events})

    def move(x, y):
        # Bounded batches avoid turning a host test into controller overflow.
        while position != [x, y]:
            dx = max(-100, min(100, x - position[0]))
            dy = max(-100, min(100, y - position[1]))
            send([{"type": "rel", "data": {"axis": "x", "value": dx}},
                  {"type": "rel", "data": {"axis": "y", "value": dy}}])
            position[0] += dx
            position[1] += dy
            time.sleep(0.04)

    def button(name, down):
        send([{"type": "btn", "data": {"button": name, "down": down}}])

    def key(name):
        for down in (True, False):
            send([{"type": "key", "data": {"down": down, "key": {"type": "qcode", "data": name}}}])
            time.sleep(0.03)

    move(50, 40)  # Neutral report clears source-reset suppression.
    start = len(text())
    move(120, 200)
    wait(event(1, 0, 1, 40, 40, 0), start)
    start = len(text())
    button("left", True)
    wait(event(1, 0, 2, 40, 40, 1), start)
    start = len(text())
    move(400, 220)
    wait(event(1, 0, 1, 255, 60, 1), start)
    if "app=2 id=0" in text()[start:]:
        raise RuntimeError("Captured drag leaked to the overlapped app")
    start = len(text())
    key("esc")
    wait(event(1, 0, 3, 0, 0, 0), start)
    button("left", False)
    time.sleep(0.08)

    start = len(text())
    move(280, 200)
    button("left", True)
    wait(event(2, 0, 2, 40, 40, 1), start)
    if "app=1 id=0 kind=2" in text()[start:]:
        raise RuntimeError("Overlap press reached the covered app")
    button("left", False)
    wait(event(2, 0, 2, 40, 40, 0), start)
    start = len(text())
    button("right", True)
    wait(event(2, 1, 2, 80, 80, 1), start)
    button("right", False)
    wait(event(2, 1, 2, 80, 80, 0), start)

    move(120, 200)
    start = len(text())
    button("left", True)
    wait(event(1, 0, 2, 40, 40, 1), start)
    button("right", True)  # Deliberate fault with a live capture.
    wait("Cathedral pointer: app 1 recovered", start)
    start = len(text())
    move(280, 200)
    time.sleep(0.15)
    if "app=2 id=0 kind=2" in text()[start:]:
        raise RuntimeError("Dead app's held press was retargeted")
    button("right", False)
    button("left", False)
    time.sleep(0.08)

    move(120, 200)
    start = len(text())
    button("left", True)
    wait(event(1, 0, 2, 40, 40, 1), start)
    key("f5")  # Lab-only input-provider replacement.
    wait(event(1, 0, 3, 0, 0, 0), start)
    wait("Cathedral pointer: source recovered", start)
    button("left", False)
    move(121, 200)
    time.sleep(0.1)

    start = len(text())
    button("middle", True)
    wait("Cathedral pointer: app 1 flooding", start)
    move(280, 200)
    flood_deadline = time.monotonic() + 2.0
    flood_ppm = output / "display.ppm"
    while True:
        capture.command(stream, "screendump", {"filename": str(flood_ppm)})
        if "Cathedral pointer: app 1 recovered" in text()[start:]:
            raise RuntimeError("Cursor flood probe ran after recovery; no live-flood evidence")
        if capture.check_ppm(flood_ppm, ["px:280,200,ffffff"]):
            break
        if time.monotonic() > flood_deadline:
            raise RuntimeError("Root cursor stopped progressing during client flood")
        time.sleep(0.05)
    button("middle", False)
    wait("Cathedral pointer: app 1 recovered", start)
    # Once every button is up, a fresh click must progress through the live peer.
    move(281, 200)
    start = len(text())
    button("left", True)
    wait(event(2, 0, 2, 41, 40, 1), start)
    button("left", False)
    wait(event(2, 0, 2, 41, 40, 0), start)
    wait(event(2, 1, 1, 81, 80, 0), start)
    screenshot(stream, output)
    print(f"PASS: PS/2 motion/buttons, overlap, capture, Escape, synthetic scope, app/source recovery and flood recovery; {output / 'display.png'}")


def read_scanout(stream, output):
    ppm = output / "display.ppm"
    capture.command(stream, "screendump", {"filename": str(ppm)})
    capture.record_ppm(ppm)
    with ppm.open("rb") as source:
        if source.readline() != b"P6\n":
            raise RuntimeError("Unexpected scanout encoding")
        width, height = map(int, source.readline().split())
        if source.readline() != b"255\n" or (width, height) != (1024, 768):
            raise RuntimeError("Expected 1024x768 scanout")
        pixels = source.read()
    return width, height, pixels


def screenshot(stream, output):
    import subprocess
    import omega_tool
    ppm = output / "display.ppm"
    png = output / "display.png"
    font_hex = Path(__file__).resolve().parents[2] / "source/platform/libraries/bitmap-font/font.hex"
    capture.command(stream, "screendump", {"filename": str(ppm)})
    tool = omega_tool.ensure_native_tool("qemu-runner")
    res = subprocess.run(
        [str(tool), "--verify-pointer-ppm", str(ppm.resolve()), str(font_hex.resolve()), str(png.resolve())],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
    )
    if res.returncode != 0:
        detail = (res.stderr or res.stdout).strip()
        raise RuntimeError(detail or f"Pointer scanout mismatch; {ppm}")
