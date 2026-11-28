pub mod admission;
pub mod catalogue;
pub mod control;
pub mod imports;
pub mod launch;
pub mod layout;
pub mod lifecycle;
mod native;
#[cfg(all(test, target_os = "linux", target_arch = "x86_64"))]
pub(crate) use native::decide as compiled_decide;
pub mod operation;
pub mod realm;
pub mod recovery;
pub mod requests;
pub mod resources;
pub mod session;
pub mod startup;
pub mod workspace;
include!("policy.rs");
