# Omega UEFI boot qualification

Cathedral's pure-Omega UEFI kernel compiles directly onto `uefi_x86_64::PhysicalEntry`
with domain-gated freestanding firmware table views, a three-state linear
`EfiBootSession`, a transaction-bound `EfiMemoryMapSnapshot`, live UEFI GOP
framebuffer discovery (`LocateProtocol` / `QueryMode` / `SetMode` 1024x768 RGB/BGR),
full-UEFI-map `BootMemory` + reclaiming `FrameAllocator` initialization, live
PE32+ W^X kernel-section parsing (`pe_image_parse_header` over the running
image's 4 KiB header page) + huge-page W^X page-table splitting (`pt_inherited_copy`
preserving PAT) & `boot_policy` layout checks, **persistent W^X kernel page-table
activation** (`wx_activation.omg`: 48-page / 192 KiB `WxTablePoolStorage` cloning
the live firmware hierarchy, splitting 1 GiB / 2 MiB huge leaves covering the
relocated PE32+ image into strict W^X 4 KiB pages, hardening all non-image
mappings supervisor-only NX, self-verifying, and switching `CR3` persistently),
a live 7-entry Ring-0/Ring-3 GDT (`0x2b`/`0x33` user descriptors, GDTR limit 55),
checked x86-64 `iretq`/`sysretq` privilege-exit primitives, live hardware
`fxsave64`/`fxrstor64` round-trip over 16-byte-aligned `LayoutStorage`
(`FX ready`), and a direct typed continuation into `|kernel_memory|::start`.
Under real QEMU/OVMF, it exits UEFI firmware, validates the handed-off GOP
framebuffer, populates the full physical memory map and exercises bitmap frame
reclamation, parses its own relocated PE32+ sections, switches `CR3`
persistently onto strict 4 KiB W^X kernel page tables (`W^X active`), activates
its 7-entry Ring-3 GDT/TSS and kernel selectors under those W^X tables, executes
a live hardware `fxsave64`/`fxrstor64` round-trip, retains its memory roots,
W^X table pool, and post-exit handles, installs all 33 exception and timer IDT
entries, prints all 24 ordered boot milestones, and wakes ordinary kernel code
eight times from hardware timer interrupts under persistent W^X enforcement.
This qualifies a single-CPU kernel boot milestone; general scheduling, live
Ring-3 trap-return execution, a desktop, SMP, and real hardware are still
unfinished.

## Persistent W^X kernel page-table activation (`W^X active`), 2026-12-06 UTC

Omega `23cc6c4c6a` (post-`CathedralOS/Omega#9500`, `#9572`, and `#9660`) compiled
the 170-file [UEFI boot kernel](../../source/kernel/boot/uefi/build.omg)
end-to-end (2,481 lowered machines, 34 emitted native bodies, 41,335,594 Psi
bytes) into a fresh **18,698,752-byte** x86-64 PE32+ EFI application
(`BOOTX64.EFI`, SHA-256:
`57134c0237288b5c629b3e0877ee51d82bb5414abfbd9bce21abb6f0af8ed828`;
`SizeOfImage = 0x27e9000` / 39.91 MiB: PE header RO+NX `0x0..0x1000`, `.text`
RX `0x1000..0x11c7000`, `.rdata` RO+NX `0x11c7000..0x11d7000`, `.bss` + private
stack RW+NX `0x11d7000..0x27e9000`).

New live kernel subsystems exercised on real QEMU/OVMF:

- [wx_pool_storage.omg](../../source/kernel/boot/policy/storage/wx_pool_storage.omg)
  and [wx_table_access.omg](../../source/kernel/boot/uefi/memory/access/wx_table_access.omg):
  define a 48-page (192 KiB, 4 KiB-aligned) `WxTablePoolStorage` layout and
  external read/write `WxTablePoolView` over `HardwareTableMemory` (covering up
  to 88 MiB of W^X-split kernel image; verified by the `storage-layout` canary).
- [wx_activation.omg](../../source/kernel/boot/uefi/lab/memory/mapping/wx_activation.omg),
  [mapping.omg](../../source/kernel/boot/uefi/lab/memory/mapping/mapping.omg),
  and [main.omg](../../source/kernel/boot/uefi/lab/memory/main.omg):
  after `Mapping checked`, carves the 48-page aligned `Extent in Granted & Vacant`
  pool from `padding.tail`, clones the live firmware paging hierarchy along every
  path intersecting `KernelImage`, splits 1 GiB / 2 MiB huge leaves covering
  `[image_base, image_base + image_size)` into strict W^X 4 KiB pages (preserving
  PAT bit 12 -> bit 7), marks all non-image entries supervisor-only NX,
  self-verifies the PE header (RO+NX), `.text` (RX), and `.bss` (RW+NX) 4 KiB
  leaves inside the pool, re-verifies `CR0.WP` + `EFER.NXE` + `IA32_PAT[0]=WB`,
  executes persistent `mov cr3, wx_root` without restoring firmware tables,
  independently re-reads `CR3` in `main.omg`, emits `W^X active` (24th ordered
  milestone), and retains the live W^X pool forever through `GDT checked`,
  `TSS checked`, `Segments ready`, `FX ready`, IDT publication, and all 8 timer
  wakes.

| Input or result | Size / identity or SHA-256 |
| --- | --- |
| Omega commit | `23cc6c4c6a` (post-`#9572`, `#9660`) |
| Compiler executable (`omega`, dev opt-level 1) | 198,106,312 bytes · `f217be2787c417a35f2837242d71de04b4dea0afcf908f8a691b8decc1d1e547` |
| Canonical `terminal_wx.psi` (format 321, vocab 143) | 45,098,734 bytes · `97e98ec0b1c31f2487f67d938cd9d931927aae73d996e0f8948696021e93c251` |
| Psi manifest | `495177ba606dd6130d6065a93e72d005c5c7e6aefecbfd160b37fed59441af57` |
| Semantic fingerprint (`MachineId(1)`, `OperationId(37)`) | `ecd7ccb7514b76bafb11d55df81508b4515fd76f8757ce6c6094b5153ed1d6de` |
| Reviewed `environment.md` | `7e5a2a62e76988e15a26f3cfc7e08f41c6f5f35f7b32e79f9ee24f1695192bb3` |
| Bootstrap condition (`OMGINST1`, 200 bytes) | `66efb90973a422aef07212062a56dc1c9f61e514b3e4085aca3338e233042a29` |
| Interrupt-delivery condition (`OMGINST1`, 201 bytes) | `4c52331482d59c3876f0304037fd4206b1ca81bbbe80622dccc2304bcea712e4` |
| Fresh kernel `BOOTX64.EFI` | 18,698,752 bytes · `57134c0237288b5c629b3e0877ee51d82bb5414abfbd9bce21abb6f0af8ed828` |
| OVMF combined firmware (`/usr/share/ovmf/OVMF.fd`) | 4,194,304 bytes · `7104ea759145e347d036a48045c38a7c24fb8885b314a9366f61e5b682429186` |
| QEMU emulator | `QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)` (`q35`, `-cpu qemu64,+nx`, `-m 256M`, `-smp 1`, TCG) |
| Observed `serial.log` | 670 bytes · `0af5ac25e6bdc675723be75ee7bc02f34b997f7f538fef1b9111d92fb1003244` |

Under QEMU/OVMF (`150`s TCG budget), the fresh image passed
`tools/boot-harness/run.py::check_boot_output`, observing all 24 ordered boot
milestones and eight advancing timer wakes executing live under the persistent
W^X page tables:

