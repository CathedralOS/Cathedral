# ELF64 trimmer (`tools/elf-trim/`)

Pure-Omega host CLI that reduces an ELF64 executable to what the Cathedral
kernel loads: the ELF64 header, program headers, and every `PT_LOAD` segment,
with section-header metadata zeroed and an optional 32-byte `CTHTIT01` display
title footer appended.

## Build and run

```bash
omega --target windows_x86_64 --build-dir build/tools/elf-trim tools/elf-trim/build.omg
./build/tools/elf-trim/omega-program.exe --self-test
./build/tools/elf-trim/omega-program.exe [--title <text> | --title-hex <hex>] <source.elf> <dest.elf>
```

Check cross-target portability on Linux x86-64:

```bash
omega --check --target linux_x86_64 tools/elf-trim/build.omg
```

`tools/boot-harness-rs/elf_trim.py` builds this binary on demand into
`build/tools/elf-trim/` and delegates `trim`, `loadable_bytes`, and
`title_record` to it.
