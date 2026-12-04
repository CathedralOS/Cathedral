# Physical-memory funding

Start at [the funding model](physical.rs): it conserves frame reservations across
persistent accounts and tracks active charges. [The frame bank](../../memory/frames.rs)
reserves real physical frames before any task starts, rolls back partial bank setups,
and returns the whole bank on session teardown. Idle bank frames stay out of the main
allocator. This is bounded, eager backing, not a check against global free RAM.

## Admission and ownership

At boot, each bound account gets 288 frames plus its private-page quota, and each dynamic
task slot adds 288 frames to the initial process while dynamic accounts start unfunded.
This is a lab default, not a manifest or production sizing rule.

`Executable::reserve_funded(limits, child_slots, admission_frames, physical_frames)`
subdivides physical frames atomically with process, page, and IPC reservations. Short
`reserve` requests 288 frames per account and descendant slot. The raw `TASK_RESERVE`
record has six u64 words: private pages, reader pages, channels, descendant slots,
per-load frame ceiling, and physical frame reservation. A per-load ceiling only caps a
single load; it creates no funding.

`Launch::assign_memory` updates an owned idle account's reservation, returning any
reduction to the owner. `resources::physical_budget()` reports only the caller's reserved
and charged frames, never global free RAM or other accounts. The syscalls are
`PHYSICAL_ASSIGN` (55) and `PHYSICAL_BUDGET` (54).

[Admission](../../admission/admission.rs) caps allocations at both the account's unused
funding and its per-load ceiling, publishing charges only after construction succeeds on
the serialized boot stack so no concurrent allocation or rebudgeting can race. Failure
rolls back all image, stack, runtime-table, and device-table frames. Each admitted task
pays for its code, stack, and private page tables (including runtime-buffer tables);
framebuffer device pages are not RAM, though their page tables are charged.

[Runtime allocation](../../memory/allocation.rs) reserves an object's full frame count
before allocating, zeroing, or mapping, refunding partial backing and unused charges on
failure. Readers pay for their own page tables at admission and their reader-page quota,
not the producer's backing frames. The persistent sponsor keeps the backing charge after
producer exit until the last reader releases it or exits.

Task exit refunds only its address space; retained shared backing stays charged and
blocks shrinking below that charge. Releasing a dynamic launch checks every resource
family before returning funding, and slot reuse never clears live charges. Launch loans
and ancestor returns keep the same reserved account—unused funding returns explicitly
rather than being minted at each level.

The frame bank never grows metadata dynamically after setup. IPC arenas, kernel heap,
boot data, and fixed hardware storage remain separate kernel costs. Having enough frames
does not bypass image, object, mapping, handle, or task-slot limits. `RESOURCE_GROW` can
add frames to a live child atomically alongside page, channel, and slot allowances (see
[resource growth](../README.md)); shrinking still requires an idle account and respects
retained charges. Demand paging, swap, and sponsor transfer are not implemented.

## Evidence and matrix integration

Host tests check bank exhaustion/rollback, nested conservation, sibling isolation, and
retained charges. `--smoke` tests every load boundary with injected failures and real
funding caps, runtime allocation rollback, producer restart with a live reader, refused
withdrawal, final-reader refund, and full frame and heap cleanup.

`--admission-test` exhausts a nested account while an outside sibling allocates and
communicates, retries an underfunded load, tops it up, and cycles subtree teardown four
times without drifting from baseline funding.

The matrix desktop gives its root the frames for its process pool. Owner-only
`RUN_MEMORY` sets the frame limit for the next `RUN` on an empty slot (consumed on both
success and failure); plain `RUN` defaults to 288 frames per requested account. Children
and input streams cannot call it. Desktop tests check failed nested loads while an
outside app changes surfaces and pixels, then relaunch the inner matrix with enough
funding and continue normal input.

```powershell
python tools/boot-harness-rs/run.py --smoke --release --timeout 120
python tools/boot-harness-rs/run.py --admission-test --release --timeout 120
python tools/boot-harness-rs/run.py --matrix-desktop-test --release --timeout 120
```
