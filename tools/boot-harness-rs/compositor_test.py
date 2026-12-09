"""Independent scanout oracle for the two-client retained compositor experiment."""
from pathlib import Path
import subprocess
import capture
import omega_tool

_REPO = Path(__file__).resolve().parents[2]
_FONT_HEX = _REPO / "source/platform/libraries/bitmap-font/font.hex"


def verify(stream, output, serial):
    for marker in (
        "scopes nested clips atomic snapshots stale and foreign offers passed",
        "movement overlap and exposure redrawn from retained content",
        "client fault spin flood and replacement preserved peer progress",
        "provider replacement reconnected both surviving clients",
    ):
        if "Cathedral compositor: " + marker not in serial:
            raise RuntimeError(f"Missing compositor evidence: {marker}")
    ppm = output / "display.ppm"
    png = output / "display.png"
    capture.command(stream, "screendump", {"filename": str(ppm)})
    tool = omega_tool.ensure_native_tool("qemu-runner")
    res = subprocess.run(
        [str(tool), "--verify-compositor-ppm", str(ppm.resolve()), str(_FONT_HEX.resolve()), str(png.resolve())],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
    )
    if res.returncode != 0:
        detail = (res.stderr or res.stdout).strip()
        raise RuntimeError(detail or f"Compositor scanout mismatch: {ppm}")
    print(f"PASS: compositor isolation/recovery markers and all 786432 scanout pixels; {png}")
