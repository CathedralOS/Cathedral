# Omega UI demo application

A standalone pure-Omega desktop application built directly over the
[Omega UI native library](../../libraries/omega-ui/platform/native/main.omg).
[process/main.omg](process/main.omg) selects ordinary (`native/`) or traced
(`native-trace/`, used by `tools/omega-ui/test_guest.py`) execution.
[process/session.omg](process/session.omg) establishes shared owner control and
interaction, polls scoped pointer/key input, drives animations, and publishes
atomic region surfaces through [process/presentation.omg](process/presentation.omg).
[process/view.omg](process/view.omg) owns the demo's controls (Theme, Reset,
Clear, Volume switch/slider, Workspace text field, and Close button).
