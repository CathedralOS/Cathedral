# Editing one shared document

The [edit session](edit.omg) belongs to one freshly launched Interaction
peer. The owner selects a document and retains its identity. The editor
receives a snapshot and its revision. It cannot browse the source
directory, change the target or access a Storage connection through
this protocol. A separate [Open copy](README.md) launch grants no
publication requests.

## Launch

The owner installs the selected NTS1 body as a [one-use offer](transfer.omg)
and opens the edit session at a nonzero revision before the first
instruction. The second entry argument `EDIT` invites the editor to fetch
that offer using the ordinary `READ` requests. The argument alone grants
nothing. [Folio](../../applications/folio/process/incoming.omg) accepts
a complete, valid NTS1 document and an initial `READY` status with
sequence zero. A missing body or edit session ends this launch.

## Messages

Each request and reply carries eight 64-bit words over Interaction.
No handles accompany them. These opcodes are local desktop conventions.
Offsets and lengths count bytes, including the four-byte NTS1 header.

| Request | Effect |
| --- | --- |
| `[STATUS, 0, 0, 0, 0, 0, 0, 0]` | Read the current decision without consuming it. |
| `[WRITE, length, offset, data0, …, data4]` | Append the next 40 bytes or the remaining tail. Start at zero. Use little-endian words and zero padding. |
| `[PUBLISH, expected_revision, next_sequence, 0, 0, 0, 0, 0]` | Freeze the complete candidate for owner review. |
| `[WITHDRAW, sequence, 0, 0, 0, 0, 0, 0]` | [Withdraw](README.md#one-use-requests) that pending proposal before redemption. A successful withdrawal discards the upload and returns `DENIED`. |

A successful reply is
`[0, outcome, revision, sequence, uploaded, 0, 0, 0]`.
A nonzero first word means the request failed. Length must stay fixed
between 4 and 244. Malformed or incomplete uploads cannot be submitted.
The first publication uses sequence 1. The sequence advances once per
accepted proposal, including proposals the owner later declines.
While a decision is pending, further writes and submissions fail and
leave the pending bytes intact.

## Decision and recovery

The owner checks the document codec, current grant, editor instance,
target, revision and exact candidate when processing a decision. The
owner redeems that sequence once before publishing. Only a successful
conditional update for the redeemed sequence can produce `SAVED`. The owner signals
the editor to read status when the decision changes.

| Outcome | Editor behavior |
| --- | --- |
| `READY` | Start at the offered revision. |
| `PENDING` | Keep the submitted bytes and guard against closing. Allow further local edits. |
| `SAVED` | Require the matching sequence and a newer revision. Confirm exactly the submitted bytes. |
| `DENIED` | Retain the draft. A new Save can submit a fresh proposal. |
| `CONFLICT` | Keep local changes. The source has changed and a new grant is required. |
| `REVOKED` | Discard staged bytes on the owner side. The editor keeps its local draft and cannot submit again. |

[Folio's publisher](../../applications/folio/process/outgoing.omg) checks
status on wake. An ambiguous publication stays protected until a matching
decision arrives. It never retries a publication automatically. An
approval during typing advances the confirmed snapshot while preserving
the current text, selection and undo history.
