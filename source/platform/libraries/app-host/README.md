# Native app requests

[main.omg](main.omg) names operations and constructs packets for the temporary
[Rust Omega app host](https://github.com/CathedralOS/Cathedral/blob/7b8c1fa8c0a88febf0a86456f5580bc65e7cca67/source-rs/platform/libraries/omega-app/README.md).
This package supplies no services or ambient authority; each request uses the
connections granted to that process by its immediate matrix.
