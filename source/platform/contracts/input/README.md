# Input Contracts

Pure-Omega port of `source-rs/platform/contracts/input/{input.rs,description.rs}`.

Defines the physical-key wire `Event` codec (`input.omg`) and bounded 3-word
virtual-channel `Description` hints (`description.omg`, with strict RFC 3629
UTF-8, control-character, and canonical NUL-padding validation). Imports only
sibling platform contract metadata helpers.
