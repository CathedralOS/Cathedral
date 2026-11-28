# Hosted desktop policy tests

This program links the shipping Background, Colors and Notes Omega applications and the Chooser interaction policy for a Linux host. It supplies protocol replies directly to each application's state machine. The assertions exercise Colors reopening an MC01 document, Background handling unavailable storage, Notes using a temporary document and encoding NTS1, and Chooser wrapping keyboard selection.

Run both backends from the Cathedral root with the current Omega compiler.

```sh
omega packages update --project tools/omega-user/policy-test --target linux_x86_64
omega run --target linux_x86_64 tools/omega-user/policy-test/build.omg
omega build --target linux_x86_64 --build-dir build/desktop-policy-test tools/omega-user/policy-test/build.omg
build/desktop-policy-test/omega-program
```

An assertion failure raises Trap. Both programs exit with status zero when all assertions pass. These tests run on the host. The independent process and UEFI system tests use the Cathedral user ABI.
