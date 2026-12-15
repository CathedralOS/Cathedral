# Files and window positions in the Windows workspace

[Tools](../index.md) · [Source](../../../tools/desktop/)

In a **Saved install**, create a folder in Files and put a text document
inside. After saving the document, move or resize Files, close it and
open it again. That profile and Matrix level keep both the document and
the window placement. A different user or a nested Matrix has its own
directory and placements. A **Fresh install** keeps changes in memory
until the host exits.

## What Files can see

Each user and level owns a [directory](../../../tools/desktop/files/cabinet.omg) with 32 slots shared
by folders, text files and executable files. Home is the implicit root and
takes no slot. The eight published Notes records and each installed
program's private records use separate stores.

- Names contain 1–24 printable ASCII bytes. Siblings have distinct,
  case-sensitive names. The owner rejects leading or trailing spaces,
  slash, backslash, `.` and `..`. Names never become Windows paths.
- Text uses the [Notes NTS1 format](../../../source/distribution/applications/notes/app/document/encoding.omg).
  A four-byte header precedes up to 240 lowercase letters, digits, spaces
  and line feeds.
- Imported `.cxe` files share [4 MiB per directory tree](../../../tools/desktop/files/objects.omg).
  Each image may use up to 2 MiB. Moving or renaming an executable keeps
  its private records. A name change alone cannot turn text into a program.
- [Launch](../../../tools/desktop/programs/executing.omg) an executable from its folder or the Apps view
  in Files. Each approved open starts a fresh window sharing that file's
  private records. Use **Ctrl+T** to switch to an existing window.
  To rename, move, copy or delete a file, select it in its folder.
  Close all its windows before deleting its file to release its space.
- Files offers Copy for text and executable files. A copy has independent
  content and an executable copy starts with empty private storage.
  The underlying directory also supports whole-tree copies when all
  entries and bytes fit. A failed copy leaves the tree unchanged. The
  owner refuses cycles and deletes only files or empty folders.

The [Files role](../../../tools/desktop/files/explorer.omg) receives names, kinds, local IDs, parent
links and revisions. Opening one document for editing passes that selected
record to the approved editor. The [owner](../../../tools/desktop/programs/broker.omg) checks the current
gesture, provider, catalogue, user, level and grants before applying a
reviewed change. A create requires the current directory revision. Changes
to an existing entry require its current revision. Removing a file advances
the directory clock even if it was the last file, so a delayed request
cannot overwrite a new document in a reused slot.

The selected Files handler is a local installation slot. It must still
contain a compatible CXE that can run with interaction alone. Removing the
handler or losing compatibility resets the preference. The owner rechecks
eligibility when restoring a checkpoint and issues fresh grants at launch.

## Window placement

The [window manager](../../../tools/desktop/windows/panes.omg) remembers a completed move or resize,
maximize, restore, edge snap and the user's choice of tiling. It fits the
rectangle to the current work area on launch and recomputes tiled columns
from the visible apps. Moving a window in a read-only workspace affects
the current window only. A child without storage starts with defaults.
Replacing or removing a pin clears its remembered rectangle. Windows
launched from ordinary files have instance-local geometry. Their execution
slots carry no saved placement over to the next process.

Only [local rectangles, modes and a tiling flag](../../../tools/desktop/windows/window_memory.omg)
cross a restart. Focus, stacking order, minimized state, drag capture,
ticket-specific magnification and task tickets stay transient. The
[resume choice](../../../tools/desktop/workspace/resume.omg) separately controls which stock apps reopen.

## Checkpoint extension

The [storage adapter](../../../tools/desktop/programs/services/storage.omg) keeps the two original 20 KiB
checkpoints and every package offset intact. It appends ten pairs of
20 KiB pages, selected by checkpoint parity. Each of the nine realms
has one [directory pair](../../../tools/desktop/files/archive/cabinet_archive.omg). The final pair contains
[window preferences](../../../tools/desktop/files/archive/window_archive.omg) for all realms. Every page is
addressed by a fixed local index. Only pages referenced by a checkpoint
are read.

When a directory includes executable objects, the [object archive](../../../tools/desktop/files/archive/object_archive.omg)
uses the same alternating generations. The last 16 reserved bytes per
realm hold the packed byte count and a checksum. Each bank starts
after the window pages at a fixed offset for its realm and parity.
It contains four 20 KiB pages of extent positions and private records,
then just the used portion of a 4 MiB arena. The owner checks the page
header, generation and checksum, cross-checks the extents against the
directory, validates the private records and parses every CXE again.
A missing or invalid extent rejects the whole generation. Falling back
also resets the failed generation's extents and private records.

Older checkpoints zeroed the reserved header and realm fields. Zero
means an absent extension. The handler preference fits in the checkpoint
even before the directory contains a file. A directory page must match
the realm, generation, revision and checksum. Restore validates every
name, link and record before exposing the tree. A damaged referenced
page makes that generation unusable and the owner tries the other bank.
Checksums detect damage. The desktop assumes the developer controls the
host and the plaintext checkpoint file. Logical deletion can leave older
bytes in the other bank.
