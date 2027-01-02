# Network lab

[Tools](../index.md) · [Source](../../../tools/network/)

For separate Chat processes, configurable Matrix depths and mutual TLS,
see [Hosted Chat across processes and machines](nodes.md).
For native Cathedral tasks, try [sibling Matrices](#sibling-matrices-in-one-cathedral-guest)
or [two Cathedral guests](#chat-between-two-cathedral-guests).

## Paired guest and loopback peer

On Linux x86-64 with QEMU and OVMF, set the compiler, library and LLVM paths
as in the [boot harness](../boot/harness.md). Run the broker checks and
the paired guest from the repository root.

```bash
omega build --target linux_x86_64 --build-dir build/checks/net tools/network/build.omg
build/checks/net/cathedral_network_lab
omega build --target linux_x86_64 --build-dir build/host/network-harness tools/boot/harness/build.omg
build/host/network-harness/cathedral_harness --boot "$PWD" "$OMEGA_BIN" linux_x86_64 network-pair 60000 256 "$QEMU" "$OVMF" "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
```

The peer binds only IPv4 loopback. The [socket waits](../../../tools/network/readiness.omg)
use Omega's network provider on both targets. Sockets are nonblocking and
reads follow a readiness event. Host-only tests wait two seconds, a paired
peer waits 60 seconds and a standalone peer waits five minutes per receive.
The fixed Chat greeting includes the word Windows on both hosts.

On Windows x64, select **Network test · QEMU ↔ Windows (headless, no install)** in VS Code and press F5. The terminal reports the result. This builds the harness, guest and CINE peer, starts QEMU after the peer binds and checks both exits. There is no desktop window or disk install. The normal QEMU and Windows launchers are unchanged.

For the same test from a terminal with the F5 tools on PATH, use the following commands. The harness stages a disposable ESP. See `build/boot-harness-rs/network-pair/serial.log` for the guest transcript.

```powershell
omega build --target windows_x86_64 --build-dir build/host/network-harness tools/boot/harness/build.omg
.\build\host\network-harness\cathedral_harness.exe --boot "$PWD" (Get-Command omega.exe).Source windows_x86_64 network-pair 60000 256 (Get-Command qemu-system-x86_64.exe).Source - $env:OMEGA_LIBRARY_ROOT $env:LLVM_BIN
```

### Resolve the approved peer in QEMU

Run the paired command above with `network-dns` in place of `network-pair`.
The [guest provider](../../../source/distribution/lab/network/native/resolve.omg)
sends a UDP question on VirtIO-net after the broker accepts the send.
The [loopback peer](../../../tools/network/resolver.omg) replies only to the
fixture's exact A question for `chat.test`. It never forwards names. Both
sides require the lookup before Chat can succeed. Look for
`DNS chat.test matched approved endpoint` in
`build/boot-harness-rs/network-dns/serial.log` before the host exchange.

The [lookup](../../../source/platform/libraries/network/lookup.omg) owns one
pending question per endpoint. It checks both endpoints, the transaction ID,
the echoed question, the direct A or AAAA answer and the deadline. Success,
cancellation and expiry retire the question. The provider supplies the ID
and enforces address policy. This isolated test uses a tick-derived ID and
a pinned address. It provides no authentication, recursive resolver, cache
or new network authority.

```bash
omega build --compare-tests --build-dir build/checks/lookup source/platform/libraries/network/build.omg
```

## Run the Windows checks without QEMU

Build from the repository root with the same compiler and Omega library as F5.

```powershell
omega build --target windows_x86_64 --build-dir build/host/network-lab tools/network/build.omg
.\build\host\network-lab\cathedral_network_lab.exe
```

The host lab binds two ephemeral loopback datagram sockets. A bounded readiness wait makes missing replies fail the check. The guest desktop and Store receive no network authority.

## A scoped client on Linux x86-64

The [service](../../../source/platform/services/network/service.omg)
authenticates each handle against the endpoint supplied by its owner.
[Grants](../../../source/platform/services/network/grants.omg) scope
connections to one interface and service. The [accounting path](../../../source/platform/services/network/account.omg)
charges each shared ancestor once. Releasing a queued message restores
queue space while its rate charge remains until the next second.

Check the platform without a NIC or any peer using the compiler and
library from [the migration notes](../../../TASKS_RUST.md#current-omega-migration).
The [tests](../../../source/platform/services/network/delivery_test.omg)
send a full page payload, check rate and flow limits and reuse a
revoked slot. They cover both directions of a queued flow.

```bash
timeout 240 omega build --compare-tests --build-dir build/broker-tests source/platform/services/network/build.omg </dev/null
```

The [Network guest example](https://github.com/CathedralOS/Network/tree/3b52803fc47f615aab352f3a56a6037de2a61be7/examples/cathedral)
adds the real [shared page](../../../source/platform/services/network/ipc/page.omg)
and [VirtIO](../../../source/platform/drivers/virtio-net/driver.omg)
paths. Check out that revision as `Network` beside `Cathedral` and run
the following command from Cathedral's root. This checks the actual
application's sources and bindings with the local platform packages.

```bash
(cd ../Network && timeout 180 omega --check --verify --target linux_x86_64 examples/cathedral/build.omg </dev/null)
```

Only the provider task receives the NIC grant. A client exchanges
messages of at most 1200 bytes on dedicated channels. The provider
supplies the caller identity and clock. A page tag identifies a
conversation and confers no authority. The provider validates the
permitted request and destination before touching a socket. The
driver's `transmit` operation issues at most one submission, then
polls completion within the caller's budget. A false result may mean
the device has already accepted the frame. Do not repeat that
submission on the assumption that nothing was sent.

For the full [three-boot guest smoke test](https://github.com/CathedralOS/Network/pull/163),
use the kernel and host utility instructions in that example. Substitute
the Cathedral revision under test for the kernel checkout and pass
`MIGRATE=0` to the final `smoke` target. This leaves the platform
packages unchanged in the deployment archive. Keep the separate
host utility pins.

The guest lab uses synthetic peers on isolated loopback. It accepts
one address for the test name and checks every body byte of a fixed
HTTP response. DNS and HTTP in that example provide no server
authentication. Use only the fixed synthetic messages in that lab.
[Remote application data](../../spec/execution/components_and_matrices.md#remote-peer-identity)
requires a live grant and authentication of the specified peer. The
test does not add desktop network grants.

### Reusing a dedicated broker channel

The [control words](../../../source/platform/contracts/network/control.omg)
describe one service supplied to an authenticated endpoint. The provider
chooses its [binding](../../../source/platform/services/network/binding.omg),
including the caller, listener and grants. The application never supplies a
route or grant number in a control request.

Use [conversation](../../../source/platform/services/network/ipc/conversation.omg)
with one receive owner and one outstanding control operation. The client
calls `call_until` with `OPEN` and flow zero. On `Ready`, tag each payload
page with the returned flow. `CHECK` and `CLOSE` require that exact handle.
Treat `Invalid` as terminal for the channel. After a timeout, a late reply
could otherwise be mistaken for the next operation.

On the provider side, `step` consumes control requests and charged payloads.
Keep the handle from a `Message` event with any asynchronous work and pass
it to `respond`. The reply path checks the handle against the active binding
before charging or publishing the response. A stale page is dropped. A
stale close cannot terminate the next conversation, even if the provider
reuses a slot. The broker tests cover both outcomes of a live check before
and after revocation and reject replies with reserved words or another
operation or handle.

## Sibling Matrices in one Cathedral guest

The [chat-siblings profile](../../../tools/boot/profiles/chat-siblings.json)
boots without a NIC. The [parent](../../../source/distribution/lab/network/siblings/main.omg)
lends one launch to each sibling Matrix. Each starts a separate Chat task
with no launch or device. The two fixed drafts travel as frozen pages through
the Matrices and the parent's delegated route. Each leaf checks the other
greeting in its own history before acknowledging delivery. This is a
headless check. Use the two-pane workspace below for keyboard input.

On Linux x86-64 with QEMU, a combined OVMF firmware image and Omega installed,
run these commands from the repository root.

```sh
omega build --target linux_x86_64 --build-dir build/chat-harness tools/boot/harness/build.omg
build/chat-harness/cathedral_harness --boot "$PWD" "$(command -v omega)" linux_x86_64 chat-siblings 60000 256 "$(command -v qemu-system-x86_64)" /usr/share/ovmf/OVMF.fd "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
```

Expect both receipt lines in either order in
`build/boot-harness-rs/chat-siblings/serial.log`. The parent checks both
child exits before printing `Cathedral sibling Chat verified`. The harness
also requires the initial program to return zero.

## Chat between two Cathedral guests

Each guest runs a parent, one Matrix, the [same Chat leaf](../../../source/distribution/lab/network/siblings/leaf.omg)
and a [dedicated provider](../../../source/distribution/lab/network/endpoint/main.omg).
Only the provider receives VirtIO-net. Each guest's broker uses local slots for
the app and provider. No remote process ID is imported. Alice retries her
fixed greeting while Bob boots. Bob delivers one greeting and replies once.
Use this for a scripted exchange, with a fresh stream for each run.

The host connects each private QEMU Ethernet stream to a TLS adapter.
The adapters authenticate each other. The guests trust those adapters
and the local host account. The guests see ordinary Ethernet frames, so
the receipt markers alone cannot attest to TLS or to a remote app's identity.
Use a private checkout and check both adapters' logs. No guest key, host
bridge or Internet route is needed.

### Prepare a loopback pair

Use the Linux harness build above, QEMU with the `stream` backend and
OpenSSL-enabled socat (tested with 10.0.13 and 1.8.0.3 respectively).
Generate both [disposable certificate fixtures](nodes.md#run-a-mutually-authenticated-pair).
Stage the common binaries once before running two harnesses in one checkout.
The `chat-build` mode uses Alice's profile and stops before launching QEMU.

```sh
build/chat-harness/cathedral_harness --boot "$PWD" "$(command -v omega)" linux_x86_64 chat-build 60000 256 "$(command -v qemu-system-x86_64)" /usr/share/ovmf/OVMF.fd "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
mkdir -p -m 700 build/boot-harness-rs/chat-bob build/boot-harness-rs/chat-alice
```

Start Bob's adapter, then Alice's, from the repository root. Each stops
after one connection or the timeout. Check that both report TLS 1.3,
matching certificate names and a listening Unix socket before booting.

```sh
keys=build/chat-fixtures
dir=build/boot-harness-rs
timeout 150 socat -d -d OPENSSL-LISTEN:43661,bind=127.0.0.1,reuseaddr,verify=1,cafile="$keys/alice.pem",cert="$keys/bob.pem",key="$keys/bob.key",commonname=alice.test,min-version=TLS1.3 UNIX-LISTEN:"$dir/chat-bob/chat.sock",mode=0600 &
```

```sh
timeout 150 socat -d -d OPENSSL:127.0.0.1:43661,verify=1,cafile="$keys/bob.pem",cert="$keys/alice.pem",key="$keys/alice.key",commonname=bob.test,min-version=TLS1.3 UNIX-LISTEN:"$dir/chat-alice/chat.sock",mode=0600 &
```

Launch both guests together. Require a pass from each harness and check
the two `serial.log` files under the directories above for the opposite
greeting, `Cathedral peer Chat verified` and a zero exit.

```sh
build/chat-harness/cathedral_harness --boot "$PWD" "$(command -v omega)" linux_x86_64 chat-bob 60000 256 "$(command -v qemu-system-x86_64)" /usr/share/ovmf/OVMF.fd "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN" &
bob=$!
build/chat-harness/cathedral_harness --boot "$PWD" "$(command -v omega)" linux_x86_64 chat-alice 60000 256 "$(command -v qemu-system-x86_64)" /usr/share/ovmf/OVMF.fd "$OMEGA_LIBRARY_ROOT" "$LLVM_BIN"
alice_status=$?
wait "$bob" && test "$alice_status" = 0
```

To check rejection, generate a second Bob certificate and key with the same
name in a separate directory. Point only Bob's `cert` and `key` at them and
repeat the adapter commands. Alice should report certificate verification
failure. Stop there without booting the guests.

## Chat routing

The [two-pane workspace](../desktop/overview.md#try-the-two-chat-panes)
and [routing checks](../../../tools/network/rooms/main.omg) share the same Chat app and broker.
Run the checks on Linux x86-64 with the commands below. Success is silent.

```sh
omega build --target linux_x86_64 --build-dir build/chat-rooms tools/network/rooms/build.omg
build/chat-rooms/cathedral_chat_checks
```

The checks include simultaneous sends, history wrap, malformed input,
backpressure, six levels of delegation on each side, delay, stale handles,
withdrawal and an independently required Bob endpoint refusing an echo
substitute. Local endpoint numbers are scoped to this broker.

## Run the guest and peer separately

Build the lab above and the harness in the next section first. Run the Windows peer in one terminal, then start the guest in another. The peer waits up to five minutes per receive. The [CINE adapter](../../../tools/network/cine.omg) runs Chat on an isolated client/provider pair using the [desktop transport](../../../tools/desktop/transport/bus.omg). The linked client receives a frozen page through the scheduled kernel session. Only the Windows provider opens a socket. This command runs a console lab independently of the desktop and saved workspace.

```powershell
.\build\host\network-lab\cathedral_network_lab.exe chat
```

```powershell
.\build\host\harness\cathedral_harness.exe --boot "$PWD" (Get-Command omega.exe).Source windows_x86_64 network-chat 60000 256 (Get-Command qemu-system-x86_64.exe).Source - $env:OMEGA_LIBRARY_ROOT $env:LLVM_BIN
```

The [sample](../../../source/distribution/lab/network/chat/chat.omg) exchanges fixed greetings. The initial process starts a provider with the sole NIC grant and a [nested Matrix](../../../source/distribution/lab/network/native/nested.omg) with only the Chat launch. Chat receives no device or launch authority. Its parent forwards the first request through the supervisor to the provider. Each hop takes a private snapshot from a read-only page. The provider applies its own limits and sends a UDP/IPv4 frame. The [Windows peer](../../../tools/network/peer.omg) checks the source and destination before answering. The Matrix revokes the host grant, checks that retrying the old flow and reconnecting both fail, then supplies a simulated peer on an isolated interface. The same running Chat task checks a shorter second reply so a replay of the first cannot pass. This is a minimal parent process exercising Matrix policy, independent of the stock graphical desktop. The [platform IPC adapter](../../../source/platform/services/network/ipc/page.omg) accepts 1–1,200 bytes on a one-shot shared page. Each tunneled greeting carries a distinct test pattern through byte 1,200, checked by the receiver. The demo uses loopback ports 41670 and 41671 for an Ethernet tunnel and documentation addresses inside it. Any process on the same host could impersonate a peer. There is no internet route, encryption or identity proof.

### Follow a connection

1. Chat asks its supplied provider to `OPEN` on a dedicated channel. The [eight-word request](../../../source/platform/contracts/network/control.omg) has no caller ID, host, port or grant selector. The [provider binding](../../../source/platform/services/network/binding.omg) associates the channel with the caller and the available route.
2. The provider checks both grants and returns a link-local flow handle. Chat exchanges a page tagged with that handle. A tag only correlates data with an active conversation. The broker checks the authenticated endpoint and charges its budget on every send.
3. After withdrawal, the child observes `CHECK` and `OPEN` refusals over [guest IPC](../../../source/platform/services/network/ipc/conversation.omg). The Matrix supplies a different binding. Chat opens it, sends a deliberately stale page, then sends the shorter greeting. The stale page must be rejected before the greeting can pass. Chat then sends `CLOSE`. The [CINE control check](../../../tools/network/control.omg) uses the same messages and dispatch on a scheduled pair.

The [Matrix policy](../../../source/distribution/lab/network/native/routes.omg) drives one serial conversation per dedicated channel. Each platform step accepts a control frame or a data page and can wait until a deadline. A reply must match the flow captured at intake, even if the provider has rebound the channel since then. The test tries a late completion from the previous flow as well as a stale inbound page. The Matrix loop bounds the number of steps and charges the provider clock. The [client](../../../source/distribution/lab/network/native/nested.omg) and the two relays now bound their waits as well.

### Cancelling a guest exchange

The two network lab profiles supply a clock to their supervisors. Chat
also supplies clocks to the leaf and provider. Each process computes
deadlines locally. The leaf uses one 10,000-tick deadline for its whole
conversation. The Matrix reuses its own deadline when waiting upstream.
No absolute timestamps cross a process boundary.

The [page receiver](../../../source/platform/services/network/ipc/page.omg)
uses timed IPC before accepting a queued attachment. There is one receiver
per channel. The upstream wait watches both its caller and the reply link.
Closure or another caller request ends this serial exchange. Caller
readiness takes priority if both are ready. On failure, the owner closes
the dedicated channels and cancels outstanding children. A failed control
call ends the conversation so a delayed reply cannot satisfy a later call.
Stopping a wait cannot recall a frame already sent.

The [Chat supervisor checks](../../../source/distribution/lab/network/native/cancellation.omg)
exercise silence, a timed-out OPEN and a cancellation racing a queued page.
The failed waits clear the payload, and only the fixture drains the abandoned
channels. The isolated DHCP profile has no shared-page grant. The normal
desktop receives no network access.

## Verify the device without a peer

The [network-test profile](../../../tools/boot/profiles/network.json) runs separately through the normal harness. Use the F5 compiler, library and LLVM paths.

```powershell
omega build --target windows_x86_64 --build-dir build/host/harness tools/boot/harness/build.omg
.\build\host\harness\cathedral_harness.exe --boot "$PWD" (Get-Command omega.exe).Source windows_x86_64 network-test 60000 256 (Get-Command qemu-system-x86_64.exe).Source - $env:OMEGA_LIBRARY_ROOT $env:LLVM_BIN
```

The [guest](../../../source/distribution/lab/network/native/main.omg) launches a child with the sole device grant. [Acquisition](../../../source/distribution/lab/network/native/acquire.omg) uses the [driver](../../../source/platform/drivers/virtio-net/driver.omg) to request a DHCP lease, check the offer and ACK against the lab subnet, resolve the router by ARP, match one ICMP echo reply and release the device. The [DHCP codec](../../../source/platform/libraries/network/dhcp.omg) covers direct initial acquisition only. It intentionally excludes relays, option overload, renewal and persistent configuration. The lab uses the guest clock for the transaction ID. This is a disposable isolated network. The [kernel aperture](../../../source/kernel/boot/uefi/runtime/devices/queue_pair.omg) owns DMA addresses and reset. This lab requires Q35 slot 00:19.0, a legacy VirtIO PCI I/O BAR, 256 or 1,024 entries per queue and a low memory pool. It reserves sixteen pages beside the tablet queue. A single outstanding descriptor per direction and byte register calls prioritize bounded operation over throughput. There is no IOMMU or general physical NIC support here.

### Queue compatibility

Use the queue size observed after selecting each queue. On Debian QEMU
10.0.13 the device properties reported 256 while the live legacy register
and both queue status records reported 1,024. The previous kernel stopped
with code 12 before Chat transmitted. Debian QEMU 7.2.22 advertised 256
and the same guest passed.

Each direction has an independent 32 KiB region. The [layout](../../../source/platform/drivers/facts/pc/legacy_net.omg)
keeps the device's full used ring separate from the 2 KiB packet buffer
and the kernel's size field. The kernel still owns both PFNs, reuses
descriptor zero after completion and denies every other size before
enabling bus mastering. The userspace grant remains 2,064 bytes. The
[hosted test](../../../tools/network/queues/main.omg) compares both layouts and every wrapping
16-bit completion index with the [split queue port](../../../source/platform/libraries/virtio/queues/split.omg).
It also tests every 16-bit queue size with Omega 51901d1fca68 and 7c4e09cba19.

```sh
omega build --target linux_x86_64 --build-dir build/network-queues tools/network/queues/build.omg
build/network-queues/cathedral_network_queues
```

With the revised 51901d1fca68 kernel (SHA-256
`18331dc268c8280e402e6e327cae4fc00339006c0853f62119bdd8abe1b5f26c`)
and unchanged Chat bundle, both QEMU versions passed under q35/Haswell
TCG and OVMF 2025.02. Direct boots used a Linux build of the lab's CINE
responder with a process timeout in place of Winsock's socket option.
The guest's fixed greeting still says Windows. This control does not
exercise the Windows launcher. The isolated network test passed on
10.0.13. Setting `rx_queue_size=512` on 7.2.22 produced the expected
return code 3 before DHCP discovery.

Start at [the broker](../../../source/platform/services/network/service.omg). The provider binds each owner number to a live link, supplies monotonic whole seconds, and chooses the matching listener. Its [grant table](../../../source/platform/services/network/grants.omg) limits each entry to one interface and service. These are local routing labels with no remote identity guarantee. Only provider policy may issue roots. Never deserialize a caller, time, listener or grant table from child memory.

Eight flows each have one bounded message per direction. A full slot returns busy without overwriting the previous message. Both directions draw on the union of the endpoints' ancestor budgets, once per distinct grant. Bytes count in fixed one-second windows. Closing frees queue and flow capacity and leaves spent bandwidth charged. A revoked subtree loses undelivered messages. The provider must separately close associated OS sockets. Bytes already sent cannot be recalled.

[Policy tests](../../../tools/network/policy.omg) exercise nested delegation, ownership, cross-interface and service rejection, queue contention, throttling, stale handles and disconnect. [Windows exchange](../../../tools/network/udp.omg) drives the provider side over Winsock. The lab uses trusted host code to stand in for caller bindings.

The [stream test](../../../tools/network/stream.omg) opens TCP connections on IPv4 and IPv6 loopback. It checks a wrong-service denial before opening any socket, withdraws a nested grant, closes the associated connection, checks EOF on its peer and replaces the connection with an isolated service. The [stream adapter](../../../source/platform/services/network/streams/transfer.omg) handles short reads and writes. It expects a blocking worker, a known frame length and provider-configured timeouts.

[IPv6 UDP](../../../source/platform/libraries/network/udp6.omg) takes a provider-supplied next hop and supports one fixed header. [Address queries](../../../source/platform/libraries/network/dns.omg) handle a single direct A or AAAA response with an exact question echo and a pointer to the question name. [Fixtures](../../../tools/network/names.omg) check mismatch, truncation and invalid pointers without contacting an external resolver. An answer grants no route. The provider must still bind the resolver, choose a transaction ID and check the returned address against policy. There is no resolver daemon, neighbour discovery or general IPv6 routing yet.

## Optional cryptography check

With a trusted Windows x64 build of [libsodium](https://doc.libsodium.org/) available to the DLL loader, run the separate test below. The [provider](../../../source/platform/libraries/network/sodium/provider.omg) uses the library for random nonces, secretbox authenticated encryption, Ed25519 signatures, SHA-256 and secret erasure. The check covers modified messages and ciphertext and retirement of ephemeral keys. Keep the provider inside the trusted key owner. This experiment supplies no key exchange, identity binding, replay protection or persistent keys. Neither the desktop nor the ordinary lab depends on this DLL.

```powershell
omega build --target windows_x86_64 --build-dir build/host/network-crypto tools/network/crypto/build.omg
.\build\host\network-crypto\cathedral_network_crypto.exe
```

## Optional TLS check

With trusted Windows x64 OpenSSL 3 DLLs on the loader path and a configured `openssl` CLI, create a disposable test certificate in a new directory under ignored build output. Use a fresh fixture for each run. If the CLI needs a configuration path, set `OPENSSL_CONF` to your installation's openssl.cnf first.

```powershell
New-Item -ItemType Directory build/tools/network-tls-fixture
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 1 -subj /CN=chat.test -addext "subjectAltName=DNS:chat.test" -keyout build/tools/network-tls-fixture/key.pem -out build/tools/network-tls-fixture/cert.pem
omega build --target windows_x86_64 --build-dir build/host/network-tls tools/network/tls/build.omg
.\build\host\network-tls\cathedral_tls_check.exe
Remove-Item -LiteralPath build/tools/network-tls-fixture/key.pem,build/tools/network-tls-fixture/cert.pem
```

The [local TLS adapter](../../../source/platform/services/network/tls/session.omg) connects a client and server using a bounded pair of memory BIOs. The [test](../../../tools/network/tls/main.omg) checks an empty trust store, an explicitly trusted server and a hostname mismatch. Only the verified session can deliver data. File paths and the expected name are trusted provider configuration. This does not choose a system trust store or add TLS to the guest transport.
