# Cathedral Scoped Self-Coordination Registry

Reusable bounded, zero-heap self-coordination registry for admitting Matrices
and scoped coordination brokers (`wiki/spec/communication/ipc.md`):

- Records authenticated child identity (`exec_digest`, namespace-scoped
  `loc_digest`, incarnation, and grant ceiling) solely at admission time.
- Enforces `{ executable_restriction, location_restriction, endpoint }` tuples:
  refuses unrestricted endpoints, rejects restriction downgrades, ignores
  caller-claimed identity bytes, and isolates identical paths across namespaces.
- Elects one atomic first participant (`Starting` -> `Ready`), refuses rival
  first registrations even across silence/timeout, queues bounded peer
  introductions, supports discovery revocation without tearing down existing
  connections, and retires registrations only on confirmed child death.
