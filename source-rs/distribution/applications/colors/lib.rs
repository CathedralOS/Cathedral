#![no_std]
//! Colors probes for the recursive desktop lab and host tests for the Omega component.
#[cfg(target_os = "none")]
mod session;
#[cfg(target_os = "none")]
pub use session::{LEFT, Probe, RIGHT, run_probe};
#[cfg(test)]
extern crate std;
#[cfg(all(test, target_os = "linux", target_arch = "x86_64"))]
mod native;
#[cfg(all(test, any(windows, all(target_os = "linux", target_arch = "x86_64"))))]
mod tests;