```text
BdsDxe: loading Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
BdsDxe: starting Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
Hello from Omega
Owned 124 MiB
Boot map ready
Kernel entered
GOP ready
Frames ready
Image ready
Policy ready
Memory split
Memory checked
Memory paired
Page ready
Tables ready
CPU checked
Root located
Root read
Tables retained
Mapping retired
Mapping checked
W^X active
GDT checked
TSS checked
Segments ready
FX ready
........Timer wakes 8
```

On the same compiler (`23cc6c4c6a`):
- `python3 tools/boot-harness/policy_test.py` passed all 8/8 hosted boot policy suites (including the 9-layout `storage-layout` canary covering `WxTablePoolStorage` 196,608 B / align 4096) in both Psi (`Psi exit 0`) and native `linux_x86_64`.
- `python3 -m unittest discover -s tools/boot-harness -p "test_*.py"` passed 29/29 (including `test_wx_report_requires_complete_ordered_activation`).
- `python3 tools/source-layout/check.py` passed (`630 Omega and 36 Rust package edges`).
- `cargo test --locked` inside `source-rs/` passed.

## Live 7-entry Ring-3 GDT, checked privilege exits, and hardware `fxsave64`/`fxrstor64` round-trip, 2026-12-06 UTC

Omega `23cc6c4c6a` (post-`CathedralOS/Omega#9500`, `#9572`, and `#9660`) compiled
the 167-file [UEFI boot kernel](../../source/kernel/boot/uefi/build.omg)
end-to-end (2,302 lowered machines, 34 emitted native bodies, 34,798,511 Psi
bytes) into a fresh **16,727,552-byte** x86-64 PE32+ EFI application
(`BOOTX64.EFI`, SHA-256:
`ca91bfe5db9d343ba2f4ead25a632f387be70229a5218d97cb3f3c52fefe8c78`).

New live kernel subsystems exercised on real QEMU/OVMF:

- [task_state.omg](../../source/kernel/arch/isa/x86_64/interrupts/task_state.omg),
  [selectors.omg](../../source/kernel/arch/isa/x86_64/interrupts/selectors.omg),
  and [registrar.omg](../../source/kernel/boot/uefi/runtime/interrupts/registrar.omg):
  expanded `TaskStateStorage.gdt` from 5 to 7 entries (`[u64; 7]`, GDTR limit 55),
  installing live Ring-3 code (`0x2b` = `0x00AFFB000000FFFF`) and Ring-3 data
  (`0x33` = `0x00CFF3000000FFFF`) descriptors alongside kernel `0x08`/`0x10` and
  64-bit TSS `0x18`, verified through `TaskRegisterControl::activate::<7>`,
  `CodeSegmentControl::reload::<7>`, `DataSegmentControl::reload::<7>`, and
  `X86StaticInterruptScope::run::<..., 7>`.
- [fx_state.omg](../../source/kernel/arch/isa/x86_64/interrupts/fx_state.omg):
  defines a 16-byte-aligned 512-byte `FxSaveStorage` (`LayoutStorage<FxSaveArea,
  FxSaveAreaLayout>`, `align: 16`) and `verify_fx_state_roundtrip() -> bool
  reaches none`, executing checked `fxsave64 @mutable saved.bytes` and
  `fxrstor64 @saved.bytes` after `Segments ready`, verifying non-zero hardware
  x87 FCW / SSE MXCSR bytes before emitting `FX ready`.
- [privilege_exit.omg](../../source/kernel/arch/isa/x86_64/interrupts/privilege_exit.omg):
  adds checked x86-64 `enter_user_iretq`, `enter_kernel_iretq`,
  `enter_user_sysretq`, and `try_enter_user_context_iretq` primitives over the
  installed `0x2b`/`0x33` Ring-3 GDT selectors and `IA32_STAR`/`IA32_LSTAR` MSR
  proof obligations.

| Input or result | Size / identity or SHA-256 |
| --- | --- |
| Omega commit | `23cc6c4c6a` (post-`#9572`, `#9660`) |
| Compiler executable (`omega`, dev opt-level 1) | 198,106,312 bytes · `f217be2787c417a35f2837242d71de04b4dea0afcf908f8a691b8decc1d1e547` |
| Canonical `terminal_fx.psi` (format 321, vocab 143) | 38,447,833 bytes · `8a53ce5d5f6ee54ec775e20fb98e2380c1e89b1620848c41f0c49ef845b789ce` |
| Semantic fingerprint (`MachineId(1)`, `OperationId(37)`) | `837ef27d2d65882b19c4d2d1b3e1f469b04020b87f99fe82c52503e5a4b08e3b` |
| Reviewed `environment.md` | `7e5a2a62e76988e15a26f3cfc7e08f41c6f5f35f7b32e79f9ee24f1695192bb3` |
| Bootstrap condition (`OMGINST1`, 200 bytes) | `5278429ac1fca05f40bc843928968ba3d9383c459ec42b583017cd0ad616a7aa` |
| Interrupt-delivery condition (`OMGINST1`, 201 bytes) | `a64624774bca04181e008b6447e4b6326394aae8c5378a88b919d69751719e1e` |
| Fresh kernel `BOOTX64.EFI` | 16,727,552 bytes · `ca91bfe5db9d343ba2f4ead25a632f387be70229a5218d97cb3f3c52fefe8c78` |
| OVMF combined firmware (`/usr/share/ovmf/OVMF.fd`) | 4,194,304 bytes · `7104ea759145e347d036a48045c38a7c24fb8885b314a9366f61e5b682429186` |
| QEMU emulator | `QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)` (`q35`, `-smp 1`, TCG) |
| Observed `serial.log` | 657 bytes · `dc37f2e8fd37b8e0ac2a72b2969dd162a52c77016f9a1d304502cf7097cda614` |
| Fresh `--firmware-arrival` `BOOTX64.EFI` | 3,584 bytes · `6b640ef03bf0bfc278a3f3e86e9ceea230d4a52059f00d1c9c95ce9f5626eb35` |

Under QEMU/OVMF (`120`s TCG budget; 60s expired mid-`Tables retained` on 2 vCPUs),
the fresh image passed `tools/boot-harness/run.py::check_boot_output`, observing
all 23 ordered boot milestones and eight advancing timer wakes on COM1:

```text
BdsDxe: loading Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
BdsDxe: starting Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
Hello from Omega
Owned 36 MiB
Boot map ready
Kernel entered
GOP ready
Frames ready
Image ready
Policy ready
Memory split
Memory checked
Memory paired
Page ready
Tables ready
CPU checked
Root located
Root read
Tables retained
Mapping retired
Mapping checked
GDT checked
TSS checked
Segments ready
FX ready
........Timer wakes 8
```

On the same compiler (`23cc6c4c6a`):
- `python3 tools/boot-harness/run.py --firmware-arrival --timeout 20` passed (`EFI_NOT_READY`).
- `python3 tools/boot-harness/policy_test.py` passed all 8/8 hosted boot policy suites (`root-geometry`, `paging-profile`, `firmware-root`, `table-walk`, `table-clone`, `handoff-storage`, `inactive-tables`, `storage-layout`) in both Psi (`Psi exit 0`) and native `linux_x86_64`.
- `python3 -m unittest discover -s tools/boot-harness -p "test_*.py"` passed 28/28 (including `test_fx_report_requires_complete_ordered_round_trip`).
- `python3 tools/source-layout/check.py` passed (`630 Omega and 36 Rust package edges`).
- `cargo test --locked` inside `source-rs/` passed (all host Rust policy and contract tests green).

## Live PE32+ W^X kernel-section parsing and page-table/boot-layout policy, 2026-12-05 UTC

Omega `15bfb948b0` compiled the 159-file [UEFI boot kernel](../../source/kernel/boot/uefi/build.omg)
end-to-end (1,319 lowered machines, 34 emitted native bodies, 32,113,944 Psi bytes)
into a fresh **15,782,400-byte** x86-64 PE32+ EFI application (`BOOTX64.EFI`,
SHA-256: `a1856ba14a72797c46b666fe50b39b0d439b977c077ca09f29ac1c296e40429d`).

