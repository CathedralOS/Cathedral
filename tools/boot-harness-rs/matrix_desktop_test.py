"""Physical input and real scanout through the matrix-owned process tree."""
import subprocess
import time
import capture
import omega_tool
import pointer_test


def _verify_serial(mode, output, pressure=False, extra=()):
    tool = omega_tool.ensure_native_tool("qemu-runner")
    res = subprocess.run(
        [
            str(tool),
            "--verify-matrix-desktop-serial",
            mode,
            "1" if pressure else "0",
            str((output / "serial.log").resolve()),
            *(str(a) for a in extra),
        ],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
    )
    if res.stdout:
        print(res.stdout, end="", flush=True)
    if res.returncode != 0:
        detail = (res.stderr or res.stdout).strip()
        raise RuntimeError(detail or f"matrix-desktop {mode} serial verification failed")


def verify(stream, output, serial, pressure=False):
    _verify_serial("boot1", output, pressure=pressure)
    init_nested = serial.count("matrix app: nested key")
    init_sibling = serial.count("matrix app: sibling key")
    position = [40, 40]
    absolute = "absolute pointer ready" in serial
    extent = [0, 0]

    def send(events):
        capture.command(stream, "input-send-event", {"events": events})

    def move(x, y):
        if absolute:
            width, height = extent
            send([{"type": "abs", "data": {"axis": "x", "value": round(x * 32767 / (width - 1))}},
                  {"type": "abs", "data": {"axis": "y", "value": round(y * 32767 / (height - 1))}}])
            position[:] = [x, y]
            time.sleep(0.05)
            return
        while position != [x, y]:
            dx = max(-70, min(70, x - position[0]))
            dy = max(-70, min(70, y - position[1]))
            send([{"type": "rel", "data": {"axis": "x", "value": dx}},
                  {"type": "rel", "data": {"axis": "y", "value": dy}}])
            position[0] += dx
            position[1] += dy
            time.sleep(0.04)

    def click(x, y):
        move(x, y)
        for down in (True, False):
            send([{"type": "btn", "data": {"button": "left", "down": down}}])
            time.sleep(0.08)

    def enter():
        for down in (True, False):
            send([{"type": "key", "data": {"down": down, "key": {"type": "qcode", "data": "ret"}}}])
            time.sleep(0.08)

    def pixels(left, right):
        deadline = time.monotonic() + 5
        while True:
            width, height, data = pointer_test.read_scanout(stream, output)
            extent[:] = [width, height]
            checks = [(140, 190, left), (510, 190, right),
                      (316, 292, "ffcc44"), (316, 299, "7755dd"),
                      (682, 292, "ffcc44"), (334, 292, "101827"),
                      (334, 310, "101827"), (720, 360, "101827")]
            if all(data[(y * width + x) * 3:(y * width + x) * 3 + 3] == bytes.fromhex(color)
                   for x, y, color in checks):
                capture.save_png(output, width, height, data)
                return
            if time.monotonic() > deadline:
                raise RuntimeError(f"Matrix scanout mismatch: {checks}; logs: {output}")
            time.sleep(0.05)

    pixels("315ca8", "2c8762")
    click(170, 220)
    started = time.monotonic()
    enter()
    pixels("d18b35", "2c8762")
    print(f"Nested key to verified scanout (pressure={pressure}): {(time.monotonic() - started) * 1000:.0f} ms")
    click(550, 220)
    enter()
    pixels("d18b35", "d18b35")
    click(80, 500)  # No child may acquire focus here.
    enter()
    pixels("d18b35", "d18b35")
    _verify_serial("boot1-end", output, pressure=pressure, extra=(init_nested, init_sibling))
    print(f"PASS: matrix-owned desktop, nested clipping, physical focus, subtree recovery; {output / 'display.png'}")


def verify_reboot(stream, output, serial):
    del serial
    _verify_serial("boot2", output)
    width, height, data = pointer_test.read_scanout(stream, output)
    for x, y in [(140, 190), (510, 190)]:
        if data[(y * width + x) * 3:(y * width + x) * 3 + 3] != bytes.fromhex("d18b35"):
            raise RuntimeError(f"Saved color did not survive reboot at {x},{y}")
    capture.save_png(output, width, height, data)
    print("PASS: both private app colors survived a fresh QEMU process and guest boot")
