# Interrupt acknowledgement ownership

Use the [harness](../boot-harness-rs/README.md) with `--canary-check` and
`legacy-timer-root-canary`. [The caller](main.omg) transfers one pending
acknowledgement through Omega's interrupt entry contract. The two invalid
callers deliberately fail type checking.

| Run `omega --check` on | Expected failure |
| --- | --- |
| [Missing transfer](invalid/missing_ack/build.omg) | A linear value remains held at return |
| [Duplicate transfer](invalid/double_ack/build.omg) | The second call reads storage already transferred |

This checks ownership at the call site. The [terminal reviewer](check-terminal/main.omg)
analyzes a supplied trace of the earlier PIC handler. The current
[installed handler](../../source/kernel/boot/uefi/runtime/interrupts/timer.omg)
is exercised by the `smoke` boot workload. The standalone compiler check
does not establish which controller operation ran.
