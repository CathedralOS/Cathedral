# Launcher presentation records

These records are an optional distribution convention for today's packaged
programs. The [native executable contract](../../../../wiki/spec/execution/executables.md)
owns the long-term format. The records have no connection to the target's
service imports, launch gate, or identity.

## Read path

1. [Catalogue](app/catalogue/catalogue.omg) uses the supplied storage
   connection to enumerate executable objects. Resolve startup roles and
   remove the launcher and Background before reading presentation data.
   The login picker uses its directory labels directly.
2. [Resources](app/catalogue/resources.omg) asks for HEAD of each visible
   object and reads its last 32 bytes at that revision. If the title is
   valid and the object is long enough, read the preceding 32 bytes too.
   Check the reply's object, revision and size before accepting either
   record. The maximum is five heads and ten inline reads per page.
3. The [decoder](policy/catalogue/resource.omg) validates the entire record
   before accepting it. Missing, unreadable, stale or invalid records leave
   a directory label or a generic icon. There is no implied trust in a
   label, even if it matches a familiar program. The launcher never runs
   code to display an icon.
4. A launch request carries the original local object. The owner checks
   current admission and service offers. Presentation reads do not pin a
   launch version or make a trusted assertion about what will run.

## Bytes on disk

All integers are little endian. The final record is the existing
`CTHTIT01` magic followed by 1–13 printable ASCII characters without
leading or trailing spaces and zero padding to 32 bytes. Display letters
are folded to capitals for the stock font.

An optional `CTHICO01` immediately precedes it. The eight magic bytes
are followed by 24 bytes in one of two encodings.

* **Shapes** use six 32-bit words in painter's order. Each has eight
  hexadecimal digits, most significant first, `ORGBXYWH`. O selects
  1 for a filled rectangle, 2 for rounded corners or 3 for a disc. RGB
  uses four bits per channel. X and Y locate the top left on a 16 × 16
  grid. W and H store the extents minus one. Shapes must fit, discs must
  be square and unused trailing words must be zero. At least one shape
  is required.
* **Bitmap** uses a 64-bit header of `0x4RGB` with all higher bits zero,
  then 16 one-byte rows from top to bottom. Bit zero is leftmost. Each
  set bit covers two horizontal grid cells in the given color. Zero bits
  keep the underlying tile.

The [sampler](app/rendering/art.omg) is bounded to the icon box. This
format contains no pointers, fonts, child surfaces, external references
or extension calls. The display protocol and its resource handles can
evolve independently.

The [packager](../../../../tools/elf-trim/README.md) writes stock artwork
for known distribution titles. An explicit icon overrides that default.
The linked desktop publishes the same resources through its local
[directory](../../../../tools/native-desktop/directory.omg). No global
catalogue, path or Matrix ancestry is needed.
