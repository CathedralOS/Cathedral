# Execution budgets

| Field | Value |
| --- | --- |
| Contract status | Current |
| Specification coverage | Partial |
| Implementation coverage | Partial |
| Last reviewed | 2026-10-26 |

## Executing program pays

On 2026-10-23 the owner decided that running a program spends that program's own
CPU budget within its enclosing ownership ceilings. Each program's envelope
bounds execution by itself and its descendants; it does not cover external work
those programs request from other owners.

Spawning children splits the parent's available budget rather than creating extra
budget outside that envelope. A matrix is an ordinary program role, not a
privileged scheduling class or an automatic priority boost. The scheduler
enforces limits along the ownership hierarchy without having to walk the whole
tree on every dispatch.

A service is an ordinary program that accepts requests. Neither serving requests
nor acting as a matrix grants a special scheduling class, extra budget, or the
right to bill another program. Work performed by an independently owned provider
spends that provider's budget, even while the caller sits blocked. Forwarding a
request does not transfer the caller's CPU budget or priority.

An external provider may spend its own budget serving a sandbox. That uses the
provider's authorized resources within its own ceilings; it does not raise the
sandbox's ceiling. CPU already spent stays charged if a request is cancelled or
its caller dies; cancellation never erases past usage.

## Owner-controlled subtree suspension

On 2026-10-26 the owner accepted suspension as an execution gate on an owned
program subtree. A caller with the required lifecycle authority can suspend a
program to block execution of that program and all its owned descendants. The
scheduler enforces the gate without relying on those programs to cooperate. This
applies to every program, not only matrices.

Resume removes only its matching suspension gate. Descendant gates, other
ancestor gates, ceilings, and accounting still apply; resume never mints fresh
budget or clears debt. Suspend must not report a subtree suspended while code in
that subtree can still run. Multicore enforcement and syscall shape are
implementation choices, not weaker guarantees.

Owner-controlled suspension is separate from a task parking on a notification or
calling Omega `suspend`. A waiting parent task does not implicitly suspend its
children, and readiness notifications cannot bypass a subtree gate.

Suspension keeps grants, memory, and other held custody intact. It does not
revoke storage access or destroy encryption keys. Independently owned services
stay schedulable under their own trees and may finish work already submitted;
calling a service does not make it a descendant. Resume never revives a grant
that expired or was revoked in the meantime. Session policy may use suspension
when [locking interactive access](../human_surface/compositor_and_seat.md#session-locking),
but neither operation locks a realm.

## Admission belongs to the program

Each program decides what work to accept and how to divide its capacity among
connections, using quotas, bounded queues, backpressure, rejection, or its own
request scheduling. Accepting too much work can exhaust its budget and hurt
responsiveness, but never lets it exceed its enclosing ceiling. The kernel
enforces execution budgets without interpreting application requests or billing
their downstream cost to another program.

An interaction need not have a single payer. An app rendering a large image and
a compositor scaling it each pay for their own execution, including the cost of
their own policies.

## Scope and deferred mechanisms

Caller-funded execution and CPU donation are deferred and are not required for
the shipped coordination service. Any future CPU delegation requires a
demonstrated workload and a separately accepted general capability contract for
ordinary programs, never a privileged service class.

This partial contract leaves out fairness, priority inheritance, hard real-time
guarantees, exact kernel or interrupt cost attribution, CPU ceiling enforcement
granularity, and metering of storage, network, or device usage.
[Memory budgets](memory_budgets.md) separately cover backing conservation,
retained charges, and allocator delegation; they do not imply CPU donation.

## Implementation evidence

The [Rust scheduler](../../../source-rs/kernel/core/scheduler/README.md) charges
measured execution up the executing account's ownership chain and blocks
exhausted branches. Independent providers spend their own tree's budget while
serving requests from other trees. This matches the accepted baseline; the lab's
timer granularity, overrun debt, and kernel cost attribution remain
experimental, not production timing guarantees.

Budget-exhaustion gating alone does not prove authorized suspend and resume. The
[lifecycle outcome](../../../TASKS_RUST.md#next-work-in-recommended-order)
tracks subtree suspension, nested gate composition, and session-lock acceptance.

The broader [scheduler design](../../design/part_2_components/01_scheduler_and_resources.md)
holds research on scheduling, physical reservations, and other resource families.
