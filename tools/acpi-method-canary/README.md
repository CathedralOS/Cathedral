# Native AML method execution

This canary loads a 55-byte AML term list through the public program API and
executes its methods against the resulting namespace. The x86-64 Linux
executable checks the integer operand and the outcome of each invocation. It
also checks wrong arity on PLUS and exhaustion after one execution step on TEST.

```sh
omega --target linux_x86_64 --build-dir build/acpi-method-canary tools/acpi-method-canary/build.omg
build/acpi-method-canary/omega-program
```

ACPICA 20250404 assembled the following definitions inside a revision-2 SSDT
and evaluated the results below. The canary contains only the table payload.

```asl
Method (TEST, 0) { Return (One) }
Method (PLUS, 2) { Return (Add (Arg0, Arg1)) }
Method (BRCH, 1) {
    If (Arg0) { Return (0x2A) }
    Return (0x11)
}
Method (NEST, 0) { Return (PLUS (BRCH (One), One)) }
```

| Invocation | Integer returned |
| --- | ---: |
| TEST() | 1 |
| PLUS(18, 24) | 42 |
| BRCH(0) | 17 |
| BRCH(1) | 42 |
| NEST() | 43 |
