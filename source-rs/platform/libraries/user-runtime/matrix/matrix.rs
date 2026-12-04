// Matrix startup connections: parent builds them, child loads them.
// Handles name local channels, never global services or disk paths.
// Parent setup and rollback: admission/admission.rs.
use crate::{Error, abi, ipc::Handle, services::Wake, task::Environment};
pub use cathedral_platform_contracts::imports;

/// Typed view of a v1 matrix environment with optional storage.
/// Missing storage is `None`, never a dummy endpoint that fails calls.
pub struct OptionalConnections {
    pub interaction: (Handle, Handle),
    pub wake: Wake,
    pub storage: Option<(Handle, Handle)>,
}
impl OptionalConnections {
    pub fn load(environment: &Environment) -> Result<Self, Error> {
        if !matches!(environment.len(), 3 | 5) {
            return Err(Error(abi::INVALID_ARGUMENT as i64));
        }
        Ok(Self {
            interaction: (
                environment.endpoint(0).unwrap(),
                environment.endpoint(1).unwrap(),
            ),
            wake: Wake::Copied(environment.endpoint(2).unwrap()),
            storage: environment.endpoint(3).zip(environment.endpoint(4)),
        })
    }
}
pub struct Connections {
    pub interaction: (Handle, Handle),
    pub wake: Wake,
    pub storage: (Handle, Handle),
}
impl Connections {
    pub fn load(environment: &Environment) -> Result<Self, Error> {
        if environment.len() != 5 {
            return Err(Error(abi::INVALID_ARGUMENT as i64));
        }
        Ok(Self {
            interaction: (
                environment.endpoint(0).unwrap(),
                environment.endpoint(1).unwrap(),
            ),
            wake: Wake::Copied(environment.endpoint(2).unwrap()),
            storage: (
                environment.endpoint(3).unwrap(),
                environment.endpoint(4).unwrap(),
            ),
        })
    }
}
