# Cathedral tools

Start with the [task guide](../wiki/tools/index.md) to run a check.
To change how a command works, follow its owner below. Open the project's
`build.omg` for dependencies and the entry it selects.

| Working on | Start in | Follow |
| --- | --- | --- |
| Building or booting a guest | [boot](boot/) | [Command dispatch](boot/harness/main.omg) → [boot](boot/harness/boot.omg) → [workloads](boot/harness/workloads/) or [QEMU](boot/qemu/) |
| CINE on Windows or Linux | [desktop](desktop/) | [Entry](desktop/main.omg) → [host adapters](desktop/host/), [workspace](desktop/workspace/), [windows](desktop/windows/) or [apps](desktop/apps/) |
| Replaying guest behavior on the host | [hosted](hosted/) | [Kernel sessions](hosted/session/), [apps](hosted/apps/), [Matrix](hosted/matrix/) or [x64 interpreter](hosted/x64/) |
| Compiler and hardware contracts | [checks](checks/) | [Canary registry](boot/harness/projects/canary.omg), [source layout](checks/source-layout/) or [process boundary](checks/boundary/) |
| Producing a guest executable | [packaging](packaging/) | [User process builder](packaging/user/builder/) → [component](packaging/component/) and [linker](packaging/user/linker/) |
| Disk state | [storage](storage/) | [Volume commands](storage/volume/commands.omg) or [installation](storage/installer/commands.omg) and [cold verification](storage/installer/verify.omg) |
| Network tests and chat | [network](network/) | [Lab](network/main.omg) or [nodes](network/nodes/) |

The [boot harness](boot/harness/build.omg) coordinates builds and tests through its [tool registry](boot/harness/projects/tools.omg).
The smaller [firmware harness](hosted/boot/harness-cli/) runs isolated
entry fixtures. Code shipped in Cathedral lives in [source](../source/).
Host binaries go under `build/host/`. The existing saved guest disk in
`build/boot-harness-rs/` and CINE workspace in `build/native-workspace.bin`
keep their original locations.
