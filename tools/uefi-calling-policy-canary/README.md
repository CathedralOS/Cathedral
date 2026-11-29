# UEFI calling policies

Run the Cathedral entry and service policies on Linux x86-64 with the same
calling vocabulary used by the firmware contract.

```sh
tools/uefi-calling-policy-canary/run.sh
```

The harness builds and runs a fresh hosted native executable. Set `OMEGA_BIN`
to the compiler binary or `OMEGA_REPO` to its source checkout. Add `--psi`
to run the same assertions through the interpreter after native execution.
Omega `115110a7` refuses the UTF-8-qualified reason field when the interpreter
constructs a policy rejection. Omega merged the fix for record and case
fields in `2b80ce15`. [Omega #6586](https://github.com/CathedralOS/Omega/pull/6586)

The checks cover the two indirect entry arguments and their stack copies,
the console's explicit receiver, dispatch-only selection for Boot Services,
and the fifth native argument at stack offset 32. No call reaches firmware.
