# Cathedral app packager and ELF64 trimmer

[Tools](../index.md) · [Source](../../../tools/packaging/elf-trim/)

Pure-Omega host CLI that reduces an ELF64 executable to what the Cathedral
kernel loads: the ELF64 header, program headers, and every `PT_LOAD` segment,
with section-header metadata zeroed and an optional 32-byte `CTHTIT01` display
title footer appended. A 32-byte icon can precede the title.

## Build a Cathedral image

When you own the app's source, a [presentation.json](programs.md#app-title-and-icon)
can supply its title and icon during the ordinary CXE build. The linker
and this tool use the same [record writer](../../../tools/packaging/presentation/records.omg).

To decorate a separate copy of a trusted x86-64 application, start with a
[direct Omega build](programs.md#build-a-cathedral-executable).
From the repository root run

```powershell
omega build --target windows_x86_64 --build-dir build/host/elf-trim tools/packaging/elf-trim/build.omg
.\build\host\elf-trim\cathedral_elf_trim.exe --cathedral --title NOTES build/omega-cxe/distribution/applications/notes/native/program.cxe build/preview.cxe
```

On Linux use `--target linux_x86_64` and `build/host/elf-trim/cathedral_elf_trim`.
The same command accepts a linked or trimmed Cathedral ELF as input.
For an existing CXE the tool validates the file and changes only the
resource slots. Use uppercase stock titles to select built-in artwork. For custom artwork
put `--icon-hex <48 digits>` immediately after the title, as below. Omit
both options to preserve valid trailing display records from a trimmed
input. Without records the slots stay empty.

Choose the resulting file with **Insert** in a
[Windows Matrix](../desktop/overview.md#install-a-cathedral-app).
For a quick iteration use **F6**, **F7** and **F9** to load the default
file and try a scratch store. [QEMU Preview](../boot/harness.md#try-an-independently-built-app)
uses the same file. The guest needs a kernel and Matrix built with
[CTHIMG01](../../spec/execution/executables.md#experimental-x86-64-encoding)
support. Rebuild older templates before refreshing.

`--cathedral` requires the two-region fixed-address app layout, a valid
stack and a complete service declaration. It rejects unrepresentable
images before opening the destination. Use a fresh output path. Publication
and version selection are separate steps. The harness uses
`--stage-cathedral <input.cxe> <output.cxe>` to validate and copy an
existing file byte for byte, including its original title and icon.
Use `--check-cathedral <input.cxe>` for the same validation without writing
a destination. The named installer runs this check before the desktop
size limit and volume update.

## Build and run

```bash
omega build --target windows_x86_64 --build-dir build/host/elf-trim tools/packaging/elf-trim/build.omg
./build/host/elf-trim/cathedral_elf_trim.exe --self-test
./build/host/elf-trim/cathedral_elf_trim.exe [--title <text> | --title-hex <hex>] <source.elf> <dest.elf>
```

Check cross-target portability on Linux x86-64:

```bash
omega --check --target linux_x86_64 tools/packaging/elf-trim/build.omg
```

The [bundle builder](../../../tools/boot/harness/image/bundle.omg) supplies the
distribution display title. Known stock titles get default artwork.
To supply your own [icon commands or mask](../../architecture/distribution/apps/chooser.md#launcher-presentation-records),
pass the 24 payload bytes as 48 hex digits in file order. This example
draws a white square covering the whole icon.

```sh
build/host/elf-trim/cathedral_elf_trim --title SAMPLE --icon-hex ff00ff1f0000000000000000000000000000000000000000 app.elf sample.elf
```

Malformed icons fail before opening the output file. Generic kernel
admission and the program's declared service requirements are unchanged.
