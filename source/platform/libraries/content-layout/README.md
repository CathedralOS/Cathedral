# Content Layout

Pure-Omega port of `source-rs/platform/libraries/content-layout`.

Encodes content-addressed chunk and manifest records authenticated with
domain-separated BLAKE3 digests (`cathedral_blake3`). Hashes authenticate
records only; they are never application authority or object identities.
