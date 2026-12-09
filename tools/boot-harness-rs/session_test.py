"""Real device input, process recovery, attenuation and independent scanout oracle."""
from pathlib import Path
import subprocess
import time
import capture
import omega_tool
import session_latency


def verify(stream, output, serial, pressure=False):
    # Runtime writes split at page/ABI boundaries; each syscall adds this prefix,
    # including when the split falls inside a single guest evidence message.
    prefix = "Cathedral Rust lab: "
    serial = serial.replace(prefix, "")
    if ("Cathedral pressure: active" in serial) != pressure:
        raise RuntimeError("Session pressure workload does not match the requested mode")
    def check(*args):
        snapshot(*args, pressure=pressure)
    if "interactive startup; destructive probes disabled" not in serial:
        for marker in ("idle interval had zero", "real child scope clipping wrong-owner stale hosting and attenuated focus denials passed"):
            if marker not in serial:
                raise RuntimeError(f"Session evidence missing: {marker}")
    position = [40, 40]
    log = output / "serial.log"
    def text():
        return log.read_text(encoding="utf-8", errors="replace").replace(prefix, "")
    def wait(marker, offset):
        deadline = time.monotonic() + 25
        while marker not in text()[offset:]:
            if time.monotonic() > deadline:
                raise RuntimeError(f"Missing session evidence: {marker}; {output}")
            time.sleep(0.025)
    def send(events):
        capture.command(stream, "input-send-event", {"events": events})
    def button(down):
        send([{"type": "btn", "data": {"button": "left", "down": down}}])
    def key(name, down=None):
        for state in ((True, False) if down is None else (down,)):
            send([{"type": "key", "data": {"down": state, "key": {"type": "qcode", "data": name}}}])
            time.sleep(0.04)
    def move(x, y):
        while position != [x, y]:
            dx, dy = (max(-100, min(100, target - old)) for target, old in zip((x, y), position))
            send([{"type": "rel", "data": {"axis": "x", "value": dx}},
                  {"type": "rel", "data": {"axis": "y", "value": dy}}])
            position[0] += dx
            position[1] += dy
            time.sleep(0.04)
    def click(x, y, app, value):
        move(x, y)
        offset = len(text())
        button(True)
        wait(f"app={app} pointer a=0 b=1 value={value}", offset)
        button(False)
        wait(f"app={app} pointer a=0 b=0 value={value}", offset)
    def press(name, app, code, value, selected):
        offset = len(text())
        key(name)
        wait(f"app={app} key a={code} b=1 value={value} selected={selected}", offset)
        wait(f"app={app} key a={code} b=0", offset)

    check(stream, output, [0, 0, 0], [0, 0, 0], [None] * 3, (40, 40), (424, 184))
    move(50, 40)
    move(90, 170)  # Painted decoration has no input region.
    offset = len(text())
    button(True)
    button(False)
    key("ret")
    time.sleep(0.15)
    if " key a=" in text()[offset:]:
        raise RuntimeError("Decorative pixels acquired keyboard focus")

    click(120, 200, 1, 1)
    press("ret", 1, 5, 2, 0)
    press("right", 1, 4, 2, 1)
    press("ret", 1, 5, 0, 1)
    press("left", 1, 3, 0, 0)
    press("ret", 1, 5, 1, 0)
    offset = len(text())
    key("f7")  # App two drives its own synthetic lease while app one keeps focus.
    wait("synthetic click preserved keyboard focus", offset)
    wait("app=2 pointer a=1 b=1 value=1", offset)
    press("ret", 1, 5, 2, 0)

    click(540, 280, 3, 1)
    offset = len(text())
    key("right")  # Child was delegated Enter only.
    time.sleep(0.15)
    if " key a=4 " in text()[offset:]:
        raise RuntimeError("Child's attenuated keyboard mask expanded")
    press("ret", 3, 5, 2, 0)

    move(120, 280)
    offset = len(text())
    button(True)
    wait("app=1 pointer a=0 b=1 value=2", offset)
    move(440, 280)
    time.sleep(0.1)
    offset = len(text())
    key("left", True)
    wait("app=1 key a=3 b=1 value=2 selected=0", offset)
    offset = len(text())
    key("f4")
    wait("compositor restored; three app identities and values preserved; capture and focus cleared", offset)
    position[:] = [40, 40]  # Rebuilt compositor starts with a neutral root cursor.
    check(stream, output, [2, 1, 2], [0, 0, 0], [(244, 120), None, None], (40, 40), (424, 184), "DISPLAY RESTORED")
    offset = len(text())
    key("ret")
    time.sleep(0.15)
    if " key a=" in text()[offset:]:
        raise RuntimeError("Compositor replacement resurrected keyboard focus")
    button(False)
    move(50, 40)

    # The surviving source seeds held keys into the replacement router. A new
    # physical click may restore focus, but the old held key stays suppressed.
    move(120, 280)
    offset = len(text())
    button(True)
    wait("app=1 pointer a=0 b=1 value=2", offset)
    move(324, 280)  # Same retained marker at local (244,120).
    time.sleep(0.1)
    offset = len(text())
    button(False)
    wait("app=1 pointer a=0 b=0 value=2", offset)
    offset = len(text())
    key("left", True)
    time.sleep(0.15)
    if " key a=3 " in text()[offset:]:
        raise RuntimeError("Compositor replacement reactivated a held key")
    key("left", False)
    move(50, 40)

    offset = len(text())
    key("f6")
    wait("host loss hid child and revoked descendant input", offset)
    wait("host replaced; child process and value preserved", offset)
    check(stream, output, [2, 0, 2], [0, 0, 0], [(244, 120), None, None], (50, 40), (424, 184), "HOST RESTORED", "APP ONE")
    click(540, 280, 3, 3)
    offset = len(text())
    key("ret", True)
    wait("app=3 key a=5 b=1 value=4", offset)
    key("f5")
    wait("input source restored", offset)
    key("ret", False)  # Key-up must survive decoder replacement.
    move(541, 280)  # Neutral mouse report clears conservative source-reset suppression.
    click(540, 280, 3, 5)
    press("ret", 3, 5, 6, 0)
    offset = len(text())
    key("f7")
    wait("synthetic click preserved keyboard focus", offset)
    wait("app=2 pointer a=1 b=1 value=1", offset)
    press("ret", 3, 5, 7, 0)
    check(stream, output, [2, 1, 7], [0, 0, 0], [(244, 120), None, None], (540, 280), (440, 200), "SYNTHETIC CLICK", "CHILD")
    session_latency.drag(stream, output, move, button, text, wait)
    position[:] = [240, 280]
    press("right", 1, 4, 2, 1)
    press("left", 1, 3, 2, 0)
    check(stream, output, [2, 1, 7], [0, 0, 0], [(160, 120), None, None], (240, 280), (440, 200), "SYNTHETIC CLICK", "APP ONE")
    if pressure:
        for marker in ("page/object limits and IPC backpressure verified", "spinning peer cancelled and reaped", "faulted peer reaped"):
            wait("Cathedral pressure: " + marker, 0)
        if text().count("Cathedral pressure: replacement admitted") < 2:
            raise RuntimeError("Pressure did not exercise repeated reclamation and admission")
        print("PASS: memory/object exhaustion, unread IPC replies, non-yielding cancellation and fault replacement during session interaction")
    if any(marker in text() for marker in ("CATHEDRAL_RS_PANIC", "Cathedral user panic", "initial program stopped")):
        raise RuntimeError("Session or pressure workload failed; inspect serial.log")
    print(f"PASS: explicit hit regions, focus attenuation, sustained dragging, synthetic isolation, nested process scopes, compositor/host/source recovery and complete scanout; {output / 'display.png'}")


def snapshot(stream, output, values, selections, markers, physical, synthetic, status="READY", focus="NONE", pressure=False):
    ppm = output / "display.ppm"
    png = output / "display.png"
    font_hex = Path(__file__).resolve().parents[2] / "source/platform/libraries/bitmap-font/font.hex"
    tool = omega_tool.ensure_native_tool("qemu-runner")
    args = [
        str(tool),
        "--verify-session-ppm",
        str(ppm.resolve()),
        str(font_hex.resolve()),
        str(png.resolve()),
        ",".join(str(v) for v in values),
        ",".join(str(s) for s in selections),
        *(f"{m[0]},{m[1]}" if m else "-" for m in markers),
        f"{physical[0]},{physical[1]}",
        f"{synthetic[0]},{synthetic[1]}",
        "1" if pressure else "0",
        status,
        focus,
    ]
    deadline = time.monotonic() + 3
    last_err = ""
    while True:
        capture.command(stream, "screendump", {"filename": str(ppm)})
        res = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if res.returncode == 0:
            return
        last_err = (res.stderr or res.stdout).strip()
        if time.monotonic() >= deadline:
            raise RuntimeError(last_err or f"Session scanout mismatch; {ppm}")
        time.sleep(0.025)
