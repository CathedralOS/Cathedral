mod admission;
mod behavior;
mod catalogue;
#[cfg(windows)]
mod code;
mod control;
mod declaration;
mod image;
mod imports;
mod launch;
mod layout;
mod lifecycle;
mod realm;
mod recovery;
mod requests;
mod resources;
mod session;
mod startup;
mod workspace;
#[cfg(windows)]
include!("fixture.rs");
#[cfg(all(target_os = "linux", target_arch = "x86_64"))]
use crate::policy::compiled_decide as decide;
