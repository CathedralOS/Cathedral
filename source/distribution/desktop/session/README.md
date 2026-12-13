# User session

[Boot Matrix](../../matrix/boot/README.md) starts this service with display,
input and storage connections and optional playback setup. It holds the task
ticket and the owner connection. The [native build](native/build.omg) selects
`UserSessionProvider` in the [shared process](../../matrix/process/program/main.omg).

[Startup](../../matrix/process/program/startup.omg) checks the supplied
connections. [Seat policy](../../matrix/process/program/seat.omg) fixes two
slots. Slot zero presents the picker or protected UI. Slot one hosts the
selected user's Matrix at the full granted extent. The picker leaves when
the user takes over. The user's own Matrix manages apps and desktop chrome.

This service shares the Matrix process machinery for input, presentation,
storage and child lifetime. Installed and nested programs enter through the
[ordinary Matrix build](../../matrix/native/build.omg) and choose their own layout.
The [trace build](trace-storage/build.omg) keeps the session policy while
measuring storage latency.
