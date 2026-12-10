# Cathedral Ordinary Backing

Platform library exposing Cathedral's page-backed ordinary memory grant contract
as linear Omega `Extent in OrdinaryBacking` values (`BackingClaim`):

- **Direct bounded allocation** (`allocate_bytes`, `release_backing`): rounds
  requests up to 4096-byte pages within the caller's kernel memory budget,
  verifies base alignment and non-wrapping geometry, and returns a linear
  `Extent in OrdinaryBacking` carrying the exact usable byte length without
  duplicate geometry fields.
- **Conserving local carving** (`split_backing`, `merge_backing`): splits and
  merges qualified `OrdinaryBacking` extents with checked interval conservation
  and zero kernel or allocator-provider IPC.
- **Substituted allocator provider handoff** (`transfer_exclusive_writable`,
  `accept_provider_backing`): unmaps the provider's virtual view, transfers
  exclusive writable custody over IPC while keeping backing charged to the
  provider's funding account, and maps writable + NX in the client.
