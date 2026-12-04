//! Trap-side validation and queueing only. Page-table edits and allocation run on the boot stack.
use super::Session;
use crate::scheduler::Event;
use cathedral_kernel_contracts::memory as wire;
use cathedral_kernel_contracts::user as abi;
pub(super) fn syscall(
    session: &mut Session,
    slot: usize,
    [number, first, second, third]: [u64; 4],
    event: &mut Event,
) -> Result<u64, u64> {
    if third != 0 || (!matches!(number, abi::MEMORY_SEAL | abi::MEMORY_MAP) && second != 0) {
        return Err(abi::INVALID_ARGUMENT);
    }
    if number == abi::MEMORY_PRIVATE_ADDRESS {
        return session
            .memory
            .model
            .private_mapping(slot, first)
            .map(wire::address);
    }
    if number == abi::MEMORY_ADDRESS || number == abi::MEMORY_PAGES {
        let index = session.memory.model.access(slot, first)?;
        return Ok(if number == abi::MEMORY_ADDRESS {
            wire::address(
                session
                    .memory
                    .model
                    .mapped(slot, first)?
                    .ok_or(abi::BAD_ADDRESS)?,
            )
        } else {
            session.memory.model.entries[index].pages as u64
        });
    }
    if number == abi::MEMORY_SHARE_MUTABLE {
        return session.memory.model.share_mutable(slot, first).map(|_| 0);
    }
    if matches!(number, abi::MEMORY_MAP_SHARED | abi::MEMORY_MAP_OBJECT) {
        let index = session.memory.model.access(slot, first)?;
        let region = session.memory.model.entries[index];
        let allowed = if number == abi::MEMORY_MAP_SHARED {
            region.shared_mutable
        } else {
            region.sealed
        };
        if !allowed {
            return Err(abi::DENIED);
        }
        if let Some(mapping) = session.memory.model.mapped(slot, first)? {
            return Ok(wire::address(mapping));
        }
    }
    if number == abi::MEMORY_ALLOCATE && !(1..=wire::MAX_PAGES as u64).contains(&first) {
        return Err(abi::INVALID_ARGUMENT);
    }
    assert!(session.tasks[slot].memory_call.is_none());
    session.tasks[slot].memory_call = Some([number, first, second]);
    session
        .deferred
        .insert(crate::user_tasks::execution::deferred::Work::Memory, slot);
    *event = Event::Block;
    Ok(0)
}
