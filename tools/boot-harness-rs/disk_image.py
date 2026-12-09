"""Dedicated data disk; never attach a host block device or the firmware ESP here."""
from pathlib import Path
import subprocess

import omega_tool

SIZE = 4 * 1024 * 1024


def prepare(path, reset=False):
    tool = omega_tool.ensure_native_tool("disk-image")
    cmd = [str(tool), str(Path(path))]
    if reset:
        cmd.append("--reset")
    result = subprocess.run(
        cmd,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"disk-image failed (exit {result.returncode})")


def arguments(path):
    filename = str(path.resolve()).replace(",", ",,")
    return ["-device", "isa-ide,id=cathedral-ata,iobase=0x170,iobase2=0x376,irq=15",
            "-drive", f"if=none,id=cathedral-data,format=raw,cache=writeback,file={filename}",
            "-device", "ide-hd,drive=cathedral-data,bus=cathedral-ata.0,unit=0,serial=CATHEDRAL-LAB-DATA"]
