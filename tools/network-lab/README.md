# Network lab

Build from the repository root with the same compiler and Omega library as F5.

```powershell
omega build --target windows_x86_64 --build-dir build/tools/network-lab tools/network-lab/build.omg
.\build\tools\network-lab\omega-program.exe
```

The Windows lab binds two ephemeral loopback datagram sockets. A short receive timeout makes missing replies fail the check. The guest desktop and Store receive no network authority.

Start at [the broker](../../source/platform/services/network/service.omg). The provider binds each owner number to a live link, supplies monotonic whole seconds, and chooses the matching listener. Its [grant table](../../source/platform/services/network/grants.omg) limits each entry to one interface and service. These are local routing labels with no remote identity guarantee. Only provider policy may issue roots. Never deserialize a caller, time, listener or grant table from child memory.

Eight flows each have one bounded message per direction. A full slot returns busy without overwriting the previous message. Both directions draw on the union of the endpoints' ancestor budgets, once per distinct grant. Bytes count in fixed one-second windows. Closing frees queue and flow capacity and leaves spent bandwidth charged. A revoked subtree loses undelivered messages. The provider must separately close associated OS sockets. Bytes already sent cannot be recalled.

[Policy tests](policy.omg) exercise nested delegation, ownership, cross-interface and service rejection, queue contention, throttling, stale handles and disconnect. [Windows exchange](udp.omg) drives the provider side over Winsock. The lab uses trusted host code to stand in for caller bindings.
