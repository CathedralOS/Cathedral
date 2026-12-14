# Files and named documents in the installed Matrix

The [Files role](../../../../../../wiki/spec/human_surface/compositor_and_seat.md#files-role)
belongs to one running app in this desktop. The owner provides
`Browser/Files` and `Browser/Folio` separately from the visible
program list in the installed template. Each nested Matrix resolves
its own objects. There is no in-session guest picker for replacements yet.

* Open **Apps** and click the folder or press **F**. The
  [broker](dispatch.omg) checks the placed chrome and its layout epoch.
  A repeat request selects the live instance. An ordinary launch of
  the same program gets no role.
* In **Applications**, select a program and press **Enter**. The
  [directory](catalogue.omg) lists direct executable candidates and
  supported documents. The [launch workflow](../launch/launch.omg)
  reads the selected edition through the existing scoped binding, checks
  the requesting instance through placement and starts a sibling with
  its own grants. Files receives a result ticket. It cannot select or
  close other tasks, control layout or acquire their storage.
* In **Documents**, press **F2**, type a name and press **Enter**. Approve
  creation in the bar. Names use up to 24 lowercase letters, digits or
  internal spaces. The owner stores a named NTS1 record under its
  `Documents` folder.
* Select the document and press **Enter**. Review its name and **Edit in
  Folio** in the bar. Approving offers one copy of that edition to a fresh
  editor. Type and press **F1**, then review **Save** in the bar. The owner
  checks the name, object and expected edition before publishing. A declined
  save keeps the draft in Folio. Close the shared editor before opening
  another document.

You can type immediately after opening Files or answering a document
prompt. The [bar](../../../../applications/chooser/app/session/approval.omg)
returns its local input channel and layout epoch. The Matrix
[restores keyboard focus](focus.omg) only for the group still focused
on that bar and only to the active, visible Files or shared editor
instance. The bar supplies no target. A stale handoff leaves focus alone
and never repeats a document operation.

[Review](review.omg) uses a fresh question number for each operation and
binds it to the live requester. The bar alone may answer. A new request
cannot replace the bytes awaiting approval. The editor receives only
Interaction with its [one-document session](../../../../desktop/documents/edit.omg).
[Storage](storage.omg) keeps the backing handles in the owner. Closing
the editor clears that session. Closing Files revokes its listing and
launch grant. No later occupant of the slot gets a pending approval or
the prior process's grants.

This guest view has one level of documents, one shared editor at a time
and up to 48 visible entries including applications. Applications are
listed first. The ordinary Folio launch keeps its own private collection.
An installation without the role binding keeps the regular Apps grid.