New live kernel subsystems exercised on real QEMU/OVMF:

- [pe_image.omg](../../source/kernel/core/memory/pe_image.omg): added
  `pe_image_parse_header(bytes, base, full_image_bytes)` (with `pe_image_parse`
  delegating to it) to validate a relocated PE32+ image from a bounded 4 KiB
  header prefix against UEFI `LoadedImage.image_size`.
- [lab/memory/image_policy.omg](../../source/kernel/boot/uefi/lab/memory/image_policy.omg):
  snapshots the running kernel's own 4 KiB PE32+ header page through the read-only
  `FirmwareMemory` profile, unpacks and parses its relocated sections (`.text` RX,
  `.rdata` RO, `.bss` RW) into `KernelState.kernel_image`, verifies strict W^X
  and RO/NX header permissions (`Image ready`), then checks
  `cathedral_arch::boot_policy` (`boot_layout_geometry`, `boot_layout_tss_stacks`,
  `cathedral_user_selectors`, and `cathedral_idt_gate_policy`) and runs
  `cathedral_kernel_memory::page_tables::pt_inherited_copy` over a 2 MiB
  firmware-style RWX+PAT huge leaf covering the live image base and `.text` base,
  verifying via `pt_translate` that the split 4 KiB leaves enforce RO+NX+PAT on
  the PE header and RX+PAT on `.text` (`Policy ready`).

| Input or result | Size / identity or SHA-256 |
| --- | --- |
| Omega commit | `15bfb948b0` |
| Compiler executable (`omega`, dev opt-level 1) | 192,826,456 bytes · `e4b91f878e60696dc74b63691c73fb1640a6ae13772f388c7f7e0bf7bb88cd91` |
| Canonical `terminal-m2.psi` (format 321, vocab 143) | `255e43826514726e2a667d20903c428e24b79a5ac967fb1d9f2bff171e8189e3` |
| Semantic fingerprint (`MachineId(1)`, `OperationId(37)`) | `70243635c97e26fa0c2aad22a425d35dd7e986177abcb9ac8c6d9b3fe947ca01` |
| Reviewed `environment.md` | `cd7c126a917a5f9bc7442671e0bcaaf81f9d92a67c6ac9d61d385d012e0f4452` |
| Bootstrap condition (`OMGINST1`, 206 bytes) | `931f43ec516f565f7fb0b02b13b3756550ed43b0ec6789be2296337b19aa2ead` |
| Interrupt-delivery condition (`OMGINST1`, 207 bytes) | `31ebaa55b5b8b3a3b260def7394802addc2477e6f1e73625cfa3d798259198f5` |
| Fresh kernel `BOOTX64.EFI` | 15,782,400 bytes · `a1856ba14a72797c46b666fe50b39b0d439b977c077ca09f29ac1c296e40429d` |
| OVMF combined firmware (`/usr/share/ovmf/OVMF.fd`) | 4,194,304 bytes · `7104ea759145e347d036a48045c38a7c24fb8885b314a9366f61e5b682429186` |
| QEMU emulator | `QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)` (`q35`, `-smp 1`, TCG) |
| Observed `serial.log` | 647 bytes · `c559c2bea8ab337a3a67f4a4dacecea2dbb44aa9e77e86d4598bf76307dc143d` |

`python3 tools/boot-harness/run.py --smoke --timings --timeout 60` passed on the
fresh image, observing all 22 ordered boot milestones and eight advancing timer
wakes on COM1:

```text
BdsDxe: loading Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
BdsDxe: starting Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
Hello from Omega
Owned 36 MiB
Boot map ready
Kernel entered
GOP ready
Frames ready
Image ready
Policy ready
Memory split
Memory checked
Memory paired
Page ready
Tables ready
CPU checked
Root located
Root read
Tables retained
Mapping retired
Mapping checked
GDT checked
TSS checked
Segments ready
........Timer wakes 8
```

On the same compiler (`15bfb948b0`):
- `tools/ports/kernel-memory` (including positive and negative twins for `pe_image_parse_header`) passed both Psi (`Psi exit 0`) and native `linux_x86_64` execution.
- `python3 -m unittest discover -s tools/boot-harness -p "test_*.py"` passed 27/27.
- `python3 tools/source-layout/check.py` passed (`630 Omega and 43 Rust package edges`).

## Live GOP framebuffer discovery and full-map reclaiming `FrameAllocator`, 2026-12-05 UTC

Omega `15bfb948b0` compiled the 153-file [UEFI boot kernel](../../source/kernel/boot/uefi/build.omg)
end-to-end (1,160 lowered machines, 34 emitted native bodies, 30,882,260 Psi bytes)
into a fresh **15,666,688-byte** x86-64 PE32+ EFI application (`BOOTX64.EFI`,
SHA-256: `313a40149ec88d0ae51e0a2a0643860818e713391bff0e747c35046ac5af26e6`).

New live kernel subsystems exercised on real QEMU/OVMF:

- [firmware/gop.omg](../../source/kernel/boot/uefi/firmware/gop.omg): opens a
  domain-gated freestanding view of Boot Services `LocateProtocol` (offset 320),
  locates `EFI_GRAPHICS_OUTPUT_PROTOCOL` (`9042a9de-23dc-4a38-96fb-7aded080516a`),
  scans up to 64 firmware modes via `QueryMode` (freeing each firmware-allocated
  info buffer with `FreePool`), selects a 1024x768 RGB/BGR mode via `SetMode`,
  validates the resulting mode against `|framebuffer|::is_valid`, and releases
  every temporary freestanding extent before `GetMemoryMap`/`ExitBootServices`.
- [handoff/handoff.omg](../../source/kernel/boot/uefi/handoff/handoff.omg) and
  [handoff_storage.omg](../../source/kernel/boot/policy/storage/handoff_storage.omg):
  bumped `BootHandoff` to version 2 (`65,656` bytes), adding the 6-word
  `framebuffer` descriptor (`physical`, `bytes`, `width`, `height`, `stride`,
  `format`) covered by the copy-integrity checksum.
- [lab/memory/frames.omg](../../source/kernel/boot/uefi/lab/memory/frames.omg):
  post-exit verifies the handed-off framebuffer into `KernelState.framebuffer`
  (`GOP ready`), ingests every descriptor from the saved final UEFI memory map
  into `cathedral_kernel_memory`'s `BootMemory` (marking any overlap with the
  running kernel image or initial storage as `Reserved`), initializes
  `KernelState.frames` (`FrameAllocator`), exercises bootstrap bump allocation,
  transitions into reclaiming bitmap mode, verifies `PermanentFrame` refusal,
  disjoint allocation, `Ok` + `AlreadyFree` double-release rejection, and frame
  reallocation (`Frames ready`).

