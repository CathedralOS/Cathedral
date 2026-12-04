//! Root slot 0 switches between the stored picker and bundled recovery screen.
//! Only an explicit retry tries starting again. A dead picker falls back to
//! recovery; a dead recovery screen never loops automatically.
use super::*;
// 32-page card plus predecessor, shared control, and interaction writers.
const RECOVERY_PAGES: u64 = 66;
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum Login {
    Stopped,
    Starting,
    Picker,
    Recovery,
}
impl Login {
    pub(crate) fn start(&mut self, matrix: &mut RootControl, extent: [u64; 2], failed: bool) {
        #[cfg(feature = "login-recovery-probe")]
        {
            // Fail the first attempt only; manual retry must run the real path
            // lookup and start sequence.
            use core::sync::atomic::{AtomicBool, Ordering};
            static FIRST: AtomicBool = AtomicBool::new(true);
            if FIRST.swap(false, Ordering::Relaxed) {
                self.recover(matrix, extent, abi::IO_ERROR);
                return;
            }
        }
        match chooser(self, matrix, extent, failed) {
            Ok(()) => *self = Self::Picker,
            Err(code) => self.recover(matrix, extent, code),
        }
    }
    pub(crate) fn recover(&mut self, matrix: &mut RootControl, extent: [u64; 2], code: u64) {
        time::storage_sample("login-start-refused", &[code]);
        self.screen(matrix, extent, true);
    }
    pub(crate) fn waiting(&mut self, matrix: &mut RootControl, extent: [u64; 2]) {
        self.screen(matrix, extent, false);
    }
    fn screen(&mut self, matrix: &mut RootControl, extent: [u64; 2], failed: bool) {
        use crate::recovery_protocol as protocol;
        let state = if failed {
            Self::Recovery
        } else {
            Self::Starting
        };
        let mode = if failed {
            protocol::FAILED
        } else {
            protocol::STARTING
        };
        // Failed lookup leaves the existing recovery screen and input alive;
        // failed start may already have closed it.
        if matches!(*self, Self::Recovery | Self::Starting) && health(matrix)[0] != abi::PEER_CLOSED
        {
            if *self != state {
                // Clear queued input and focus before switching modes so an
                // early click does not trigger a later retry.
                request(matrix, [wire::REVOKE, 0, 0, 0, 0, 0, 0, 0]).unwrap();
                request(
                    matrix,
                    wire::route([protocol::STATUS, mode, 0, 0, 0, 0, 0, 0], 0).unwrap(),
                )
                .unwrap();
                select_user(matrix, extent).unwrap();
            }
            *self = state;
            return;
        }
        stop(matrix, 0).expect("login cleanup");
        request(matrix, [wire::RUN_PAGES, 0, RECOVERY_PAGES, 2, 0, 0, 0, 0]).unwrap();
        request(matrix, [wire::RUN, 0, 0, mode, 2, 0, 0, 0]).expect("bundled recovery admission");
        select_user(matrix, extent).expect("recovery placement");
        *self = state;
    }
    pub(crate) fn poll(&mut self, matrix: &mut RootControl, extent: [u64; 2]) -> bool {
        if matches!(*self, Self::Stopped | Self::Starting) {
            return false;
        }
        let reply = health(matrix);
        match *self {
            Self::Picker if reply[0] == abi::PEER_CLOSED => {
                // The root closes the picker once it starts the chosen user.
                // A live user binding beside a closed picker means sign-in
                // succeeded (set up next turn), not a crash.
                if realm_of(matrix, 0) != 0 {
                    *self = Self::Stopped;
                } else {
                    self.recover(matrix, extent, reply[0]);
                }
            }
            Self::Recovery if reply[0] == 0 && reply[1] == 1 => {
                cathedral_user_runtime::write(b"Cathedral desktop: sign-in retry requested\n")
                    .unwrap();
                return true;
            }
            _ => (),
        }
        false
    }
}
fn health(matrix: &mut RootControl) -> wire::Packet {
    call(
        matrix,
        wire::route([wire::HEALTH, 0, 0, 0, 0, 0, 0, 0], 0).unwrap(),
    )
}
