# Native AML method execution

This canary loads a 214-byte AML term list through the public program API and
executes its methods against the resulting namespace. The x86-64 Linux
executable checks integer results, object types, byte contents and error outcomes. It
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
Name (DATA, Buffer () { 0x41, 0x42, 0x43, 0x44, 0x45 })
Method (TEXT, 0) { Mid ("ABCDE", One, 3, Local0) Return (Local0) }
Method (BYTE, 0) { Mid (DATA, 2, 2, Local1) Return (Local1) }
Method (LBUF, 0) { Return (Buffer (4) { 0x11, 0x22 }) }
Name (PACK, Package () { 0x11, 0x22, 0x33 })
Method (SBUF, 0) { Return (SizeOf (DATA)) }
Method (SPKG, 0) { Return (SizeOf (PACK)) }
Method (SLOC, 0) { Mid ("ABCD", One, 3, Local0) Return (Subtract (SizeOf (Local0), One)) }
Method (SARG, 1) { Return (SizeOf (Arg0)) }
Method (SSTR, 0) { Return (SARG ("XYZ")) }
```

| Invocation | Result |
| --- | ---: |
| TEST() | 1 |
| PLUS(18, 24) | 42 |
| BRCH(0) | 17 |
| BRCH(1) | 42 |
| NEST() | 43 |
| TEXT() | String `BCD` |
| BYTE() | Buffer `43 44` |
| LBUF() | Buffer `11 22 00 00` |
| SBUF() | 5 |
| SPKG() | 3 |
| SLOC() | 2 |
| SSTR() | 3 |

The q35 DSDT's DBUG method also subtracts one from the size of a local.
The native check uses that expression on its own. SARG(17) returns
`UnsupportedValue` under the port's pinned size-query contract. ACPICA
returns 8 for that integer in a revision-2 SSDT.

The canary reads returned objects from the program's retained store. It also
checks insufficient result-byte and result-object quotas, a String missing
its terminator within the active frame, a rejected parent operand, a full
object store and a discarded literal.
