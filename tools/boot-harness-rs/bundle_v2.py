"""Thin wrapper over the pure-Omega CATHBND1 v2 packer (tools/boot-harness-rs/bundle-v2/).

Matches source/kernel/boot/uefi/interrupts/bundle_v2.omg byte-for-byte so the
pure-Omega UEFI kernel can boot any lab or desktop composition directly from
EFI/CATHEDRAL/BUNDLE.BIN without recompiling BOOTX64.EFI.
"""

from __future__ import annotations

import pathlib
import subprocess
import tempfile

import omega_tool

BUNDLE_MAGIC = b"CATHBND1"
BUNDLE_VERSION_V2 = 2


def _serialize_spec(env: dict[str, str]) -> str:
    lines: list[str] = []
    for key in sorted(env):
        if not key.startswith("CATHEDRAL_"):
            continue
        value = env[key]
        if value == "":
            continue
        if "\n" in value or "\r" in value or "\x00" in value:
            raise ValueError(f"invalid control character in {key}")
        lines.append(f"{key}={value}")
    return "\n".join(lines) + ("\n" if lines else "")


def pack_to_file(env: dict[str, str], out_path: pathlib.Path) -> None:
    """Pack a CATHEDRAL_* environment mapping into a CATHBND1 v2 bundle file via native Omega."""
    tool = omega_tool.ensure_native_tool("bundle-v2")
    spec_text = _serialize_spec(env)
    out = pathlib.Path(out_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cathedral-bundle-v2-") as tmp:
        spec_path = pathlib.Path(tmp) / "spec.env"
        spec_path.write_text(spec_text, encoding="utf-8")
        res = subprocess.run(
            [str(tool), str(spec_path), str(out)],
            cwd=omega_tool.REPO,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
    if res.returncode != 0:
        detail = (res.stderr or res.stdout).strip()
        raise ValueError(detail or "bundle-v2 packing failed")


def pack_from_env(env: dict[str, str]) -> bytes:
    """Serialize a CATHEDRAL_* environment dictionary into CATHBND1 v2 bundle bytes."""
    with tempfile.TemporaryDirectory(prefix="cathedral-bundle-v2-") as tmp:
        out = pathlib.Path(tmp) / "bundle.bin"
        pack_to_file(env, out)
        return out.read_bytes()
