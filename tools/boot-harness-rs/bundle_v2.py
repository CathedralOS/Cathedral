"""Pack CATHEDRAL_* launch composition environment into a CATHBND1 v2 binary bundle.

Matches source/kernel/boot/uefi/interrupts/bundle_v2.omg byte-for-byte so the
pure-Omega UEFI kernel can boot any lab or desktop composition directly from
EFI/CATHEDRAL/BUNDLE.BIN without recompiling BOOTX64.EFI.
"""

from __future__ import annotations

import pathlib
import struct

BUNDLE_MAGIC = b"CATHBND1"
BUNDLE_VERSION_V2 = 2
MAX_ENTRIES = 32
MAX_LAUNCHES = 30
MAX_EXECUTABLES = 30
MAX_LINKS = 32
DEFAULT_CHANNELS = 4

SPEC_FLAG_CLOCK = 1
SPEC_FLAG_FRAMEBUFFER = 2
SPEC_FLAG_KEYBOARD = 4
SPEC_FLAG_DISK = 8
SPEC_FLAG_DEVICE = 16


def _flag(env: dict[str, str], name: str) -> bool:
    raw = env.get(name, "0")
    if raw == "1":
        return True
    if raw in ("0", ""):
        return False
    raise ValueError(f"invalid boolean flag {name}={raw!r}")


def _u64(env: dict[str, str], name: str, default: int = 0) -> int:
    raw = env.get(name)
    if raw is None or raw == "":
        return default
    val = int(raw, 10)
    if not 0 <= val < (1 << 64):
        raise ValueError(f"{name} out of u64 range: {val}")
    return val


def _pack_task_spec(
    *,
    elf_entry: int,
    argument: int = 0,
    clock: bool = False,
    framebuffer: bool = False,
    keyboard: bool = False,
    disk: bool = False,
    has_device: bool = False,
    device_id: int = 0,
    private_pages: int = 0,
    shared_pages: int = 0,
    ipc_channels: int = 0,
    cpu_budget_us: int = 0,
    owner: int = 0,
    peer: int = 0,
) -> bytes:
    flags = 0
    if clock:
        flags |= SPEC_FLAG_CLOCK
    if framebuffer:
        flags |= SPEC_FLAG_FRAMEBUFFER
    if keyboard:
        flags |= SPEC_FLAG_KEYBOARD
    if disk:
        flags |= SPEC_FLAG_DISK
    if has_device:
        flags |= SPEC_FLAG_DEVICE
    return struct.pack(
        "<10Q",
        elf_entry,
        argument,
        flags,
        private_pages,
        shared_pages,
        ipc_channels,
        cpu_budget_us,
        owner,
        peer,
        device_id,
    )


