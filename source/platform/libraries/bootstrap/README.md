# Matrix Bootstrap and Resource-Offer Library

Reusable platform library implementing the client and broker sides of
launch-established Matrix bootstrap and bounded resource offers:

- `connector.omg`: process-local `MatrixClient` singleton over
  `Kernel::matrix_connector`, unidirectional ring framing (`ring_init`,
  `ring_publish`, `ring_read_wait`), permanent close/revocation with no
  revival, explicit partial-acceptance cleanup (`accept_duplex_offer`), direct
  `SubsystemClient` calls without broker lookups, and parent-side `BrokerLink`.
- `offers.omg`: bounded zero-heap `OfferQueue` (`MAX_OFFERS = 8`) with
  `ST_QUEUE_FULL` overflow backpressure, offer-before-wait staging,
  `(recipient_slot, recipient_incarnation)` binding, foreign/stale/replay
  refusal, cancel-vs-accept settlement, and declared import ceiling resolution.
