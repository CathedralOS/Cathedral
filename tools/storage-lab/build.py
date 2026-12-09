#!/usr/bin/env python3
"""Build and cache the pure-Omega `tools/storage-lab` native host CLI."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
TOOL_DIR = Path(__file__).resolve().parent
BUILD_DIR = ROOT / 'build/storage-lab'

SHARED_DIRS = (
    ROOT / 'source/platform/libraries/blake3',
    ROOT / 'source/platform/libraries/storage-volume',
    ROOT / 'source/platform/libraries/storage-engine/format',
    ROOT / 'source/platform/libraries/content-layout',
    ROOT / 'source/platform/libraries/database-objects/format',
    ROOT / 'source/platform/contracts/storage',
)

_HARNESS_DIR = str(ROOT / 'tools/boot-harness-rs')
if _HARNESS_DIR not in sys.path:
    sys.path.append(_HARNESS_DIR)
import omega_tool


def ensure_binary():
    return omega_tool.ensure_native_package(
        TOOL_DIR,
        'storage-lab',
        extra_source_dirs=SHARED_DIRS,
        out_dir=BUILD_DIR,
    )


if __name__ == '__main__':
    print(ensure_binary())
