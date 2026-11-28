# UEFI calling policies

Run the Cathedral entry and service policies on Linux x86-64 with the same
calling vocabulary used by the firmware contract.

```sh
tools/uefi-calling-policy-canary/run.sh
```

The harness reviews the package, builds and runs a fresh hosted native
executable, and runs the same assertions in Psi. Set `OMEGA_BIN` to the compiler binary
or `OMEGA_REPO` to its source checkout.

The checks cover the two indirect entry arguments and their stack copies,
the console's explicit receiver, dispatch-only selection for Boot Services,
and the fifth native argument at stack offset 32. No call reaches firmware.
