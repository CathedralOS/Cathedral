# ELF64 trimmer (`tools/elf-trim/`)

Pure-Omega host CLI that reduces an ELF64 executable to what the Cathedral
kernel loads: the ELF64 header, program headers, and every `PT_LOAD` segment,
with section-header metadata zeroed and an optional 32-byte `CTHTIT01` display
title footer appended. A 32-byte icon can precede the title.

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

The [bundle builder](../boot-harness-rs/harness/bundle.omg) supplies the
distribution display title. Known stock titles get default artwork.
To supply your own [icon commands or mask](../../source/distribution/applications/chooser/RESOURCES.md),
pass the 24 payload bytes as 48 hex digits in file order. This example
draws a white square covering the whole icon.

```sh
build/tools/elf-trim/omega-program --title SAMPLE --icon-hex ff00ff1f0000000000000000000000000000000000000000 app.elf sample.elf
```

Malformed icons fail before opening the output file. Generic kernel
admission and the program's declared service requirements are unchanged.
