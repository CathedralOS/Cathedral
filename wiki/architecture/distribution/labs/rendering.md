# Rendering lease investigation

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

For runnable commands use the [Omega test selector](../../../../tools/boot-harness-rs/README.md#choosing-a-test).
The Python commands and Rust comparisons below record earlier runs and are retired.

[Source](../../../../source/distribution/lab/rendering/)

The linked Rust or Python fixtures below are historical. See the
[current harness](../../../../tools/boot-harness-rs/README.md) for runnable checks.

This distribution research fixture compares drawing-hierarchy costs separately from
pixel-write permissions. It does not select Cathedral's production display surface,
compositor, or component admission model.

The [rendering and composition proposal](../../../proposals/0000_rendering_and_composition.md)
defines the candidate platform architecture informed by this fixture. This page records
measured costs, commands, and implementation limits.

Start at [core/](../../../../source/distribution/lab/rendering/core/build.omg) for the shared pure-Omega core:
[error and checked arithmetic](../../../../source/distribution/lab/rendering/core/error.omg),
[scene resolution](../../../../source/distribution/lab/rendering/core/scene.omg), [linear row delegation](../../../../source/distribution/lab/rendering/core/rows.omg), and
[pixel operations](../../../../source/distribution/lab/rendering/core/pixels.omg). Execution splits into
[host entrance](../../../../source/distribution/lab/rendering/host/main.omg) (with [measure](../../../../source/distribution/lab/rendering/host/measure.omg) and
[unit tests](../../../../source/distribution/lab/rendering/host/tests.omg)) for host benchmarks and [process entrance](../../../../source/distribution/lab/rendering/process/main.omg)
(wrapped for native user ELF linking in [native/](../../../../source/distribution/lab/rendering/native/main.omg)) for guest roles.
[guest entrance](../../../../source/distribution/lab/rendering/process/guest.omg) runs the real page handoff; its
[bounds probe](../../../../source/distribution/lab/rendering/process/bounds.omg) compares checked spans against raw same-page stores
and unmapped page faults. The
[boot fixture](https://github.com/CathedralOS/Cathedral/blob/103c46f0cfe572ea984cf2e5cd2110105c72985d/source-rs/kernel/boot/uefi/lab/rendering.rs) supplies grants,
checks kernel counters, and verifies cleanup. None of these are public platform APIs.

### Repeat the investigation

From the repository root:

```text
"$OMEGA_BIN" build --target linux_x86_64 --build-dir build/rendering-lab-cli source/distribution/lab/rendering/host/build.omg
./build/rendering-lab-cli/omega-program --test
./build/rendering-lab-cli/omega-program --output build/rendering-lab --compiler "$OMEGA_BIN" --target linux_x86_64
python3 tools/boot-harness-rs/run.py --smoke --timeout 240
python3 tools/boot-harness-rs/run.py --smoke --release --timeout 240
```

`./build/rendering-lab-cli/omega-program --test` runs all rendering core and benchmark
accounting tests: neighboring row spans with linear split/narrow consumption, odd
sizes across all depths, nested translation and clipping, overlap and invalid-parent
rejection, invalid-source rejection before output writes, withholding an aborted back
buffer, and host strategy byte accounting.

### Workload and results

Four opaque, non-overlapping leaf rectangles cover a frame under 1, 4, or 8 full-frame
ancestors. Every path draws the same scalar RGB pattern and checks every pixel at 64x16,
1920x1080, and 1919x1079. Containers specify translation and clipping and need no pixel
storage in flattened paths.

| Strategy | Pixel storage | Intermediate copies |
| --- | --- | --- |
| `rows` | One final back buffer, disjoint linear checked row leases | None |
| `copy-tree` | Packed leaves and an image at every ancestor | Leaves to parent, then each parent to its parent |
| `flat-packed` | Packed leaves and one final back buffer | Each visible leaf directly to the final target |
| `flat-pages` | Same flattened path, each allocation rounded to 4 KiB | Same one-pass leaf composition |

`copy-tree` is a naive baseline keeping every ancestor image, not an optimized
compositor. `rows` runs cooperating code in one process. The host `flat-pages`
models allocation sizes only; host buffers are not MMU-isolated across peers.
Guest tests below run separate address spaces and mappings at the small fixture size.

Historical Rust baseline (measured 2026-10-10 UTC, Windows x86-64, Intel family 6/model 151/stepping 2, Rust
1.95.0-nightly c7f5f3e0d, median of five release runs) for **1920x1080, depth 8**:

| Strategy | Pixel storage bytes | Copied bytes/frame | Host median microseconds |
| --- | ---: | ---: | ---: |
| `rows` | 8,294,400 | 0 | 1,383 |
| `copy-tree` | 74,649,600 | 66,355,200 | 16,533 |
| `flat-packed` | 16,588,800 | 8,294,400 | 3,349 |
| `flat-pages` | 16,601,088 | 8,294,400 | 3,425 |

Every path also renders 8,294,400 bytes, and allocation lengths match zero-initialization
counts. Timing covers metadata resolution, allocation/zeroing, rendering, and copying,
excluding validation and deallocation. Counts reflect logical pixel work, not cache/DRAM
traffic, allocator overhead, or RSS. Single-machine host timings are illustrative,
not speed guarantees or GPU/guest benchmarks. The runner writes all 36 rows and
environment details under `build/rendering-lab/`.

At 64x16, four 1,024-byte leaves take four 4,096-byte pages: 12,288 bytes of padding.
With the final target, that is 20,480 bytes versus 8,192 packed or 4,096 for direct
rows. At 1919x1079, padding totals 11,704 bytes. Page padding hurts small isolated
buffers proportionally; ancestor depth adds no copies to flattened paths.

### Actual guest boundaries and synchronization

The producer fills four private pages, seals them to the consumer, and sends their
handles in one 32-byte IPC offer. The consumer maps four read-only pages, composes 4,096
bytes into a private target, checks every pixel, unmaps and drops the readers, and sends
an 8-byte completion reply. Only then does the producer free its backing. No per-row IPC
or per-ancestor pixel transfer occurs.

The kernel checks these runtime page counters across two full sessions:

| Role | Deferred memory calls | Pages allocated | Leaf maps | RO edits | Leaf unmaps |
| --- | ---: | ---: | ---: | ---: | ---: |
| Producer | 12 | 4 | 4 | 4 | 4 |
| Consumer, including separate direct-row trial | 12 | 2 | 6 | 0 | 6 |
| Disposable page-fault probe | 1 | 1 | 1 | 0 | 1 |

The direct-row trial alone uses one page in two deferred calls, leaving **22 deferred
calls and 22 leaf PTE edits** for the flattened frame's full allocate/seal/accept/release
cycle, plus two frame IPCs and two startup IPCs. Address/size queries, task admission,
page-table allocations, CR3 switches, TLB effects, and scheduling are outside these
counters. This measures fresh buffers; persistent pools would change the tradeoff.

The row probe rejects a checked write past a 128-byte span, then writes byte 128 directly
into the same writable page—that store succeeds and overwrites the neighbor sentinel.
A separate child writes past its one-page mapping and faults while its supervisor
survives. All frames and heap return to baseline. Memory smoke tests separately cover
stale handles, budget failures, RO/NX faults, owner/reader death, pinned readers, and
cancellation/replacement. This probe adds no revocation or frame-cancellation protocol.

### What this leaves open

Flattening removes intermediate copies without sharing a writable final buffer. Direct
rows cut the last composition copy, but arbitrary native code can bypass a software
wrapper within a writable page. Sub-page isolation requires an admitted proof, enforced
sandbox, or similar mechanism; mapping a writable page gives no hardware-enforced byte
bounds. The owner settled the
[final-target writer boundary](../../../spec/human_surface/rendering.md#final-target-writers):
apps submit commands or owned images, and row partitioning stays inside the renderer.
This experiment is not a pending exception.

These are offscreen back buffers. Scanout, tearing, alpha blending, overlapping windows,
scaling, GPU work, partial damage, parallel writers, and deadline recovery remain
unmeasured. Withholding a private back buffer does not show how to abort a writer
already modifying scanout. Any future direct-write path needs enforceable bounds,
cleanup rules, and realistic workloads; it does not block the command/image interface,
nor does this lab prove its performance.