| Input or result | Size / identity or SHA-256 |
| --- | --- |
| Omega commit | `15bfb948b0` |
| Compiler executable (`omega`, dev opt-level 1) | 192,826,456 bytes · `e4b91f878e60696dc74b63691c73fb1640a6ae13772f388c7f7e0bf7bb88cd91` |
| Canonical `terminal.psi` (format 321, vocab 143) | `4ac6f4c7bf167756f24c07323afea337d0d86ec2e845017bfcfc11d162ea53a1` |
| Semantic fingerprint (`MachineId(1)`, `OperationId(37)`) | `88012ef2e08dc4ad31fa5aa768a10bb3235c9c57217f35bb4b6c70fb0cb97b7f` |
| Reviewed `environment.md` | `cd7c126a917a5f9bc7442671e0bcaaf81f9d92a67c6ac9d61d385d012e0f4452` |
| Bootstrap condition (`OMGINST1`, 198 bytes) | `d6e8b6f324e91a196c966f52cef1e70ca4c2a9be0041a2237ee340c059c09802` |
| Interrupt-delivery condition (`OMGINST1`, 199 bytes) | `0420549fabea8e8dce37babd12b895e602d70f3f79dfe3352adadbb5a2f1b66b` |
| Fresh kernel `BOOTX64.EFI` | 15,666,688 bytes · `313a40149ec88d0ae51e0a2a0643860818e713391bff0e747c35046ac5af26e6` |
| OVMF combined firmware (`/usr/share/ovmf/OVMF.fd`) | 4,194,304 bytes · `7104ea759145e347d036a48045c38a7c24fb8885b314a9366f61e5b682429186` |
| QEMU emulator | `QEMU emulator version 8.2.2 (Debian 1:8.2.2+ds-0ubuntu1.18)` (`q35`, `-smp 1`, TCG) |
| Observed `serial.log` | 620 bytes · `98c11d9fa489a1178c713af40ee291c8d563749f236cdbaf166db83162286e02` |
| Fresh `--firmware-arrival` `BOOTX64.EFI` | 4,096 bytes · `c3c16ae333197abe42b373f2191988951fb4fb5006ba9cabe4274713e39583b3` |

`python3 tools/boot-harness/run.py --smoke --timings --timeout 60` passed on the
fresh image, observing all 20 ordered boot milestones and eight advancing timer
wakes on COM1:

```text
BdsDxe: loading Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
BdsDxe: starting Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
Hello from Omega
Owned 36 MiB
Boot map ready
Kernel entered
GOP ready
Frames ready
Memory split
Memory checked
Memory paired
Page ready
Tables ready
CPU checked
Root located
Root read
Tables retained
Mapping retired
Mapping checked
GDT checked
TSS checked
Segments ready
........Timer wakes 8
```

On the same compiler (`15bfb948b0`):
- `python3 tools/boot-harness/run.py --firmware-arrival --timeout 20` passed (`EFI_NOT_READY`).
- All eight hosted boot policy fixtures (`python3 tools/boot-harness/policy_test.py`) passed both Psi (`Psi exit 0`) and native `linux_x86_64` execution, including the updated 65,656-byte `storage-layout` and v2 framebuffer `handoff-storage` checks.
- `python3 -m unittest discover -s tools/boot-harness -p "test_*.py"` passed 26/26.
- `python3 tools/source-layout/check.py` passed (`630 Omega and 43 Rust package edges`).
- `cargo test --locked` in `source-rs/` passed.

## Direct `uefi_x86_64::PhysicalEntry` full kernel boot, 2026-12-05 UTC

Omega `f922325d1485b47390f21e019fb7a97931f51724` (including
`CathedralOS/Omega#9053` `FREESTANDING-TABLE-VIEWS`, `#9066`, `#9151`, `#9157`,
and `#9169`) compiled the migrated 148-file [UEFI boot kernel](../../source/kernel/boot/uefi/build.omg)
end-to-end in **99.702 seconds** (958 lowered machines, 34 emitted native bodies,
28,938,125 Psi bytes) into a fresh **15,078,400-byte** x86-64 PE32+ EFI
application (`BOOTX64.EFI`, SHA-256:
`819fad0cd244239ca180d0ba4e6b6499825b0be9b5123509c9155c53b4b8002d`).

`source/kernel/boot/uefi/` no longer uses `ProgramStorageEntry`, `UefiPhysicalEntry`,
`ProgramEntry`, raw `MapKey`, or `'firmware` table borrows:

- `|main|::efi_main` binds directly to `uefi_x86_64::PhysicalEntry`, receiving
  `EfiBootSession in Active` and `@EfiSystemTable in FirmwareArrival`.
- `firmware/services.omg` opens domain-gated `Extent in Granted` freestanding
  table views via `|access|::view_extent` for `con_out`, `boot_services`
  (validated through `EfiTableHeaderAccess` before calling Boot Services),
  `runtime_services`, and `LoadedImage`, with `FunctionFieldBinding` provenance
  verified in Native 01 binding.
- `firmware/ownership/ownership.omg` drives the linear `EfiBootSession`
  (`Active` -> optional single `ExitRetry` -> `BootServicesExited`) over a
  transaction-bound `EfiMemoryMapSnapshot` (`Acquired` -> `Finalized`), verifies
  `EfiPostExitSystemTable`, claims the selected physical RAM extent via
  `claim_post_exit_ram_extent` (`CathedralPostExitRamProvider`), retains
  `EfiRuntimeServicesSession in PhysicalMode` (with the one-shot linear
  `set_virtual_address_map` phase boundary wired in `relocate_runtime_services`),
  and directly calls `|kernel_memory|::start(image, initial_storage)`.
- `TimerEventLoop::run` and `BootstrapInterruptRegistrar::install` declare
  explicit `|assembly|::InterruptControl` reach for post-publication `sti; hlt`,
  and `PicTimerAcknowledgement::complete` is crash-free.

| Input or result | Size / identity or SHA-256 |
| --- | --- |
| Omega commit | `f922325d1485b47390f21e019fb7a97931f51724` |
| Compiler executable (`omega.exe`) | 140,915,200 bytes · `dcb1303e77a24ac2c9e79368013dd13c588388591e6d8215abba0e730e176dbd` |
| Canonical `terminal.psi` (vocab 143) | `de4941b32dd06ab41850ac48ada7a9583d8125fd5633fbabeef8543e30171f08` |
| Semantic fingerprint (`MachineId(1)`, `OperationId(37)` in `MachineId(12)`) | `b9cf29484d476fff87b25617c0e8299a673337cf2c41033d57d87a73a6bdce3e` |
| Reviewed `environment.md` | `ae6fd6e6c8408517fa3b1f9ffe916feabd46eb57430b37a6c652569b931396fe` |
| Bootstrap condition (`OMGINST1`) | `75eed9e2689c8f787fc8ab07d721677998a3655d0f59c6dd8f8db7c125f5d7ed` |
| Interrupt-delivery condition (`OMGINST1`) | `6d3b13379e7ffc9b6177452182af5aa98e93822ca1fec7298737e4c1227ad093` |
| Fresh kernel `BOOTX64.EFI` | 15,078,400 bytes · `819fad0cd244239ca180d0ba4e6b6499825b0be9b5123509c9155c53b4b8002d` |
| OVMF code (`edk2-x86_64-code.fd`) | 3,653,632 bytes · `33090cc07675baa5190d9f1e84bf5176b33bcbfa9bacac522961150cdb6dbb2a` |
| QEMU emulator | `QEMU emulator version 11.0.50 (v11.0.0-12631-g54e84cdc7a)` (`q35`, `-smp 1`, TCG) |
| Observed `serial.log` | 595 bytes · `14793ddd7c84194c4f9a6b7d441b52734a4233d64bfee4200946f753ce16c9c6` |
| Fresh `--firmware-arrival` `BOOTX64.EFI` | 4,096 bytes · `c3c16ae333197abe42b373f2191988951fb4fb5006ba9cabe4274713e39583b3` |

`python tools/boot-harness/run.py --smoke --timings --timeout 60` passed on the
fresh image, observing all 18 ordered boot milestones and eight advancing timer
wakes on COM1:

```text
BdsDxe: loading Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
BdsDxe: starting Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
Hello from Omega
Owned 34 MiB
Boot map ready
Kernel entered
Memory split
Memory checked
Memory paired
Page ready
Tables ready
CPU checked
Root located
Root read
Tables retained
Mapping retired
Mapping checked
GDT checked
TSS checked
Segments ready
........Timer wakes 8
```

