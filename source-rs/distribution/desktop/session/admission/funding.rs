//! Splits the owner's conserved resource budget before starting the root matrix.
use super::*;
#[cfg(feature = "shell")]
use cathedral_user_runtime::resources;
use cathedral_user_runtime::task::Executable;
pub(super) fn assign(root: Launch) -> Result<(), Error> {
    let capacity = task::available_slots()?;
    assert_eq!(capacity, if cfg!(feature = "shell") { 26 } else { 4 });
    #[cfg(not(feature = "shell"))]
    let pressure = Executable::at(2).is_ok();
    // Child reservations return to the owner when the root exits; re-fund each
    // replacement explicitly because restarts never mint budget. Limits match
    // each profile's root matrix: the shell root holds the user matrix's images
    // alongside replacements and lends the user matrix its own reader budget.
    cathedral_user_runtime::resources::assign(root, limits())?;
    root.assign_slots(capacity)?;
    // Include the root's private-memory frames as well as the launch pool.
    // Static accounts start with both; passing only launch frames would strand
    // the private-memory allowance in this owner.
    root.assign_memory(
        (capacity + 1) * abi::ADMISSION_ALLOWANCE_FRAMES as u64 + limits().private_pages,
    )?;
    // The shell loads normal apps from storage, but keeps the recovery screen
    // loadable when Login is missing or broken.
    #[cfg(feature = "shell")]
    root.allow_executable(Executable::at(0)?)?;
    #[cfg(not(feature = "shell"))]
    for index in 0..if pressure { 3 } else { 2 } {
        root.allow_executable(Executable::at(index)?)?;
    }
    Ok(())
}

pub(super) fn limits() -> cathedral_user_runtime::resources::Limits {
    // Small labs reserve writer, reader, and notification budget for SOURCE,
    // display, two storage links, root/child control, nested/app storage, and
    // child image allowances. F5 reserves full hub capacity.
    cathedral_user_runtime::resources::Limits {
        private_pages: if cfg!(feature = "shell") {
            1024
        } else if cfg!(feature = "notes") {
            153
        } else {
            45
        },
        reader_pages: if cfg!(feature = "shell") {
            16384
        } else if cfg!(feature = "notes") {
            153
        } else {
            37
        },
        channels: if cfg!(feature = "shell") {
            224
        } else if cfg!(feature = "notes") {
            45
        } else {
            49
        },
    }
}

#[cfg(feature = "shell")]
pub(super) fn reset() {
    // Root is idle and all transferred endpoints are closed. Restore root's
    // fixed limits before measuring; keeping them all in the owner would exceed
    // the per-account cap, while total capacity stays conserved.
    let root = Launch::at(2).unwrap();
    root.assign_slots(0).unwrap();
    root.assign_memory(0).unwrap();
    resources::assign(root, funding::limits()).unwrap();
}
#[cfg(feature = "shell")]
pub(super) fn snapshot() -> [u64; 12] {
    let resources::Budget { limits, used } = resources::budget().unwrap();
    let physical = resources::physical_budget().unwrap();
    let notifications = cathedral_user_runtime::notification::budget().unwrap();
    [
        task::available_slots().unwrap(),
        physical.reserved,
        physical.charged,
        limits.private_pages,
        limits.reader_pages,
        limits.channels,
        used.channels,
        used.private_pages,
        used.reader_pages,
        ipc::budget().unwrap().charged_handles,
        notifications[1],
        notifications[3],
    ]
}
