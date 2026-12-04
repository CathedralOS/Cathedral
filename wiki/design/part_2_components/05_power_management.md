# Chapter 05: Power Management

> On every device with a battery, energy is a budget and wakefulness is authority. This chapter owns sleep, wake, background work, energy attribution, and the shared thermal/power envelope.

## The Legacy Model

Legacy power management sits bolted beside a scheduler that ignores energy. Wake locks are ambient strings, background execution is coarse, and battery drain gets guessed after the fact. Timers, push notifications, and vendor daemons wake the machine at will while users can only force-stop apps. Below the OS, opaque firmware and power controllers make the real clock and power calls with no OS veto.

## The Cathedral Model

Wakefulness, background execution, energy reads, and clock floors are all explicit capabilities with visible budgets and live revocation:

```omega
Capability<Power::PreventSleep(duration, reason)>   // a bounded, justified wake lock
Capability<Background::Run(BackgroundPolicy)>        // run-while-backgrounded, conditional
Capability<Power::Wake(WakeSource)>                  // be woken by a network/device event
Capability<Power::MaintenanceWindow(schedule)>       // batched deferred work
Capability<Power::Meter(target, granularity)>        // confidentiality-sensitive energy read
Capability<Power::Budget(domain, joules_or_watts)>   // a per-domain energy/power budget
Capability<Power::FrequencyFloor(class)>             // a guaranteed clock floor for critical work
```

`Background::Run` carries the most weight: backgrounded code runs only under OS-enforced conditions (charger, wifi, maintenance window, energy cap), with every joule attributed back to it.

### Arbitration among competing holders

Competing claims settle by lease, scheduling class, and shedding. A wake lock is simply an active lease: the device stays awake while any unexpired lease holds, the holder pays the attributed cost, and the user can revoke it live ([[human_permission_ux]]). Held scheduling classes (`realtime` vs. `power_saving`) outrank advisory hints, and class-shedding arbitrates the shared power envelope.

## Enforced quiescence by deprivation of means

Cathedral enforces quiescence in the OS rather than trusting apps:

1. Without a clock or wake capability, a component has no syscall to schedule a future wakeup.
2. When a domain is backgrounded, the scheduler stops dispatching it — freezing even a busy-looping foreign binary.

That gives an OS theorem over the proved scheduler and capability core: a component without clock or wake capabilities is never dispatched, even if it is foreign code. The OS can answer "is this component quiescent, and if not, who is keeping it awake" without resorting to Android-style app killing, leaking parked-car ECUs, comatose servers, or implant battery-drain attacks.

Active background work under `Background::Run(policy)` splits by code class (matching [[kernel_architecture]]): proved Omega carries a static energy/time certificate and runs without policing, while foreign code runs under reactive proxy metering with a hard suspend cutoff on overspend.

Two physical limits remain:

- **Quiescent is not zero watts.** Silicon leaks even when idle. "Provably quiescent" means provably inactive; approaching zero requires power-gating rails, not just clock-gating.
- **Power-cycling is itself a consumable.** Repeated wake/sleep cycles cause thermal fatigue and wear, so the energy model charges the transition itself — one reason maintenance windows batch wakeups.

## Energy attribution: by proxy, and metering is authority

Commodity hardware exposes no per-task power rails, and tight worst-case energy bounds are intractable. Some platforms even have per-rail accumulators hidden in firmware by policy (a gap an owned platform closes, though per-task meters still do not exist). Like every power-constrained domain, Cathedral attributes energy via measurable proxies the OS already governs — CPU cycles, radio-on, GPU-on, screen-on, and coprocessor-on time — powering a trustworthy "what drained my battery" view ([[observability_and_introspection]]).

Two rules keep proxies honest:

- **Charge the trigger, not the bystander (tail energy).** Radio, GPS, and flash tails stay high-power after the caller returns; bill the triggering capability, not whatever runs next.
- **Offloaded work is not free, it is elsewhere.** Sensor-hub, DSP, and accelerator work often dominates standby draw and hides from CPU-cycle counters, so a separate coprocessor-on proxy bills it.

Metering is a confidentiality-sensitive capability, not an ambient number: fine-grained power and frequency reads leak keys and break constant-time code. `Power::Meter` therefore attenuates by coarsening — fine-grained only over yourself or your subtree, coarse and delayed for shared battery screens — instead of ripping out energy telemetry altogether. Capabilities still cannot block a physical shared-rail voltage-droop attack from an untrusted neighbor; that requires hardware power-domain isolation ([[security_policy_and_sandboxing]]).

## The power envelope: a shared commons with four edges

Thermal and power headroom form a **shared power envelope** with four edges:

- **A sustained ceiling:** maximum package or chassis power/temperature.
- **A rate limit:** slew-bounded dP/dt so sudden load steps do not destabilize power delivery or grids; components can announce upcoming surges so the OS shapes the ramp.
- **A floor:** minimum draw when a subsystem must spend power to stay warm or alive.
- **An enclosure cap:** skin-temperature wattage limits on handhelds and wearables, well below silicon junction limits.

