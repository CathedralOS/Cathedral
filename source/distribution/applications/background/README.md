# Replaceable background

Start at [app/main.omg](app/main.omg): acquire presentation, verify the refused
storage request, paint a changed grant, then wait for a wake or lifecycle request.
[model.omg](app/model.omg) names the session, completed operations and requested
work. The app keeps one surface per grant and paints the current matrix-local
dimensions. It owns no input keys, storage or descendants.

The matrix resolves `Background` in its own realm, so replacing that executable
changes the backdrop without changing the kernel, compositor or chrome. The
current app is a solid fill. Wallpaper, animation and role-selection UI remain
distribution choices; retry and fallback belong to the owning matrix.

The installed process starts at [process/main.omg](process/main.omg).
It establishes owner control before the broker, drives this same app model,
and waits on owner requests plus presentation notifications.
[exchange.omg](process/exchange.omg) keeps answering owner control while a broker
request is pending, without replaying that request or advancing the app model.
`presentation.omg`
encodes actual service packets; there is no Rust host packet between it and the
runtime. [native/main.omg](native/main.omg) supplies component packaging and
`native/process.json` declares the existing interaction-only import and channel
request. This path passes the candidate ordinary desktop, three-level fresh/cold
nesting and startup-failure recovery. An intermittent nested close timeout also
reproduces in the Rust baseline. Normal F5 installs this process: see
[the current tasks](../../../../TASKS_RUST.md).

The [independent control test](../../lab/omega-harnesses/background/main.omg)
in [`omega-apps-test`](../../lab/omega-harnesses/README.md) holds a real
poll while issuing HEALTH, LOSS and malformed owner requests. Background
receives interaction alone. The runtime must refuse its storage probe.
The fixture changes the display grant and checks a fresh surface and exact
paint dimensions, including after owner disconnect. It also refuses a
create or paint request. The app polls once to recheck the grant. A changed
grant allows a fresh surface. A withdrawn view makes the app wait for a wake.
An unchanged grant must end the task with the original error. The fixture
checks collection and budget recovery after each launch.
[The hosted desktop policy tests](../../../../tools/omega-user/policy-test/README.md)
exercise the app model directly in Omega.