def pack_from_env(env: dict[str, str]) -> bytes:
    """Serialize a CATHEDRAL_* environment dictionary into a CATHBND1 v2 bundle."""
    init_path = env.get("CATHEDRAL_INIT_ELF")
    if not init_path:
        raise ValueError("CATHEDRAL_INIT_ELF is required for CATHBND1 v2 bundle")

    launch_count = _u64(env, "CATHEDRAL_LAUNCH_COUNT", 0)
    exec_count = _u64(env, "CATHEDRAL_IMAGE_COUNT", 0)
    dynamic_tasks = _u64(env, "CATHEDRAL_DYNAMIC_TASKS", 0)
    if launch_count > MAX_LAUNCHES:
        raise ValueError(f"launch_count {launch_count} exceeds {MAX_LAUNCHES}")
    if exec_count > MAX_EXECUTABLES:
        raise ValueError(f"exec_count {exec_count} exceeds {MAX_EXECUTABLES}")
    if dynamic_tasks > MAX_LAUNCHES:
        raise ValueError(f"dynamic_tasks {dynamic_tasks} exceeds {MAX_LAUNCHES}")

    accounts = 1 + launch_count + dynamic_tasks
    raw_chan = env.get("CATHEDRAL_CHANNEL_LIMITS", "")
    if raw_chan:
        chan_limits = [int(x) for x in raw_chan.split(",") if x != ""]
    else:
        chan_limits = [DEFAULT_CHANNELS] * (1 + launch_count) + [0] * dynamic_tasks
    if len(chan_limits) != accounts:
        raise ValueError(f"channel limits length {len(chan_limits)} != accounts {accounts}")

    raw_cpu = env.get("CATHEDRAL_CPU_LIMITS", "")
    if raw_cpu:
        cpu_limits = [int(x) for x in raw_cpu.split(",") if x != ""]
    else:
        cpu_limits = [0] * accounts
    if len(cpu_limits) != accounts:
        raise ValueError(f"cpu limits length {len(cpu_limits)} != accounts {accounts}")

    links: list[tuple[int, int]] = []
    raw_links = env.get("CATHEDRAL_LINKS", "")
    for edge in (e for e in raw_links.split(",") if e):
        c_str, s_str = edge.split(":", 1)
        links.append((int(c_str), int(s_str)))
    if len(links) > MAX_LINKS:
        raise ValueError(f"link_count {len(links)} exceeds {MAX_LINKS}")

    # Deduplicate ELF images by content; entry 0 is reserved for CompositionRecord.
    elf_blobs: list[bytes] = []
    elf_index_by_bytes: dict[bytes, int] = {}

    def intern_elf(path_str: str) -> int:
        data = pathlib.Path(path_str).read_bytes()
        if not data:
            raise ValueError(f"empty ELF image: {path_str}")
        idx = elf_index_by_bytes.get(data)
        if idx is None:
            idx = 1 + len(elf_blobs)
            if idx >= MAX_ENTRIES:
                raise ValueError(f"unique ELF entries exceed {MAX_ENTRIES - 1}")
            elf_blobs.append(data)
            elf_index_by_bytes[data] = idx
        return idx

    init_entry = intern_elf(init_path)
    init_spec = _pack_task_spec(
        elf_entry=init_entry,
        argument=0,
        clock=_flag(env, "CATHEDRAL_INIT_CLOCK"),
        private_pages=_u64(env, "CATHEDRAL_INIT_PRIVATE_PAGES", 0),
        shared_pages=_u64(env, "CATHEDRAL_INIT_SHARED_PAGES", 0),
        ipc_channels=chan_limits[0],
        cpu_budget_us=cpu_limits[0],
    )

    launch_specs: list[bytes] = []
    for i in range(launch_count):
        prefix = f"CATHEDRAL_LAUNCH_{i}"
        entry_idx = intern_elf(env[f"{prefix}_ELF"])
        launch_specs.append(
            _pack_task_spec(
                elf_entry=entry_idx,
                argument=_u64(env, f"{prefix}_ARGUMENT", 0),
                clock=_flag(env, f"{prefix}_CLOCK"),
                framebuffer=_flag(env, f"{prefix}_FRAMEBUFFER"),
                keyboard=_flag(env, f"{prefix}_KEYBOARD"),
                disk=_flag(env, f"{prefix}_DISK"),
                private_pages=_u64(env, f"{prefix}_PRIVATE_PAGES", 0),
                shared_pages=_u64(env, f"{prefix}_SHARED_PAGES", 0),
                ipc_channels=chan_limits[1 + i],
                cpu_budget_us=cpu_limits[1 + i],
            )
        )

    exec_specs: list[bytes] = []
    for i in range(exec_count):
        prefix = f"CATHEDRAL_IMAGE_{i}"
        entry_idx = intern_elf(env[f"{prefix}_ELF"])
        arg = _u64(env, f"{prefix}_ARGUMENT", 0)
        exec_specs.append(struct.pack("<3Q", entry_idx, arg, 0))

    link_specs = [struct.pack("<2Q", c, s) for c, s in links]

    comp_header = struct.pack(
        "<4Q32s", launch_count, exec_count, len(links), dynamic_tasks, b"\x00" * 32
    )
    comp_record = b"".join([comp_header, init_spec, *launch_specs, *exec_specs, *link_specs])

    entries = [comp_record, *elf_blobs]
    entry_count = len(entries)
    dir_end = entry_count * 32

    cursor = (dir_end + 7) & ~7
    directory = bytearray()
    payload_body = bytearray(b"\x00" * (cursor - dir_end))
    for blob in entries:
        pad = (-cursor) & 7
        if pad:
            payload_body.extend(b"\x00" * pad)
            cursor += pad
        directory.extend(struct.pack("<4Q", 0, cursor, len(blob), 0))
        payload_body.extend(blob)
        cursor += len(blob)

    payload = bytes(directory) + bytes(payload_body)
    assert len(payload) == cursor
    # Header matches esp_bundle.omg:
    #   hdr[0] = "CATHBND1", hdr[1] = version (2), hdr[2] = payload_size, hdr[3] = entry_count
    header = struct.pack(
        "<8s3Q32s", BUNDLE_MAGIC, BUNDLE_VERSION_V2, len(payload), entry_count, b"\x00" * 32
    )
    return header + payload
