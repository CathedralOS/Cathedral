# Interpreted Cathedral programs

This is a bounded, pure Omega userspace interpreter for the experimental
Cathedral x86-64 process ABI. The first integration check runs the actual
independently built Colors or Notes file through startup and refused owner
access. It never enters the supplied bytes as native code. The native
desktop still uses its linked applications.

Run from the Cathedral root, with a built x86-64 Colors or Notes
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
* [Supervisor](core/gate.omg) handles an empty endpoint environment and
  virtual clock. There is no host syscall passthrough, native gate
  replacement, JIT or mapping of executable host memory.
* [Checks](checks.omg) withhold the owner, observe the actual program
  clean up and exit with DENIED, then exercise rejected writes, fetch
  protection, a partial-copy attempt, instruction limits and arithmetic.

This is a development tool for known Cathedral builds. It implements
neither a complete processor nor a reviewed security boundary. It does
not simulate privileged execution, devices, interrupts or kernel boot.
Use the guest desktop for those checks. The ELF container is provisional.
