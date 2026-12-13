# Interpreted Cathedral programs

This is a bounded, pure Omega userspace interpreter for the experimental
Cathedral x86-64 process ABI. The [Windows window](../native-desktop/README.md#run-an-independent-program)
can now run an independently built Notes or Background with `--preview`.
Use F6, F7 and F5 from the linked workspace. The Windows host never
enters supplied bytes as native code.

Run from the Cathedral root, with a built x86-64 Colors, Background or Notes
`program.elf` at `build/preview.elf`.

```
omega build --target linux_x86_64 --build-dir build/hosted-x64 tools/hosted-x64/build.omg
build/hosted-x64/omega-program
```

For Windows use `--target windows_x86_64` and run
`build\hosted-x64\omega-program.exe`. The test reads that one relative
file, writes diagnostics to the console and exits with a failing status on
load failure, an unexpected trap or a failed check. A different app may
legitimately have a different startup sequence.

* [Loader and memory](core/state.omg) use the kernel ELF parser and
  per-image stack geometry. Reset clears the whole backing. Every memory
  operation checks its full extent and permission, including instruction
  fetch. The cache in the last 2 KiB is established by the guest startup.
* [Execution](core/execute.omg) decodes a subset of the instructions
  emitted for these programs. Each instruction or REP element consumes one
  step. A slice can yield with RUN, stop at INT 80 with TRAP, or fault.
  Only an explicit reply resumes a trap. Discard the machine on fault.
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
  platform contract with only Interaction offered. The view accepts a
  background color and four retained image layers. [Staging](core/objects.omg)
  permits one allocation of up to 16 pages. Freezing it removes guest
  access before its pixels can be transferred to the host-owned layers.
* [Checks](checks.omg) withhold the owner, observe the actual program
  clean up and exit with DENIED, then exercise rejected writes, fetch
  protection, a partial-copy attempt, instruction limits and arithmetic.
  [Mapping tests](limits.omg) cover guard pages, out-of-order publication,
  freeze, stale handles and zeroing on reuse. Each sample starts again
  under the virtual supervisor. Background must paint and sleep, Notes
  must generate a new text raster after a key event, and Colors must
  clean up when required storage is refused. Only this test forces the
  latter scenario. The GUI checks declared dependencies before execution.

This is a development tool for known Cathedral builds. It implements
neither a complete processor nor a reviewed security boundary. It does
not simulate privileged execution, devices, interrupts or kernel boot.
Use the guest desktop for those checks. The ELF container is provisional.