On the same compiler (`f922325d1485b`):
- `python tools/boot-harness/run.py --firmware-arrival --timeout 20` passed (`EFI_NOT_READY`).
- All eight hosted boot policy fixtures (`python tools/boot-harness/policy_test.py`) passed both Psi (`Psi exit 0`) and native `windows_x86_64` execution.
- `python -m unittest discover -s tools/boot-harness -p "test_*.py"` passed 25/25.
- `python tools/source-layout/check.py` passed (`629 Omega and 43 Rust package edges`, down from 630 after removing the legacy `contracts/uefi/firmware` edge from `source/kernel/boot/uefi/build.omg`).
- `cargo test -j 6 --locked` in `source-rs/` passed.

## Direct `uefi_x86_64::PhysicalEntry` on current Omega, 2026-12-04 UTC

Omega `5c002ccf75663b89d55b87967f5bd4f639aa236d` (including `CathedralOS/Omega#8492`)
built the migrated [firmware-arrival fixture](../../tools/boot-harness/firmware-arrival/main.omg)
bound directly to `uefi_x86_64::PhysicalEntry` (no `UefiPhysicalEntry` adapter or dummy
`ProgramEntry` continuation) as a 4,096-byte x86-64 PE32+ EFI application (SHA-256:
`9d1d47aea52e616fd713ef6d6232876e214ac1485a864e89568e5d7d41c78fc6`).
QEMU 11.0.50 booted that image on Q35 with one CPU using OVMF (code SHA-256:
`33090cc07675baa5190d9f1e84bf5176b33bcbfa9bacac522961150cdb6dbb2a`).

`efi_main` received `EfiBootSession in Active` and `@EfiSystemTable in FirmwareArrival`,
validated the System Table header, revision, CRC, and nonzero `boot_services` and
`console_out` pointers, and consumed the linear session via `return_to_firmware` into
`EfiReturn in PreExitReturn`. OVMF reported the expected `EFI_NOT_READY` status for the
booted disk:

```text
BdsDxe: starting Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
BdsDxe: failed to start Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0): Not Ready
```

All eight hosted boot policy fixtures (`tools/boot-harness/policy_test.py`) also passed
both Psi (`Psi exit 0`) and native `windows_x86_64` execution on the same compiler.

Migrating the full 18-milestone + 8-timer-wake boot kernel in `source/kernel/boot/uefi/`
onto `uefi_x86_64::PhysicalEntry` remains blocked on Omega's ratified
`FREESTANDING-TABLE-VIEWS` work (`CathedralOS/Omega#8537`) to turn `system_table.console_out`
and `system_table.boot_services` into checked views accepted by `FunctionFieldBinding`:

- Stage 05 placed accessors currently reject observing `address` function-pointer fields
  (`placed accessor scalar has no fixed width`) and nested `CLayout<EfiTableHeader>`
  fields under `FieldAccess::External` (`placed structural value requires stable storage`),
  while `|access|::view_extent` rejects observation-free `AccessPlan` views.
- Native binding verification (`function_field.rs::check_table_issuers`) does not yet
  trace `FunctionFieldBinding` table provenance through `|access|::view_extent` over a
  domain-gated `Extent in Granted` derived from `EfiSystemTable in FirmwareArrival`.

## Physical entry on current Omega, 2026-11-28 UTC

Omega `115110a7f27762f672e95686aca36d03cfb464f6` built the
[firmware-arrival fixture](../../tools/boot-harness/firmware-arrival/main.omg)
as a 4,096-byte x86-64 PE32+ EFI application (SHA-256:
`c0285cd271338b08b1faa6b1dfc8aced5ddc94f02e08ae05a2a1681fdfec2005`).
QEMU 10.0.13 booted that image on Q35 with one CPU using OVMF (code SHA-256:
`624e06de18b4fa535e90db7160d00d3d07d206422b89999bf1e27d920264e4e0`).

The entry checked the System Table signature, minimum revision, header size,
reserved field, CRC, and nonzero Boot Services and console pointers, then
returned. The OVMF serial log identified the disk and printed the status
returned after those checks passed:

```text
BdsDxe: starting Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0)
BdsDxe: failed to start Boot0001 "UEFI QEMU HARDDISK QM00001 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x0,0xFFFF,0x0): Not Ready
```

Reproduce with `python3 tools/boot-harness/run.py --firmware-arrival` (run here
with `--timeout 90`). The image returns before calling any firmware service,
taking storage, or installing interrupts. The kernel timer receipt below comes
from its earlier recorded revision.

## Dependency build and timer boot, 2026-11-08 UTC

The final dependency update checked ten packages and published the reviewed
lock, dropping 226 obsolete hosted callable/supply rows, keeping 20 policy rows,
and adding no new grants. The new interrupt package uses checked Omega code and
existing hardware permissions. Cathedral's boot source stayed unchanged while
general compiler bugs were fixed.

