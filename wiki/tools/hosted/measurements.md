# Hosted and guest checks on Linux x86-64

[Tools](../index.md) · [Source](../../../tools/boot/harness/)

Run the [hosted suites](../boot/harness.md#choosing-a-hosted-check) for app decisions
and reproducible IPC failures. Use [boot modes](../boot/harness.md#reading-boot-times)
for installed behavior. The original runs used a Xeon host. The
[cache measurements](#rechecking-unchanged-native-suites) used an AMD host.
Compare timings within each experiment and repeat them on your hardware.

## Setup

- Cathedral [3eb1c2b4](https://github.com/CathedralOS/Cathedral/commit/3eb1c2b48a9c2476c0899691889140da0ad6ef3c) with harness timings. The driver executable was built with Omega `e1d91b054fd`. The policy measurements used a copy of the test and sources matching [21bc114e](https://github.com/CathedralOS/Cathedral/commit/21bc114ebe92556c7750ce6cc4cce4b51f844a03).
- Release Omega [a2c7dfc721a](https://github.com/CathedralOS/Omega/commit/a2c7dfc721a77409a721909b6d34be5057ead6bd) for the timed tests, boot tools and guest. Its installed branch fix landed in [Omega #13498](https://github.com/CathedralOS/Omega/pull/13498). Compiler SHA-256 was `48e349402bdc845ef024be907bc54c67be432b2077b274d93df220c91cf302df`.
- Debian 13, Linux 6.18.64, Xeon Platinum 8573C, four CPUs of quota, 32 GiB memory limit. Clang and LLD 19.1.7.
- Ubuntu QEMU 8.2.2 (`1:8.2.2+ds-0ubuntu1.20`), Q35, Haswell, one vCPU, TCG, 256 MiB. The local launcher supplied the unpacked libraries, firmware search path and writable snapshot directory. QEMU warned that TCG lacked PCID, x2APIC, TSC deadline, HLE, INVPCID and RTM. No KVM device was exposed.
- QEMU executable SHA-256 was `774bfda7b6e41beece5b3abff3568b08b268e0df126eb3b301c1d533a25f2510`. OVMF.fd SHA-256 was `7104ea759145e347d036a48045c38a7c24fb8885b314a9366f61e5b682429186`.

## Edit to result

Run `--hosted <repo> <compiler> policy both <library>` once, then change the
realm and its expected values in the disposable copy of
[colors.omg](../../../tools/hosted/matrix/bridge/colors.omg) from 43 through 48, one
step per run. The test runs the whole policy suite. Each row begins after
the edit was saved and includes child process startup. Native execution is
timed separately from the build.

| Phase | Initial run | Median of five edits | Range |
| --- | ---: | ---: | ---: |
| Compile and interpret | 3.256 s | 3.142 s | 2.901–3.190 s |
| Native build | 3.486 s | 3.659 s | 3.541–3.848 s |
| Run built program | 644 µs | 553 µs | 435–1,099 µs |

The native executable is useful for rerunning a fixed case. For an edit,
the cost of rebuilding dominated the assertions. A JIT or CPU model would
leave that cost in place.

## Installed guest comparison

Use the [boot harness](../boot/harness.md) with a 240,000 ms timeout and the
profile above. Start with empty tool and guest output directories for
the selected mode, excluding the already built top-level harness. Keep
the resulting outputs for three more runs. The OS file cache stays warm.
These are local observations. The desktop cold run shared the host with
some packager checks. A failed launch with a read-only snapshot directory
and earlier compiler refusals are excluded.

Each `desktop-colors` run makes a disposable guarded disk and boots it
three times. The first boot sets up a user and saves amber. The second
starts from amber `d18b35`, saves blue `315ca8`, closes the app and checks
blue on reopen. The third verifies the same blue across a cold boot.
The two `COLORS_RESULT` lines and `GUARDS OK` were present on every
successful run. The hosted scenario observed the same color sequence at
the rectangle submissions. Only the guest checked the final pixels, serial
markers and disk. Transient pixel mismatches while waiting for a frame
do not count as a final assertion.

Times are seconds. Warm columns give the median and range of three runs.
Desktop phases sum the three boots within each run before taking the
median. The outer command includes extra tool checks and disk verification.
Do not add the individual medians to reconstruct a run.

| Phase | Smoke cold | Smoke warm | Desktop cold | Desktop warm |
| --- | ---: | ---: | ---: | ---: |
| Whole command | 288.295 | 8.980 (8.831–9.160) | 1,004.656 | 163.413 (162.594–164.441) |
| Host tools | 46.243 | 0.032 (0.032–0.034) | 47.931 | 0.040 (0.036–0.055) |
| Kernel image | 239.186 | 6.358 (6.327–6.491) | 236.259 | 6.272 (6.050–6.436) |
| ESP and profile | 0.031 | 0.011 (0.007–0.014) | 639.170 | 99.133 (98.994–99.668) |
| Smoke launch through successful marker | 2.767 | 2.415 (2.408–2.760) | — | — |
| Launch to QMP | — | — | 0.231 | 0.203 (0.202–0.238) |
| QMP to serial readiness | — | — | 14.793 | 14.885 (14.813–15.069) |
| Scenarios and shutdown | — | — | 42.354 | 42.686 (42.342–43.062) |

The smoke marker covers firmware, kernel startup, W^X, eight timer wakes,
a user syscall and a contained user fault. Desktop readiness includes
starting the services. Neither interval isolates firmware alone.
In the warm desktop runs, the median time driving the first boot was
35.033 seconds. Toggle and reopen took 4.097 seconds and cold verification
took 3.595 seconds, each including shutdown.

## Improving image preparation

The packager reads the 163,881,832-byte compiler for kernel and desktop
component receipts. Profiling the actual dependency command showed that
hashing dominated the smoke image check. A change to
[SHA-256](../../../tools/packaging/component/packager/sha256.omg) uses wrapping word
arithmetic and processes whole 64-byte blocks directly. All 231 rows of
the kernel input record were byte-identical for the same paths and bytes.
The compiler, guest, digest algorithm and invalidation rules stayed fixed.

The second set used the same Cathedral tree with only the packager change
from [#747](https://github.com/CathedralOS/Cathedral/pull/747) applied.
The fresh smoke run took 255.787 seconds including 47.536 for host tools,
205.818 for the kernel image, 0.014 for the ESP and 2.364 through the
guest marker. These single cold runs include compiler and host variability.
The desktop comparison reused the prepared component cache.

| Warm phase | Original median | Updated median | Updated range |
| --- | ---: | ---: | ---: |
| Smoke total | 8.980 | 4.324 | 4.212–4.365 |
| Smoke image check | 6.358 | 1.899 | 1.873–1.935 |
| Smoke launch through marker | 2.415 | 2.332 | 2.264–2.357 |
| Desktop total | 163.413 | 85.467 | 84.089–85.713 |
| Desktop image check | 6.272 | 2.012 | 1.815–2.129 |
| Desktop ESP and profile | 99.133 | 26.452 | 26.229–27.155 |
| Desktop launch to QMP | 0.203 | 0.171 | 0.156–0.226 |
| Desktop QMP to readiness | 14.885 | 14.461 | 14.415–15.078 |
| Desktop scenarios and shutdown | 42.686 | 41.755 | 41.099–41.796 |

Across the two sets, eight smoke boots and 21 desktop boots passed.
The largest remaining desktop interval is the scenario itself, including
setting up the user and checking Notes. Keep the full suite for persistence.
For a change confined to a save decision, run the policy assertions first.

## Rechecking unchanged native suites

This follow-up uses Cathedral [#903](https://github.com/CathedralOS/Cathedral/pull/903)
with the [hosted cache](../boot/harness.md#reusing-a-hosted-build). The compiler,
QEMU and OVMF hashes match the setup above. The host was a Linux 6.18.64
AMD EPYC 7763 machine with four CPUs of quota and a 32 GiB memory limit.

At that revision `all` included four suites. Current builds also run
[Chooser](chooser.md). Prime
`--hosted <repo> <compiler> all cached <library>` and confirm a verified
build for every suite on a second run. With no guest running, time `all native`
once and `all cached` three times, keeping the same paths and files.
Check each run's exit status and each suite's execution time. A hit skips
the build and still launches the test.

| Suite | Fresh build | Median input and output check |
| --- | ---: | ---: |
| Policy | 3.497 s | 1.524 s |
| Session | 15.080 s | 1.534 s |
| Colors | 16.743 s | 1.569 s |
| Notes | 16.662 s | 1.570 s |

The whole command took 51.994 s with fresh builds and 6.178 s
(6.128–6.369 s) on a hit, including the four process launches. An edit
to an input requires compilation and another measurement before the
result can be reused. For a single fresh build, `native` avoids both
measurements.

To test invalidation in a disposable copy, prime Colors, then introduce a
syntax error in [the shared transport](../../../tools/hosted/session/kernel/transport.omg).
The compiler rejected the change and the harness stopped. Restoring the
source and replacing the Colors executable with Notes forced a rebuild
and the Colors assertions ran. A missing compiler also failed. Editing the
transport during compilation prevented publication of a new record.

### Installed app comparison

The [five installed app scenarios](../../architecture/distribution/labs/apps.md#installed-app-scenarios)
share a single kernel and controlled providers. In three warm
`omega-apps-test` runs, the median kernel image check took 1.772 s,
staging took 7.137 s and QEMU launch through the final marker took
10.133 s (9.982–10.143 s). Every run required the Colors pass line before
Notes and a clean exit. Each fixture checked its budgets after every case.

A separate `desktop-colors` run with the same compiler and firmware took
487.263 s including 394.275 s to prepare the desktop profile. Several
components needed their first build and the host was also compiling test
tools. The three QEMU runs accounted for 65.159 s. Both result lines showed
`315ca8`, including the cold reopen, and the disk guards passed. Earlier
frame mismatches during polling were transient.

The two-boot `notes-test` and `notes-recovery-test` commands took
62.600 s and 106.973 s respectively, including 29.084 s and 59.913 s
of staging. These were individual runs with a warm kernel. Both checked
the two private notes after reboot, their history and quota, and intact
guards. The recovery variant also required the error state, replacement
of the stalled storage provider and reconciliation before continuing.

Choose hosted checks for protocol and app changes. Choose the supervised
guest to catch mistakes in native admission, channel custody, shared
images and cleanup. Keep the multi-boot desktop run for persistence,
actual screen contents and input across the full stack. The workloads
and initial build states differ, so dividing these times would give a
misleading speedup.

### Rebuilding only Colors

After [#908](https://github.com/CathedralOS/Cathedral/pull/908), the first
Colors case also reads back an uncertain save. Prime the suite, temporarily
return revision 1 for the committed amber bytes in the [fixture](../../../source/distribution/lab/omega-harnesses/colors/storage.omg)
and check for failure in suite 3 at step 39. Restore revision 2, time a
successful `omega-apps-test`, then repeat without editing. These are
individual observations on the AMD host above with both apps installed.

| Phase | Shared package | Separate packages |
| --- | ---: | ---: |
| Successful command after restoring the revision | 64.262 s | 43.441 s |
| ESP and profile within that run | 51.165 s | 30.001 s |
| Unchanged repeat | 20.441 s | 20.218 s |

The [package split](../../architecture/distribution/labs/apps.md#rebuilding-one-fixture)
removed Colors from the Notes build inputs. The Notes receipt's hash and
timestamp stayed fixed during the failing and restored runs. Both fixtures
still ran on every successful boot. The change saves work after an edit to
one fixture. Warm guest execution time remained about the same.

### Chooser catalogue replay

Use [`--hosted ... chooser both`](chooser.md) for a fresh
run, then prime `chooser cached`. Repeat the latter three times without
editing. Time a warm [`omega-chooser-test`](../../architecture/distribution/labs/apps.md#chooser-catalogue)
with QEMU TCG, OVMF and 256 MiB on the same machine. Both paths start
six pickers against the same directory rows and reply headers.

With Omega `a2c7dfc721a`, the median cached command took 1.578 s
(1.480–1.671 s). The median input and executable check took 1.569 s.
The median native child ran in 586 µs including process launch.
The guest command took 16.167 s, including 10.802 s from QEMU launch
to the marker. Only the guest checks native IPC, sealed page transfer,
owner replies, image bytes and cleanup.

As a control, change the malformed cursor in
[`first_reply`](../../../source/distribution/lab/omega-harnesses/chooser-cases/catalogue.omg)
from 52 to 51. Both builds must pick up the change. The host now sees a
valid page in the wrong-cursor case. The installed picker requests the
continuation and the fixture fails at suite 2 step 41, round 5.
Restore 52 and require both runs to pass.

### Checking the compiler across five suites

On Linux x86-64 with Omega `a2c7dfc721a`, the component packager took
1.406 s to hash the 163,881,832-byte compiler alone. Enumerating and
hashing the Chooser package dependencies alone took 0.011 s. These
individual observations motivated sharing the compiler measurement.

Prime `--hosted <repo> <compiler> all cached <library>` once per version.
With no guest running, time the outer command three more times. Require
five verified builds, five test executions and exit status zero each time.
The baseline is [#919](https://github.com/CathedralOS/Cathedral/pull/919).

| Compiler measurement on five hits | Warm range | Median |
| --- | ---: | ---: |
| Once per suite | 7.734–8.067 s | 7.773 s |
| At the start and end of the command | 3.717–3.723 s | 3.717 s |

The new run still hashes local inputs, helper tools, library contents
and output separately for each suite. In one run the first check took
1.544 s, the next four took 0.168–0.216 s each and the final compiler
check took 1.390 s. A separate `chooser cached` hit took 1.600 s.

Use a disposable checkout and compiler copy for negative checks. Removing
or replacing that compiler after the first hit caused the final check to
fail. With a pending rebuild it failed before compilation. Substituting
the Notes executable for Colors rebuilt only Colors. A second source edit
during Chooser compilation kept the previous record byte-identical and
ran the fresh output.
They check the command sequence and count writes without desktop setup.
