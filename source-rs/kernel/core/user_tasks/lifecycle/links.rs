//! Refreshes only link edges connected to a newly started task.
use super::Session;
use crate::user_tasks::next_epoch;

pub(super) fn admit(session: &mut Session, slot: usize, names: &[u64]) {
    for (index, link) in session.links.iter_mut().enumerate() {
        if link.model.admit(slot, names[index]) {
            // Link epochs are bounded alongside task starts. We check for
            // exhaustion before mapping a child, so tickets never wrap or repeat.
            let epoch = next_epoch().expect("link epoch exhausted");
            session.ipc.prepare_pair(
                link.endpoint_base,
                link.model.spec.client,
                link.model.spec.service,
                epoch,
            );
        }
    }
    crate::user_tasks::execution::waits::wake(session, cathedral_arch::ticks());
}
