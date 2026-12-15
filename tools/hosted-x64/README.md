# Interpreted Cathedral programs

This is a bounded, pure Omega userspace interpreter for the experimental
Cathedral x86-64 process ABI. The [Windows window](../native-desktop/README.md#run-an-independent-program)
can run an independently built Notes or Background with `--preview`.
[Install a Cathedral app](../native-desktop/README.md#install-a-cathedral-app)
to launch from the active Matrix's Chooser and retain private storage in a
saved workspace.
Use `--scratch` for an in-memory store with Colors or Notes. From the
workspace use F6, F7 and then F5 or F9 respectively. The Windows host never
enters supplied bytes as native code.

Run from the Cathedral root, with a built x86-64 Colors, Background or Notes
[packaged as `build/preview.cxe`](../elf-trim/README.md#build-a-cathedral-image).
A missing file falls back to `build/preview.cth` and then `build/preview.elf`.
Invalid or inaccessible files stop the test.

```
omega build --target linux_x86_64 --build-dir build/hosted-x64 tools/hosted-x64/build.omg
build/hosted-x64/omega-program
```

For Windows use `--target windows_x86_64` and run
`build\hosted-x64\omega-program.exe`. The test reads that one relative
file, writes diagnostics to the console and exits with a failing status on
load failure, an unexpected trap or a failed check. A different app may
legitimately have a different startup sequence.

## Independent Omega UI

Package the [Omega UI demo](../../source/distribution/applications/omega-ui)
as `build/preview.cxe` and run `build/hosted-x64/omega-program --ui`.
The [UI check](ui_checks.omg) exercises the ordinary application path,
with interaction only. It starts the unmodified program, clicks Theme,
removes and restores a widget, edits text, resizes the view and clicks
Close. No extra instruction budget or special provider is involved.
For interactive testing, install the app and launch it inside a Matrix
with at least 360 × 336 logical pixels. The separate `--preview` pane
offers only 320 × 200.

## Chooser provider

Build [Chooser](../../wiki/architecture/distribution/apps/chooser.md#chooser-omega-login-picker-and-desktop-taskbar) as a CXE
and place it at `build/preview.cxe`. Run the same checker with `--chooser`
to give it a disposable directory and task list. The [provider checks](provider_checks.omg)
use the picker to copy a user template, launch the new user, then exercise
both the ordinary bar and the bar with [dock reports](../../source/distribution/applications/chooser/app/dock_report.omg).
They check task tickets, resize each viewport and verify that a subsequent
ordinary start refuses a launch request. These checks never create a host
user or start a host app.

For the desktop, only the supervisor can select `start_chooser` after it
admits the stock program. The process gets a second entry argument in RSI
of 1 for the picker, 256 for the launcher or 260 for a launcher with dock
reports. No guest argument, service declaration or file name enables the
provider. Ordinary `start` clears the provider and all pending requests.

The [mailbox](core/mail.omg) checks the publication and any attachment
before the [provider](core/provider.omg) can hand a request to the owner.
During `REQUEST` the process remains at its signal trap. The owner reads
`session.request`, handles the scoped operation and calls `respond` once.
Storage bodies are bounded to 4080 bytes. An ENTRIES reply must contain
ordered, valid records. Its read-only page has a zeroed tail and a new
handle. Paint and image requests name existing surfaces in the current
epoch. The owner clips to the assigned region and consumes frozen pixels
before replying. A launcher can use all eight surfaces without retaining
an image per surface in the interpreter.

Each accepted Chooser event advances the virtual clock by 11 ticks so the
launcher can refresh task tickets before polling. The launcher starts with
a limit of 256 million instructions. The limit renews on wake and when the
guest consumes input. The caller controls instruction slices. Ordinary apps
keep their limit of 16 million instructions.

## Files and document edits

Each ordinary start clears the process's [Interaction session](core/bridge.omg).
The owner may then populate that instance's `browser.catalogue` or install
an edit grant with an offered copy. An entry argument alone grants neither.
Only acquired Interaction connections can issue these requests. The
[mailbox](core/mail.omg) rejects attachments and keeps this traffic off
the Chooser provider and the private Storage connection.

* [Files](../../source/distribution/desktop/documents/browser.omg) receives
  the owner's bounded metadata listing. An accepted request records one
  intent with its catalogue epoch, target and revision. The owner checks
  its authority and the current target before acting, then calls `finish`.
  The process can poll the outcome by ticket.
* An [edit grant](../../source/distribution/desktop/documents/edit.omg)
  covers a single document. The owner supplies the body through the
  launch copy channel and opens the grant for its current revision.
  Saving stages a candidate. The owner may refuse it, report a conflict
  or confirm a successful publication at a newer revision.

After a decision, catalogue change or revocation, the owner calls
[`wake`](core/process.omg). This signals the guest without adding an
input event. A parked app resumes on the usual budget. Repeated signals
while running do not renew it. [Mailbox checks](role_checks.omg) cover
ordinary launches, grant separation, malformed and stale requests,
catalogue bounds, pending tickets and revocation. The
[CXE checks](../hosted-folio/README.md) also exercise real clients.

## Checking for unsaved work

Before closing a task, its owner can call
[`survey`](core/process.omg) on a parked ordinary application. It asks
that single instance the distribution's `LOSS` question through the
[shared.v4 control channel](core/loss.omg). No work runs during a repaint.
A busy application, pending input, a missing owner wait, an outstanding
transfer or a Chooser provider returns `Unknown`.

The inquiry runs on a temporary copy of the CPU and RAM with only its
owner pages mapped. The original remains parked. The copy has a fixed
virtual clock, no queued input and no storage or display service. It
can execute up to 65,536 instructions and handle up to 128 traps. The
first matching reply ends the inquiry. An optional standalone receipt
acknowledgement may precede it. Every other publication, timeout, fault
or unrelated service request yields `Unknown`. The copy is discarded
in all cases, so even a cancelled close leaves the original state intact.

`Clean` and `Dirty` describe the application's own report at that instant.
A report grants no rights, says nothing about another task and expires
as soon as the instance advances. Treat `Unknown` as possible unsaved
work. The [survey checks](loss_checks.omg) repeat inquiries across real
input and saves, exercise both budgets and corrupt every reply field.

## Execution and checks

* [Loader and memory](core/state.omg) use the kernel [program decoder](../../source/kernel/core/user_tasks/admission/program.omg) and
  per-image stack geometry. Reset clears the whole backing. Every memory
  operation checks its full extent and permission, including instruction
  fetch. The loader records the end of the immutable executable segment
  starting at the code base. That bound is reset on every load. A complete
  prefix, opcode and operand selector can share one range check. Immediate
  reads must fit in full. Other fetches go through the segment walk.
  Scalar loads and stores touch exactly the requested bytes.
  The cache in the last 2 KiB is established by the guest startup.
* [Execution](core/execute.omg) decodes a subset of the instructions
  emitted for these programs. Signed integer support includes MOVSX,
  MOVSXD, SAR, SARX, CQO, IMUL and IDIV. [Wide division](core/wide.omg)
  checks both signs and the quotient range before publishing either
  result register. The checker compares 32- and 64-bit register
  operations against the general decoder with the fast path disabled.
  Register MOVSXD and CMOVcc can use a single checked fetch. Memory
  CMOVcc still reads its source even when the condition is false.
  Direct calls, returns and jumps use the usual stack and target checks.
  Each instruction or REP element consumes one step. A slice can yield
  with RUN, stop at INT 80 with TRAP, or fault. Only an explicit reply
  resumes a trap. Discard the machine on fault.
* [Saturating arithmetic](core/saturating.omg) recognizes two common
  Omega instruction sequences used in drawing. The interpreter checks
  every opcode and register, including possible aliasing, before doing
  the equivalent unsigned arithmetic. It preserves the final SUB flags
  and charges all four or six steps. Short slices and incomplete fetch
  windows use ordinary decoding. [Memory moves](core/operands.omg)
  reuse the fetched selector and keep the same address and permission
  checks for loads and stores.
* [Integer switches](core/ladder.omg) can execute consecutive comparisons
  of a register with increasing signed bytes, each followed by a near JE,
  in one pass. A 16-entry cache holds only start addresses and pair
  counts (256 bytes per process). A scan stays inside the immutable
  executable segment and covers at most 128 pairs. Every load clears
  the cache. A run stops on a match, a slice limit or the last pair,
  preserving the final compare's flags even if a slice ends before JE.
* [REP MOVS and STOS](core/control.omg) process chunks of up to 4096
  elements within the remaining slice when both memory ranges pass their
  permission checks. STOS needs only the destination check.
  Copies run forward in element order, including on overlap. If a range
  check fails, single-element execution preserves partial progress and
  reports the first actual fault.
* [Process](core/process.omg) budgets instructions and traps, parks at
  the real wait request and resumes on queued input. The desktop advances
  one slice between message checks. Idle programs consume no guest turns.
* The [virtual syscall handler](core/bridge.omg) supplies an empty
  startup endpoint set, virtual ticks, the [owner handshake](core/owner.omg)
  and an installed Matrix connector. This is a small in-memory provider
  for one process. Its handle numbers are local to that process. The
  diagnostic write service discards bytes. There is no forwarding to
  the host kernel, substitute native gate, JIT or executable host mapping.
* Each shared page has a separate address in the kernel mapping geometry.
  Replies are guest read-only. The [mailbox](core/mail.omg) checks sequence,
  acknowledgement and attachment correlation. Service selection uses the
  platform contract. The [view](core/presentation.omg) has eight ranks,
  a full-view background and a packed rectangle pair. Each rank can
  retain an image of up to 16,384 pixels. [Staging](core/objects.omg)
  permits one allocation of up to 16 pages. Freezing it removes guest
  access before the host copies pixels. The committed layers and the
  pending layers reserve 512 KiB each.
* A presentation batch follows the [World rules](../../source/platform/libraries/matrix/world/batch.omg).
  A new image, paint or erasure remains invisible until the whole batch
  commits. Aborting drops staged changes. Erasing a surface frees the
  rank and invalidates its name. A new epoch clears all ranks and pending
  changes. The [scene checks](presentation_checks.omg) cover reuse,
  duplicate updates, aborts, repeated commits and a full 64 KiB image.
* The optional [storage connection](core/storage.omg) uses two brokered
  endpoints and its own handshake, page pair and notification. Each
  [volume](core/volume.omg) supports bind, list, head, small reads,
  bulk objects, copy and revision-checked publication. Only records
  survive a same-snapshot restart. The next instance must establish
  its own connection. Loading another file never reuses the volume.
* [Checks](checks.omg) withhold the owner, observe the actual program
  clean up and exit with DENIED, then exercise rejected writes, fetch
  protection at both edges of the code range, a partial-copy attempt,
  instruction length and step limits, and arithmetic.
  [Execution tests](block_checks.omg) compare switch results against
  ordinary decoding at every slice boundary. They also exercise arithmetic
  overflow, aliasing, stack operands, conditional jumps, truncated fetches,
  overlapping copies, partial faults, large repeats and zero-count completion.
  [Mapping tests](limits.omg) cover guard pages, out-of-order publication,
  freeze, stale handles and zeroing on reuse. Each sample starts again
  under the virtual supervisor. Background must paint and sleep, Notes
  must generate a new text raster after a key event, and Colors must
  clean up when required storage is refused. Only this test forces the
  latter scenario. The GUI checks declared dependencies before execution.
  The storage path runs Colors and Notes again and compares the visible
  result of a save with a fresh launch against the same private volume.

This is a development tool for known Cathedral builds. It implements
neither a complete processor nor a reviewed security boundary. It does
not simulate privileged execution, devices, interrupts or kernel boot.
Use the guest desktop for those checks. [CXE](../../wiki/spec/execution/executables.md)
is the default program format. The ELF loader remains available during
migration.
