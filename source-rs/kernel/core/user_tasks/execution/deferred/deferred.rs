// Boot-stack work: reclaim dead tasks and memory first, advance one task start,
// then one memory call. No session borrow survives yielding.
use super::{Config, Frames, Session, arch, lifecycle};
use crate::user_tasks::execution::timing::{self, Phase as TimedPhase};
use crate::user_tasks::{Executable, Program, admission::pool::Code};

pub(super) unsafe fn step(
    session: &mut Session,
    source: &mut Frames<'_>,
    layout: &arch::BootLayout,
    image: arch::ImageRange,
    config: &Config<'_>,
) {
    let start = timing::start();
    // SAFETY: Boot stack, kernel root, exclusive session and IRQs off throughout.
    unsafe {
        lifecycle::reap(session, source);
        // Reaping can drop the last executable or escrow ref; settle credits
        // below before checking budget for a new start.
        if !session.deferred.reclaiming()
            && !session.memory.retirement_pending()
            && !session.ipc.memory_retirement_pending()
            && let Some(index) = session.deferred.next(Work::Admission)
        {
            let mut pages = [0; cathedral_kernel_contracts::memory::MAX_PAGES];
            let program = match session.launches[index]
                .code
                .expect("queued launch lacks code")
            {
                Code::Template(template) => {
                    if template < config.supervision.len() {
                        &config.supervision[template].program
                    } else {
                        &config.executables[template - config.supervision.len()]
                    }
                }
                Code::Object { region, role } => {
                    let frames = session.memory.frames_of(region);
                    pages[..frames.len()].copy_from_slice(frames);
                    &Program {
                        executable: Executable::Object(&pages[..frames.len()]),
                        arguments: [role, 0],
                    }
                }
                // Spawn refuses if the owner retries already-consumed object code.
                Code::Admitted => &Program {
                    executable: Executable::Probe(&[]),
                    arguments: [0, 0],
                },
            };
            let admission_start = timing::start();
            lifecycle::spawn(session, source, layout, image, program, index);
            session
                .timing
                .record(TimedPhase::Admission, admission_start);
        }
        crate::user_tasks::memory::process(session, source);
    }
    // Deferred work can outlive its trap even if all tasks block; keep draining
    // before yielding so no extra interrupt is needed.
    if session.waits.pending() {
        super::waits::wake(session, arch::ticks());
    }
    session.timing.record(TimedPhase::Deferred, start);
}

pub(super) fn pending(session: &Session) -> bool {
    session.deferred.any()
        || session.waits.pending()
        || session.ipc.memory_retirement_pending()
        || session.memory.retirement_pending()
}

/// An explicit boot-stack yield can run a user task even with pending work.
/// Its next trap returns to boot; idle IRQs must not skip pending work.
pub(super) fn return_to_boot(pending: bool, from_user: bool, explicit_yield: bool) -> bool {
    pending && (from_user || !explicit_yield)
}
