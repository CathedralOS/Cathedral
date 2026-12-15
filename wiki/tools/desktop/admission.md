# Running apps in CINE

[Tools](../index.md) · [Source](../../../tools/desktop/)

Use **Ctrl+T** for all running applications in the visible Matrix.
The page arrows and **Up** and **Down** reach entries beyond the first
page. The bar's [Chooser](../../../tools/desktop/workspace/launcher/launcher.omg) still asks for three task rows.
The owner keeps the active ticket among those three. Selecting a
running program reuses its ticket. The full [Tasks list](../../../tools/desktop/apps/monitor.omg)
also shows running applications opened from ordinary objects in Files.

## What a launch reserves

The [owner](../../../tools/desktop/programs/services/tasks.omg) derives the current reservation from published
instance tickets before every new launch. The host's [default allowance](../../../tools/desktop/programs/funding.omg)
is local to each Matrix. A smaller owner allowance can reduce each
resource independently. A refused launch leaves all tickets and focus
intact. Closing an application returns the reservation when the ticket
retires. Covering, minimizing or parking it keeps the reservation.

| Reservation | Application | Nested Matrix | Local allowance |
| --- | ---: | ---: | ---: |
| [Interpreter RAM](../../../tools/hosted/x64/core/state.omg), 4 KiB pages | 800 | 1,600 | 6,400 |
| [Surface pixels](../../../tools/hosted/x64/core/services/mail.omg), 4 KiB pages | 256 | 512 | 2,048 |
| [Guest instructions](../../../tools/desktop/programs/guest.omg) per application scheduling pass | 24,000 | 0 | 192,000 |

The RAM charge covers the interpreter's full private address backing.
Surface backing includes the staged and published copies of eight
16-page image layers. Linked fallback programs reserve the same
allowance as their executable equivalents. A child retains backing
for its bar and background in its parent's account. It has its own
application allowance and only runs application turns when selected.
The host budgets the current shell, Files role and utility controls
separately. **Monitor** reports the sum of the two application backing
charges in KiB. The desktop preallocates interpreter storage, so this
figure measures reservations and excludes host process overhead.

The default supports eight ordinary clients or six alongside a nested
Matrix. Current backing includes two stock applications, two pinned
installations and eight execution contexts for ordinary files. These
all draw from the same allowance. For example, all eight can be file
windows if no other applications are running. Files and the shell
retain their own control surfaces when the application budget is full.
Selecting an entry in Tasks focuses it. Opening the same file again
starts a separate instance with the same private records.
The native guest keeps its existing three-position workspace and
kernel-enforced budgets. Both use the same [ticket catalogue](../../../source/distribution/matrix/service/children/workspace/catalogue.omg).

[Admission checks](../../../tools/desktop/checks/funding_checks.omg) run with the desktop suite.
They exercise independent resource refusals, cancellation, ticket reuse
protection, a parked child, paged task selection and the Chooser view.
