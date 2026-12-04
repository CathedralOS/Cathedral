# Phase 7: Trust and Measurement

> Not a separate phase at the end, but a chain across every phase: each stage checks and measures the next, anchored in hardware software cannot forge. Part of the [boot sequence](boot_sequence.md). Planned, not yet implemented. The design contract lives in [Boot, Trust Chain & Recovery](../design/part_5_lifecycle/03_boot_and_trust_chain.md).

## The root of trust is hardware

The chain starts in hardware software cannot fake: a tamper-resistant chip like a Trusted Platform Module ("TPM") or secure element, or fuses burned into the SoC. Everything above earns trust by being checked against that root.

## Measure and verify, stage by stage

Before passing control, each stage does two things. It **verifies** the next stage's signature, and it **measures** it by extending a running hash into a hardware register that boot code can only append to, never reset. That hash chain is a tamper-evident log of what booted.

- Firmware verifies and measures the kernel image (Secure Boot, [phase 1](01_firmware.md)).
- The kernel checks the system realm and every component it admits against signed build records, including host-input receipts and graph-wide reproducibility status ([package system](../design/part_5_lifecycle/00_package_system.md), [distribution](../design/part_7_governance/03_store_and_economic_control.md)).

## Sealing: keys that exist only on a good boot

Hardware can **seal** a key to those measurements ([secrets & keys](../design/part_1_authority/04_secrets_and_keys.md)) and release it only when the running boot matches expected values. Disk and realm keys are sealed this way, and the user realm key is also tied to the user's credential ([phase 6](06_session_and_login.md)). A tampered boot or wrong user leaves the data unreadable, not merely access-denied.

## Attestation: proving it from outside

Hardware can sign the measurement log so a separate device or remote verifier can check what booted ([audit & provenance](../design/part_7_governance/01_audit_compliance_provenance.md)). This is the one check that survives full compromise: nothing the machine reports from inside is trustworthy, but hardware signatures cannot be forged, so an outside verifier can still distinguish a real boot from a fake one.

## Confidential boot

Confidential boot optionally runs the entire OS inside a Trusted Execution Environment (a "TEE": hardware-isolated memory that even the host OS or hypervisor cannot read). A hostile host cannot inspect or tamper with the guest, and attestation proves it runs in a genuine TEE ([Boot, Trust Chain & Recovery](../design/part_5_lifecycle/03_boot_and_trust_chain.md)). The tradeoff is opacity, which cuts against Cathedral's usual goal of inspectability.

## The honest residue

When Cathedral boots on external firmware, that firmware stays in the TCB and is hard to audit because it runs below the OS. An Omega-authored UEFI makes the reference path auditable and proves the language can write firmware, but it does not eliminate silicon, reset-state, board-init, or third-party firmware trust roots on other machines ([phase 1](01_firmware.md)).

## Next

[Phase 8: Recovery and failure](08_recovery_and_failure.md).
