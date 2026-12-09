"""Shared QMP scanout reader helper used by F5 desktop test suites.

The standalone `--pointer-test` QMP driver lives in native pure-Omega
`tools/boot-harness-rs/qemu-runner/qmp_pointer_session.omg`.
"""
import capture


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
