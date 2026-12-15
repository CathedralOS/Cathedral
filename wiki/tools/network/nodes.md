# Hosted Chat across processes and machines

[Tools](../index.md) · [Source](../../../tools/network/nodes/)

This Linux x86-64 lab runs the [desktop Chat model](../../../source/distribution/applications/chat/app/conversation.omg)
in a separate process per participant. A parent launches each branch of
Matrices with private pipes. Each Matrix validates the request, passes it
to its one child, and checks the reply. The leaf build admits only standard
input, standard output and exit. Only the outer host selects the route.
The Linux processes share a host account. This exercises separate address
spaces and Omega service limits without claiming an OS sandbox.

## Build and try two local branches

Run from a trusted Cathedral checkout. The launcher uses the paths below
relative to the working directory.

```sh
omega build --target linux_x86_64 --build-dir build/chat-leaf tools/network/nodes/leaf/build.omg
omega build --target linux_x86_64 --build-dir build/chat-node tools/network/nodes/build.omg
printf 'A Hello Bob\nB Hi Alice\n' | build/chat-node/omega-program
```

Expect `Bob received Hello Bob` and `Alice received Hi Alice`. The response
comes from each recipient's history. Without a pipe, type one line per
message and finish with Ctrl+D. The first letter selects which leaf gets
keyboard input. The leaf never supplies its caller identity. Messages
use 1–34 printable ASCII characters and a newline. Invalid input ends the
run with status 1.

The default is one Matrix per side. Supply two digits from 1 to 6 to choose
the two depths independently, for example `build/chat-node/omega-program 13`
or `build/chat-node/omega-program 66`. Each extra level adds a process and
one grant on the corresponding branch. Six levels per side use all 16
broker slots including the two roots and two leaves.

## Run a mutually authenticated pair

Use Linux machines with OpenSSL 3.5 and GNU timeout in `/usr/bin`.
Build both executables on each machine. Create a **fresh**, private fixture
directory on each, then run only the certificate command for that machine.
These disposable keys expire after one day and have no passphrase.

```sh
mkdir -m 700 build/chat-fixtures
```

On Alice's machine run

```sh
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 1 -subj /CN=alice.test -addext 'subjectAltName=DNS:alice.test' -addext 'basicConstraints=critical,CA:FALSE' -keyout build/chat-fixtures/alice.key -out build/chat-fixtures/alice.pem
```

On Bob's machine run

```sh
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 1 -subj /CN=bob.test -addext 'subjectAltName=DNS:bob.test' -addext 'basicConstraints=critical,CA:FALSE' -keyout build/chat-fixtures/bob.key -out build/chat-fixtures/bob.pem
```

Exchange **only the public .pem files** through an independently trusted
channel. Each host needs both public certificates and its own private key.
For a loopback check run both certificate commands in one fresh directory.
Start Bob first, then Alice in another terminal. For separate machines,
replace the loopback address in both commands with Bob's lab address.

```sh
build/chat-node/omega-program B 127.0.0.1:43651
```

```sh
build/chat-node/omega-program A 127.0.0.1:43651
```

Alice goes first. Alternate one message per turn. A blank line on either
turn ends the exchange. Each side checks the remote certificate and name
before prompting. The route can change without changing the expected
identity. To test refusal, start a second Bob in a separate fixture with
a new key and the same name, keeping Alice's approved certificate unchanged.
Both sides must exit unsuccessfully without prompting for a draft.

The [transport](../../../tools/network/nodes/remote.omg) is a lab adapter around OpenSSL's TLS 1.3
client and server, limited to one connection and 180 seconds. Each parent
checks its own [broker grants](../../../tools/network/nodes/relay.omg) before forwarding text. The
provider authenticates the remote host. Each host trusts its own Matrix
to select the leaf. No kernel handle crosses the link. This turn-based
protocol has no automatic retry or durable delivery receipt. If a connection
breaks after a send, the recipient may already have seen the message.

## Verification

Two QEMU 10.0.13 q35 Linux guests on an isolated VirtIO network exchanged
two messages each, then exited with status 0. Each guest held only its own
private key. Alice used one Matrix level and Bob used three. The same-name
certificate substitution check ran separately on loopback. This tests
hosted Chat. The Cathedral UEFI network lab has its own boot checks.
