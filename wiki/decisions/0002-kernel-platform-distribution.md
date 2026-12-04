# ADR 0002: Kernel, platform and one distribution

**Accepted 2026-10-09.** Replaces ADR 0001's flat layout and moves distribution
composition into target source; provenance, contract ownership, and testing
rules stay unchanged.

Cathedral ships one kernel, one shared OS platform outside the kernel, and one
built-in distribution in a single monorepo. Forks can swap out
`source/distribution/` without needing a multi-distro framework.

Both source trees put boot, core, and CPU code under `kernel/` and services,
drivers, and libraries under `platform/`. Contracts and kernel-safe primitives
stay shared. `distribution/` owns shell, settings, apps, defaults, and boot
composition — starting with the boot profile read by the host harness.

Dependencies flow from distribution to platform, never upward. Userspace
targets contracts, not kernel internals. Capture and input services live in
platform; look-and-feel and workflows live in distribution. Trusted owners
still enforce grants and recovery.

Reorganizing folders does not isolate userspace by itself. Rust still builds
one UEFI/kernel binary using the upstream UEFI crate and a thin startup shim,
and boot still links the UART while passing in port I/O hooks from the kernel.

The [layout document](../architecture/repository_layout.md) defines the tree
and dependency rules; host checks enforce them.