Those compiler fixes landed on Omega main in
[#2049](https://github.com/CathedralOS/Omega/pull/2049),
[#2113](https://github.com/CathedralOS/Omega/pull/2113), and
[#2117](https://github.com/CathedralOS/Omega/pull/2117). The compiler was built
from submitted source `b19e1c2aff703f55651e348f02c710af6d7e15ac`, published by
#2117 as `59eb7bb4562ea2bce7367a8250bb9b22eeff5538`. Its optimized,
uninstrumented CLI finished the native build in **661.117 seconds** with
unchanged inputs and no resource stop (peak process-tree memory: **21.319 GB**;
source checking: 509.068 seconds; Terminal lowering: 57.592 seconds). These are
host build numbers, not guest boot times.

The 17,024,000-byte PE image matches the earlier R13 image byte for byte,
closing the pending dependency-build check. The current program and conditions
have these hashes:

| Input or result | SHA-256 or identity |
| --- | --- |
| Compiler executable | `b63cf6471a994cc2db6857fa1fdb65b0e4b16742fee0ca360a651ee81bd88322` |
| Published library Git revision | `64a843d84e992cad23222769065e18cdc107e2d6` |
| Customer source manifest | `e8721f3927d17aba217e5677299ae103a8f19bd8b32bfc1b8ce98c463ecac7e8` |
| Accepted dependency lock | `83d4a30d271bc7c488f9f22c925d8e501ae3d1c02f8c39bc74c717291f02d68b` |
| Current Terminal bytes | `af2e6a3b7e50c2abceaed3b8ef766a782e4c7dc7d5661a1b3f423fad384cdf5c` |
| Current semantic fingerprint | `33f7bed87740e00383f6ca368f9038d6fb138980ca2951097ebeca003c2767c3` |
| Reviewed environment description | `4fec94a4879b124d1551b6bd77f62fe8dc8c523de5aea4fea294bdd42f9e64bf` |
| Current bootstrap condition file | `52d6d9e8d6082213f417f802f199824268f03ed95e2590ab65adbf008a9f006a` |
| Current delivery condition file | `41300c8db7f26f9cde5ad211bf253f7e1fa933248367c2efbd24761a57153d54` |
| Emitted PE image | `c7ef3610fb7589ab5f55a5b47fb54f97cff091716303396a0f0598544aa60c56` |
| Successful ordinary compile result | `e84eca7888e88894692fd334f01d6a3d4ef14ef7e2d7b754594e8ff27bd7572b` |

Whole-program inspection and canonical readback confirm semantic entry 1, the
route through the Build-selected checked registrar, and installation 312 in
body 66. Both condition files bind that fingerprint, target, entry, and
installation, and ordinary native compilation accepted them. The physical entry
requirement belongs to Cathedral's UEFI package rather than std's same-named
declaration; its loaded-application handle and live system-table reference keep
their own identities.

The **fresh undisturbed boot** passed in **12.566 seconds**, printing all
eighteen ordered markers, `Owned 34 MiB`, and `........Timer wakes 8`, with the
guest still alive at the end. The **fresh observed boot** passed in **12.785
seconds**: it verified its own load at `0x2737000` (extent `0x1435000`), then
checked eight entry/pre-IRET/restored sequences with zero mismatches in
restored state. All 33 gates and all 17 guard words at each of 17 stops matched
(289 guard checks plus two context canaries). Counter and timestamp stepped
from zero to eight with zero unacknowledged interrupts left at the end. Both
VMs stopped cleanly.

| Fresh runtime evidence | SHA-256 |
| --- | --- |
| Undisturbed result | `aed83904da2d26597bdf1477ef77564b0f8b24bd3cc50f29c3d3849e55f6db1a` |
| Observed result | `61560a3ed359e40c208700f880b789cd8b7400748914a0efcad7ca3c4f0e3f2e` |
| Serial output, both runs | `14793ddd7c84194c4f9a6b7d441b52734a4233d64bfee4200946f753ce16c9c6` |
| Runtime record verification | `d821da7136236f1afb562e6c483d9e796ce7dcbc1059922c43a21caa4b431cb2` |

Because the native backend, codecs, and emitted PE bytes are identical to R13,
this run reuses R13's code, layout, private stack, and retained-owner reviews.
The frozen receiver and R6 observer keep their **original native artifact/Psi
labels** while loading the freshly emitted PE. No new native metadata identity
is asserted and no old run is relabeled; the fresh build and byte comparison
link the new compiler, source, and conditions to these two new runs. The
observed run's UUID is `207b516b-6001-40c8-8a7b-993a74377d45`.

Under the loader/receiving contract, the loaded image, compiler-private stack,
and suspended source owners stay backed through ExitBootServices, and both boot
roots stay owned. The incoming firmware stack only needs its return-address
word before switching to the private stack (128 KiB is the private-stack
floor). Platform setup matches the historical R13 section below. Neither the
conditions nor debugger reads grant memory. Observed XMM registers were zero,
no fatal interrupt was injected, and acknowledgement debt was not sampled
mid-handler, so these runs do not test nonzero SIMD state, real hardware, or
general future delivery.

Raw artifacts stay out of Git under
`build/omega-timer-publication-r3/ordinary-qualification-r1/`: package review
and resume, `whole-program-inspection-r2`, `environment-reviewed-r19-root`,
`ordinary-native-r22-root`, `receiving-applicability-r23-root`,
`uefi-undisturbed-r25`, `uefi-observed-r27`, and the root runtime readback.
Archived runtime bytes were rehashed against their original records. Later doc
edits change no executed source. The
[normal harness](../../tools/boot-harness/README.md) keeps its malformed,
missing, and out-of-order output checks; earlier static and native failure
controls keep their identities and limits below.

## Historical R13 timer qualification, 2026-11-07 UTC

The R13 image exits firmware, keeps the image/initial-storage roots and
suspended local owners, and installs 33 IDT entries: 32 fatal exceptions plus
one returning PIC/PIT timer handler. Undisturbed UEFI boot prints
`Owned 34 MiB`, all eighteen ordered markers through `Segments ready`, and
`........Timer wakes 8`, leaving the guest alive.

A second observed run verifies its firmware load before stopping at the
installed Work call. It checks all 33 gate targets, eight full
entry/pre-IRET/restored frames, context counter and timestamp stepping from
zero to eight, and all 17 table, TSS, and stack guard words at each of 17 stops
(289 checks), plus two separate context canaries outside that 17-word list. The
table, GDT, TSS, root, context, and stacks all sit inside the emitted private
stack partition. The debugger pauses QEMU from the host without injecting debug
exceptions or modifying guest state. Observed XMM values were zero (no nonzero
SIMD check), acknowledgement debt was not sampled inside the handler, and no
fatal interrupt was injected.

The test rig uses QEMU 11.0.2, machine `pc-q35-11.0`, CPU `qemu64-v1`, TCG, one
CPU, 128 MiB RAM, pinned OVMF pflash, a fresh variable store, and standard
`EFI/BOOT/BOOTX64.EFI` boot. The source's two conditions exclude asynchronous
NMI, machine checks, and hardware failure until table publication, then require
single-owner architectural delivery and debug conditions while installed; they
grant no memory. A separate physical receiving contract covers firmware input
validity, ABI, loaded-image backing, and retention through ExitBootServices and
installation, backed by source and native owner/call/frame checks; debugger
reads neither grant permissions nor prove future lifetime.

Exact retained identities:

- Compiler source: `843ab01ddb8adc3d5ecf70d236f57db065af3e4f`.

- Image SHA-256:
  `c7ef3610fb7589ab5f55a5b47fb54f97cff091716303396a0f0598544aa60c56`.
- Artifact identity:
  `0ec43d39d70deb766cf2cef1a7e0e1787daf7d351a7e8010068f3aee1743c1ae`.
- Captured Terminal SHA-256:
  `82002ffc567e2ae139a83f887e9c39fcea300a9ff2147a449be4d205159259fc`;
  semantic fingerprint
  `e2e6002cea59fdbdfdc232e4e44a39acf6172099a573da9c9458ebb91f6c001b`.
  Semantic entry 1, physical adapter 54, and installed Scope 312 belong to this
  capture (not inferred from another image).
- Native/export driver SHA-256:
  `b4e46025586044f633ba81fc445c249f755fc8458d42db7b43c586073d118c7b`.
- OVMF code SHA-256:
  `33090cc07675baa5190d9f1e84bf5176b33bcbfa9bacac522961150cdb6dbb2a`.
- Undisturbed runtime result SHA-256:
  `e7291753406ea840cb0eba1a9cffe77b80b7af62024982662ee050d48e5f92b4`;
  stopped result:
  `65e7245ae1781f5fd3eaf53883a9d7f79e64069c11201b5b5dcd394d1d28233b`.
- Adopted receiving review SHA-256:
  `4f9a6864bf2133b17ee168b213af4bcebc8cf62f1d2f6f7663f6f8875f6512b1`.

Raw evidence lives in Omega's gitignored
`build/native-main-integration/native-completion-r28-r13-original-parent/`:
`artifact`, `physical-receiver-r1`, `uefi-undisturbed-r1`, `uefi-observed-r1`,
and `receiving-occurrence-review-r1`. Full source was checked with frozen
matching libraries before native completion; at R13, the Git dependency pin
update, review, and fresh compile were still pending (now recorded in the
November 8 section above).

The first observed run failed because the observation plan missed the two
context-guard labels; its failed receipt stays separate, and the retry added
only those labels without changing the frozen observer. Existing source and
native failure controls remain pinned separately. The normal boot harness now
requires the eight-wake line plus all earlier markers, though its serial check
does not repeat the stopped observer's register/frame checks.

The dated sections below keep earlier milestones with their original source,
compiler, image, and validation limits.

## Historical selector boot check, 2026-11-04 UTC

After `TSS checked`, the kernel reloads code and then data/stack selectors from
its GDT. The new marker checks CS 8, DS/ES/SS 16, FS/GS 0, TR 24, the full
expected GDT, and intact guard words, while keeping the table/stack owner
borrowed alongside the memory roots. It does not re-read all 104 TSS bytes or
FS/GS bases; the separate compiler CPU test checks full-width base preservation.

A failed check aborts without dropping the backing. The two reloads run in
sequence, so a data-selector refusal does not undo an already-completed code
reload. Active CPU control-flow protection (CET) is rejected before touching
any selector. Single-CPU bootstrap rules still exclude asynchronous/debug entry
and firmware calls until the full exception floor is live.

Package update checked all nine packages in **805.080 seconds**; independent
review verified that all 246 capability decisions changed only format version
26 to 27, alongside the audited selector source edits. Resume published the
lock in **602.365 seconds**. A fresh build and boot then passed in **695.206
seconds** (including 30 seconds of guest runtime; compiler time: **664.947
seconds**; all host timings). Output printed `Owned 34 MiB` and all eighteen
ordered markers.

- Optimized compiler SHA-256:
  `ca5b9db812cb1b4891e457ec1d473f767820572772597fdb1b2ef077802d2c3a`,
  optimization level `1`, with its frozen matching library.
- The selector operation landed in
  [Omega PR #1807](https://github.com/CathedralOS/Omega/pull/1807), main
  `6ace467e4f78bb55d5d3e6727539e4a47814ec0a`. This boot used its earlier source
  snapshot (not relabeled as that merge); the merged compiler passed the same
  source/CPU tests and emitted byte-identical selector and task-register
  payloads.
- Cathedral base: `2c287634938b9f004d97932bbc9656a42516ffef` plus the recorded
  selector edits. Source, harness, profile, lock, compiler, and library stayed
  frozen during the run.
- Fresh image SHA-256:
  `5dbda23368e327df1552db1a986bd5ecea62ad18cec3950e589e50a91037f31a`.
- Serial SHA-256:
  `5300919c99eb9b3d495764d3c48e1a3f48abc80eb4034390703c976a083d71f7`.
- QEMU `11.0.2`; OVMF code SHA-256:
  `33090cc07675baa5190d9f1e84bf5176b33bcbfa9bacac522961150cdb6dbb2a`.
  Harness exit: `0`.

Raw artifacts live under `build/timer-selector-integration/`:
`boot-v1-r2/result.json`, image and serial log, update/resume records, and
source/package reviews. Five older timer/entry prototype edits were present in
the tree but sit outside this boot's import/call closure. The first update
caught an unqualified namespace use (fixed), and the first fresh build ran out
of disk space before booting (kept separate from the retry). Replay follows the
[boot harness guide](../../tools/boot-harness/README.md).

The separate compiler CPU test ran eight calls checking selectors, full-width
FS/GS bases, kernel GS base, stack, registers, flags, and adjacent memory;
corrupting a neighbor made it fail. Because QEMU's far-return helper skips
writing the code descriptor's accessed bit, that test allows only that bit to
stay unchanged (Cathedral pre-sets accessed bits before loading the GDT). These
selector tests do not test hardware accessed-bit writes or timer delivery.

## Earlier task-state boot check, 2026-11-04 UTC

The kernel builds the x86 task-state segment (TSS) using existing typed
hardware definitions and a 104-byte codec, keeping its four stack pointers and
GDT descriptor inside one owner. The compiler operation checks the GDT link and
descriptor before executing LTR. `TSS checked` verifies selector 24, both words
of the busy descriptor, and intact GDT neighbors and outer guard words while
keeping the owner borrowed alongside the memory roots.

Single-CPU bootstrap still excludes NMI, machine checks, debug exceptions,
firmware calls, and other asynchronous entry until the full exception floor is
installed (CLI alone does not guarantee that). No segment selector is reloaded
and no interrupt handler is active.

Package update checked all nine packages and published the lock in **692.170
seconds** with zero source diffs. Fresh build and boot passed in **560.160
seconds** (including 30 seconds of guest runtime; compiler time: **529.878
seconds**; host timings). Output printed `Owned 34 MiB` and all prior markers
in order, ending with `GDT checked` and `TSS checked`.

- Optimized compiler SHA-256:
  `6f441628ccacd7211c891590aefe4c5537a3db5c812bbbf71bcd41080f229045`,
  optimization level `1`, with its frozen matching library.
- Task-register source matches submitted `d429befa992e867bce7a12ebe0dd26e09a060648`,
  landed in [Omega PR #1802](https://github.com/CathedralOS/Omega/pull/1802)
  (main `64183c84cb09b9a31f39fdf3cff657e0c8761ae9`). The compiler used its
  earlier snapshot, including the descriptor-helper fix from
  [PR #1801](https://github.com/CathedralOS/Omega/pull/1801).
- Cathedral base: `7d5b31fd67ccdc84c8c1e0e76649fd796a6ffe65` plus the recorded
  task-state edits; all source, harness, profile, lock, and compiler inputs
  stayed unchanged during the run.
- Fresh image SHA-256:
  `7800fbcc6501c0b1b8ba6f4adcce306952aae01346b5aeca003be22c29f2e5d9`.
- Serial SHA-256:
  `4418c9dfe92b22ff7f3938887bb59936ac3685514d3445be2397d9cf63347a34`.
- QEMU `11.0.2`; OVMF code SHA-256:
  `33090cc07675baa5190d9f1e84bf5176b33bcbfa9bacac522961150cdb6dbb2a`.
  Harness exit: `0`.

Replay uses the [boot harness](../../tools/boot-harness/README.md) with that
compiler and `--timings --smoke`. Local evidence lives in
`build/timer-task-state-integration/boot-v4-r3/` (`result.json`, `boot.log`,
`boot/run-89k95nta/serial.log`, plus `kernel-update-v4-r1.json` beside it);
these local paths are not in Git. Later doc edits change no executed code.

A separate compiler CPU test ran the Omega operation eight times, checking
first activation, busy/wrong-table/wrong-task/invalid-selector refusals,
descriptor updates, registers, stack, flags, and adjacent bytes (corrupting a
neighbor made it fail). Those records sit in Omega
`build/task-register-activation/cpu/`; they test direct calls, not timer
interrupts. The boot harness also rejects missing, partial, or misordered TSS
markers. Earlier failure controls keep their original scope below.

## Segment-table boot check, 2026-11-04 UTC

Package update checked all nine packages and published the lock in **520.426
seconds** with no source diffs or new capability decisions. Fresh build and
boot passed in **392.162 seconds** (including 30 seconds of guest runtime;
compiler time: **361.970 seconds**; host timings).

- Compiler source: `cee7ad87d0034e60fde2b54584bf56f4d12fcc9b`, submitted in
  [Omega PR #1793](https://github.com/CathedralOS/Omega/pull/1793) and landed on
  Omega main at `841c1847f334e54278c4e83df8fba6b9c594baa9` after integration
  checks and CI passed. This boot used the earlier candidate above.
- Compiler SHA-256:
  `50e0c2053c632504d4fcb35360f8ecc20ef5b5b2cdbd5a7ae3ae7cb5e226d7b2`,
  verified optimization level `1`.
- Cathedral base: `7f6c972b477ff37030c236dc2656a8f601d1590b`;
  working diff SHA-256:
  `82563bbc073b0f6e6585f28c1df85f3e578b856e0933abb44782d86ada0da595`.
  Source, profile, harness, and lock stayed unchanged during the run. Later doc
  edits change no executed code; a fresh checkout still runs package update for
  its own tree.
- Fresh image SHA-256:
  `be5e6a7f56c0a49fa4d67a7665f1efcf6aceb83f3fbbf2ad059f6a0b62e04f4b`.
- Serial SHA-256:
  `f2307463d8e8b587e04cad9591bf029b94044f3a071ec8c66bafa02904ab76b5`.
- QEMU `11.0.2`; bundled OVMF code SHA-256:
  `33090cc07675baa5190d9f1e84bf5176b33bcbfa9bacac522961150cdb6dbb2a`.
  Harness exit: `0`.

The command was:

```text
python3 tools/boot-harness/run.py \
  --compiler /Users/zcanann/Documents/projects/Omega/.agents/worktree/provider-demand-check/build/omega-timer-gdt-final \
  --omega-repo /Users/zcanann/Documents/projects/Omega/.agents/worktree/provider-demand-check \
  --build-dir build/timer-gdt-boot/final-reviewed/boot --timings --smoke
```

The new image booted from `run-jigu1xqh/esp/EFI/BOOT/BOOTX64.EFI`.
Its complete ordered output was:

```text
Hello from Omega
Owned 35 MiB
Boot map ready
Kernel entered
Memory split
Memory checked
Memory paired
Page ready
Tables ready
CPU checked
Root located
Root read
Tables retained
Mapping retired
Mapping checked
GDT checked
```

The last marker checks the load, readback, restore, and neighbor checks in
[segments.omg](../../source/kernel/arch/isa/x86_64/interrupts/segments.omg).
The table stays borrowed until restored, while existing kernel roots stay live.
The closed window excludes NMI, machine checks, and debug exceptions. No
segment register is reloaded and no IDT is installed.

The compiler fix also ran an Omega helper eight times in a separate CPU
harness, checking GDTR restore, all ten written bytes, immediate neighbors,
registers, stack, and flags (corrupting a neighbor caused failure). Twenty host
harness tests reject missing, truncated, or misordered markers; the layout
check passed.

Raw records live locally in `build/timer-gdt-boot/final-reviewed/result.json`,
its `boot.log` and serial log, and `build/timer-gdt-boot/final-update/`; the
Omega worktree holds `build/timer-gdt-final-producer.json` and CPU records
(none tracked in Git).

Five earlier timer/entry edits sat in the working tree outside this boot's
imports. Their bytes affect package identity (so fresh checkouts run package
update) without touching the executed GDT path.

## Earlier memory-only boot with the published compiler

Package update checked nine packages, reused accepted capabilities, and
published the lock in **461.5036 seconds**. A fresh smoke boot then passed all
fifteen markers in **461.7412 seconds** (including 30 seconds of guest runtime;
host timings).

- Omega source: `6c99629c2becf0d0081982ae66cf1ae93a3b4a2e`, landed in
  [PR #1641](https://github.com/CathedralOS/Omega/pull/1641) (main
  `3ba944676de4644c64f17ca469177b1a4a935ce0`).
- Compiler SHA-256:
  `c72ba3d397f2e61c3951c86c5487aacb1066196a87c1d1e729a1833d5142318a`;
  verified optimization level `1`.
- Cathedral base: `cb902e65fb16cc2ef74407e0040641c78d121312`;
  executed patch SHA-256:
  `7c125856b1220fbc4c82d723eb30efbeb479ed0723081dbdc5764b11cfa592fb`.
  All 2,177 Omega-source file hashes still match; later doc edits sit outside
  the nine package roots.
- `std` and `alloc` source pin:
  `c2cfe5f3decef0294ea80527f7a95264e4520ec9`.
- Fresh image SHA-256:
  `9151b7a137801262e6142a3706f095f8d03d7b29115040ac1f6f3c00fefb9760`;
  14,477,824 bytes, x86-64 PE32+ EFI application.
- Serial SHA-256:
  `f356eb7c46c19b4acf598aa0f11bd81856a83ddb4a91ff1042e9bf0c35a8c0d0`.
- QEMU 11.0.2 with bundled OVMF; harness exit `0`.

From the isolated Cathedral checkout, the command was:

```text
OMEGA_PHASE_PROFILE=1 /opt/homebrew/bin/python3.13 tools/boot-harness/run.py \
  --compiler /Users/zcanann/Documents/projects/Omega/.agents/worktree/provider-demand-check/build/omega-result-field-merge \
  --build-dir build/omega-uefi-current/boots --smoke --timeout 30
```

The harness created `build/omega-uefi-current/boots/run-1e1q4lql/`, wrote the
new image to `esp/EFI/BOOT/BOOTX64.EFI`, and logged these ordered messages in
`serial.log`:

```text
Hello from Omega
Owned 35 MiB
Boot map ready
Kernel entered
Memory split
Memory checked
Memory paired
Page ready
Tables ready
CPU checked
Root located
Root read
Tables retained
Mapping retired
Mapping checked
```

Local raw records live in the Omega worktree's
`build/cathedral-published-boot-evidence.json`,
`build/cathedral-final-update.json`, and
`build/cathedral-final-acceptance.json` (not tracked in Git). See the
[harness guide](../../tools/boot-harness/README.md) for replay instructions.

## Earlier corroborating run

An earlier fresh boot also passed all fifteen checks in **448.4566 seconds**
using diagnostic-only compiler source `197750a786931312dbdd6ef5e2eda2fd50839441`
on top of the same functional source (compiler SHA-256:
`14574f16ce6d7c25e5b86b17b7a5256c33ebbd4145acf9f0138fc1fdf6fc4cd6`, optimization
level `1`; Cathedral patch
`50e9b1d886642ea75ec90b60bf8f1ac3ee2161decc4162e4127a88b7561838c9`; later edits
touched comments only). Its image and serial output match the published run
byte for byte.

That run wrote `build/omega-uefi-current/boots/run-u0ykep45/`, recorded in
`build/review-resume-cathedral-boot.json` in the Omega worktree; it is not
relabeled as a run of a later compiler.

## Fresh negative boot control

A mutated image reached the first fourteen markers through `Mapping retired`
and never printed `Mapping checked`. The unchanged smoke harness exited `1` in
**450.7381 seconds** (including 30 seconds of guest runtime), proving a failed
readback blocks the final success marker.

The isolated copy changed only the readback check in
`source/kernel/boot/uefi/lab/memory/mapping/activation.omg`:

```text
last == 97 + next
```

became:

```text
last == 97 + next + next / 2
```

Everything else stayed identical. Source file SHA-256 changed from
`e4e0282034d410b418c960b1ac37dce423a369e7da1c173aed0e071e62ac0ca8` to
`4521af301140622837f72eeb03a2c7365210a146a3010aa7780abbf3ae9a80a5`.

- Compiler source: `397037555c6e9216d0e0269a2390558ca1ec8fbb`, landed in
  [Omega PR #1660](https://github.com/CathedralOS/Omega/pull/1660) (main
  `7b83e320f1d671f34f591812fdb7f00de34d0d97`).
- Compiler SHA-256:
  `45847e2148462980bdec891960bef8e995297bfb0d59e62f4ad6780d432a2301`;
  verified optimization level `1`.
- Fresh image SHA-256:
  `421f4ebd7c77c7fef1dccc74a51ca9a4b3e919bdee019af85d304c59025e01fd`.
- Serial SHA-256:
  `e56b55acf2cd1ed23d039bbb3c218d3be13f440deaf65e3c1f97398cfbee57c3`.
- Fresh output: Omega worktree
  `build/cathedral-negative-tree/build/omega-uefi-repaired-negative/run-8f5oi029/`,
  logged in `build/policy-replay-negative-boot.json`.

An earlier attempt stopped before codegen because package review flagged
changed temporary helper names as a code change. PR #1660 fixed that bug:
update and unchanged resume now produce identical comparisons across all nine
packages. All 246 requests matched the prior audited set except format version;
only normal decision words changed, with no comparison ID edited or bypassed.
Resume finished in **436.5375 seconds**.

The positive (`6c99629`) and negative (`3970375`) runs keep their distinct
compiler IDs. Because PR #1660 touched only package-review descriptions — not
selection, lowering, layout, ABI, or native emission — we keep the `6c99629`
positive run beside the `3970375` negative run without relabeling either or
asserting matching image bytes.

## Remaining iteration cost

The earlier resume with trace compiler `197750a` could not save its checked
source graph because serialization hit the cumulative sequence-element limit at
byte 324,896,512; the negative build with `3970375` hit the same limit at byte
288,153,512 before emitting its image. Nothing bypassed acceptance checks, but
later runs may repeat slow checking. The offending sequence is not identified
yet, no cache or trust limit was raised, and this remains a workflow cost issue
separate from guest boot correctness.
