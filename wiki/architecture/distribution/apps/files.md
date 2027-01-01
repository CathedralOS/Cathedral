# Files

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

[Source](../../../../source/distribution/applications/files/)

Files shows the application and document metadata offered to one
[Files role](../../../spec/human_surface/compositor_and_seat.md#files-role)
in the current Matrix. Its [process manifest](../../../../source/distribution/applications/files/native/process.json) imports only
Interaction. The app never gets a Storage endpoint, reads the contents of a
document or launches a child. The owner decides which requests to offer, what
to approve and which sibling program to start.

Opening the executable as an ordinary app shows **Files access unavailable**.
Launch it through the Files shortcut after choosing it for that role. A title,
icon or startup argument cannot confer that role.

### Browse

- Choose **Applications** or press **Right**. Type the beginning of a
  program name to narrow the list. **Up** and **Down** move the highlight.
  Press **Enter**, select **Open** or click a row twice to request a launch.
  The same gestures on **Documents** open a folder locally or request a
  document. Use **Left** to return to Documents.
- Where the owner offers ordinary executable files, each appears in
  Applications and its own folder. Launch it from either view. Use the
  folder view to rename, copy, move or delete it when the owner permits.
  Launch-only entries have no file operations.
- Use **Backspace** to remove one letter, then go up a folder. Selecting
  the current tab clears a filter. **F1** reloads the listing.
- On Documents, choose **+ Note** (**F2**) or **+ Folder** (**F3**).
  Type a name and press **Enter**. Names can contain up to 24 letters,
  digits or spaces. The current keyboard mapping enters lowercase letters.
- Use **Rename** (**F4**), **Copy** (**F5**) or **Move** (**F6**) on a
  selection. Copy asks for another name in the current folder. Move offers
  a destination folder and, where applicable, Home. **Delete** opens a
  confirmation step. Submitting a form requests a decision from the owner.
  Review the owner's prompt before approving the operation.

The first page is Applications when the owner only lists programs. Controls
follow the owner's available operations. An owner can reject an operation,
including a name conflict, unsupported transfer or stale selection.

### Build and test

From the repository root with the [Omega and LLVM tools](../../../tools/packaging/programs.md)
installed on Linux x86-64, run

```sh
omega build --target linux_x86_64 --build-dir build/host/harness tools/boot/harness/build.omg
build/host/harness/cathedral_harness --build-cxe "$PWD" "$(command -v omega)" linux_x86_64 distribution/applications/files/native
omega build --target linux_x86_64 --build-dir build/files-view-check source/distribution/applications/files/check/build.omg
build/files-view-check/omega-program
```

For the [Windows build](../../../tools/packaging/programs.md#build-a-cathedral-executable)
use `distribution/applications/files/native` as the source directory.
Both hosts produce `build/omega-cxe/distribution/applications/files/native/program.cxe`.
The [CINE process check](../../../tools/hosted/folio.md#files)
runs that executable against a simulated owner.

### Code path

[Process startup](../../../../source/distribution/applications/files/process/main.omg) uses the same owner-aware
[Interaction transport](../../../../source/distribution/applications/files/process/service.omg) as Notes. On wake,
[discovery](../../../../source/distribution/applications/files/process/directory.omg) checks any outstanding ticket. It waits
for a decision before asking for another listing, fetching up to 48 rows
on a change or explicit refresh.
Rows from interrupted or malformed lists are discarded. The
[metadata wire](../../../../source/distribution/desktop/documents/browser.omg) binds each request to
the displayed listing epoch, selected ID and revision. A new listing
cancels unfinished forms. No operation is retried automatically.

[Input](../../../../source/distribution/applications/files/app/input.omg) selects rows in the [model](../../../../source/distribution/applications/files/app/model.omg).
[Page composition](../../../../source/distribution/applications/files/app/page.omg) and [rasterization](../../../../source/distribution/applications/files/app/raster.omg) feed
[three retained strips](../../../../source/distribution/applications/files/process/view.omg) of a centered 240 × 144 view.
The [model check](../../../../source/distribution/applications/files/check/main.omg) exercises filtering, disabled actions,
stale requests, folder navigation, pointer edges and painted pixels.
After Files replaces a listing or submits a request, it consumes the rest
of the queued input without activating another item. This continues across
poll batches while the owner reports more input. Releases and cancellations
still update the input channels. A lost listing clears the visible targets
and preserves the state of a held button until its release.