Allocation follows [[scheduler_and_resources]] classes, shedding best-effort and `power_saving` first to protect foreground and real-time work. Two physical constraints apply:

- **Heat is an interference channel, not only a budget.** A hot neighbor slows adjacent silicon and can make an innocent real-time task miss its deadline.
- **Shedding must de-energize.** Stopping dispatch does not save power if a device stays active; shedding must idle or power-gate the hardware.

## The frequency floor: real-time and constant-time on one primitive

Safety-critical and real-time systems sorely miss a **guaranteed clock floor**: `Power::FrequencyFloor` lets critical work reserve a minimum clock while everything else scales down, avoiding both avionics' blanket DVFS ban and pinning all RT work at max frequency. Fixing the frequency also closes data-dependent frequency side channels against constant-time code.

Three caveats apply:

- **Commodity silicon cannot hard-guarantee the floor.** Platform firmware and autonomous thermal trips can still throttle below the request, degrading the reservation to best-effort until Cathedral owns the ISA and firmware.
- **Memory-bound code does not scale linearly with clock speed,** so reservations compose with frequency-invariant cycle bounds rather than naive wall-clock scaling.
- **Slowing down does not always save energy.** On leaky silicon, race-to-idle plus deep sleep can beat running slow.

## Energy as a budget per domain

Per-domain energy isolation (`Power::Budget`, in joules or watts) enters the same capability graph, closing a gap across SDV containers, cloud tenants, avionics partitions, and network slices that isolate CPU but not energy. As above, budgets bound accounted spend, while physical rail droop still requires hardware isolation. Proxies track spent budgets on the budget-check path; wake, meter, and frequency floor act as ceilings; `Power::Budget` drives shedding.

## Boundaries: what a capability OS does not fix

- **Below-SoC physics.** Battery SOC/SOH drift, balancing resistors, RF/PA efficiency, and cell chemistry sit below the OS.
- **Commodity firmware keeps the steering wheel.** Power controllers, management engines, embedded controllers, and Smart Battery gas gauges sit above the OS on commodity hardware — making the platform our host (consistent with [[security_policy_and_sandboxing]]). Only owned hardware reclaims control.
- **Fleet and grid scale live above the node.** Datacenter power oversubscription and grid resonance sit above one node; Cathedral defines how node capabilities compose upward into facility authority ([[distributed_boundary]]).
- **Intermittent and batteryless operation** depends on checkpoint atomicity and forward progress across arbitrary power loss ([[error_model_and_recovery]], [[memory_and_persistence]]) plus a power-loss-survivable clock.

## Concerns & Design Space

- **Sleep states & device power states.** System and device power transitions form a scheduled `state` graph gated by wake authority.
- **Wake locks as bounded capabilities.** `PreventSleep` carries a lease ([[capability_lifecycle]]) and an audit-only `reason`. Enforcement comes from the lease, attribution, and live revocation, with an advisory layer flagging absurd claims (like a calculator asking for a media wake lock).
- **Maintenance windows & wake coalescing.** Batch deferred work into opportunistic or scheduled windows to amortize wake wear; behavior-based predictive coalescing stays opt-in for privacy.
- **Network wake & activation triggers.** Packet/push wakeups require `Power::Wake` ([[networking]]), and demand-activation triggers ([[service_activation]]) defer into maintenance windows without it.
- **Crash/consistency under power loss.** Sudden loss is a typed failure cause ([[error_model_and_recovery]]) over crash-consistent storage ([[memory_and_persistence]]).

## Key Questions

- Is best-effort frequency-floor degradation acceptable on commodity silicon, or does hard real-time require owned hardware?
- Can proxy attribution stay accurate enough under noisy-neighbor and NUMA effects to enforce budgets, or only to inform users?

## Omega Leverage

- Wakefulness, background execution, metering, budgets, and frequency floors are ordinary capabilities plus domains ([Omega Chapter 19: Capabilities, Reach, And Boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)), with expiring wake locks coming from [[capability_lifecycle]].
- Quiescence is an OS theorem over no-clock/no-wake domains ([[time_and_clocks]]); power states form an Omega `state` graph; frequency floors and metering tie into WCET and constant-time proofs.
- Energy accounting, thermal envelopes, and device power states remain Cathedral runtime policy.

## Open Questions

- What is the node-level schema for ramp/surge declarations, and how does it compose into fleet or facility power authority ([[distributed_boundary]])?
- How do we bound the privacy cost of predictive wake coalescing if offered?

## Related
- [[scheduler_and_resources]] — energy, the power envelope, and the frequency floor as governed resources.
- [[capability_model]] — wakefulness, background, metering, and budgets as capabilities.
- [[security_policy_and_sandboxing]] — confinement is not power isolation; the shared-rail physical channel.
- [[observability_and_introspection]] — per-component energy attribution and the "what drained my battery" surface.
- [[time_and_clocks]] — the timer/wake substrate and the power-failure-survivable clock.
- [[error_model_and_recovery]] — power loss as a failure cause; intermittent forward progress.
- [[service_activation]] — demand-activation triggers gated by the wake capability.
- [[distributed_boundary]] — how per-node power capabilities compose into a facility authority.
