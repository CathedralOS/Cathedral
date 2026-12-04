//! Executable handles use process-local, non-reused names, never catalog indices.
//! Code comes either from a boot template (started any number of times) or from a
//! sealed memory object pinned by a kernel reference (started once).
use alloc::vec::Vec;
use cathedral_kernel_contracts::user as abi;
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Code {
    /// Boot-supplied image by catalog index.
    Template(usize),
    /// Sealed object by region, entered with `role` as its first argument.
    /// The kernel read reference keeps its frames alive and unaliased by
    /// writers until the launch starts or is released.
    Object { region: usize, role: u64 },
    /// Object image already started: no code right remains, so this launch
    /// cannot run again from frames that may have been reclaimed.
    Admitted,
}
#[derive(Clone, Copy)]
struct Grant {
    name: u64,
    code: Code,
}
pub struct Executables {
    entries: Vec<[Option<Grant>; abi::MAX_LAUNCHES]>,
}
impl Executables {
    pub fn new(count: usize) -> Result<Self, u64> {
        let mut entries = Vec::new();
        entries
            .try_reserve_exact(count)
            .map_err(|_| abi::NO_MEMORY)?;
        entries.resize(count, [None; abi::MAX_LAUNCHES]);
        Ok(Self { entries })
    }
    /// Each template is granted once per holder; object grants are distinct.
    pub fn find(&self, owner: usize, template: usize) -> Option<u64> {
        self.entries[owner]
            .iter()
            .flatten()
            .find(|g| g.code == Code::Template(template))
            .map(|g| g.name)
    }
    pub fn install(&mut self, owner: usize, code: Code, name: u64) -> Result<u64, u64> {
        if let Code::Template(template) = code
            && let Some(name) = self.find(owner, template)
        {
            return Ok(name);
        }
        let slot = self.entries[owner]
            .iter_mut()
            .find(|g| g.is_none())
            .ok_or(abi::NO_MEMORY)?;
        *slot = Some(Grant { name, code });
        Ok(name)
    }
    pub fn resolve(&self, owner: usize, name: u64) -> Result<Code, u64> {
        self.entries[owner]
            .iter()
            .flatten()
            .find(|g| g.name == name)
            .map(|g| g.code)
            .ok_or(abi::BAD_HANDLE)
    }
    /// Consumes a single-use grant, moving its kernel reference to the reserving launch.
    pub fn take(&mut self, owner: usize, name: u64) -> Result<Code, u64> {
        let slot = self.entries[owner]
            .iter_mut()
            .find(|g| g.is_some_and(|g| g.name == name))
            .ok_or(abi::BAD_HANDLE)?;
        Ok(slot.take().unwrap().code)
    }
    pub fn at(&self, owner: usize, index: usize) -> Result<u64, u64> {
        self.entries[owner]
            .iter()
            .flatten()
            .nth(index)
            .map(|g| g.name)
            .ok_or(abi::BAD_HANDLE)
    }
    /// Drops all grants and returns regions whose kernel references the caller must release.
    pub fn close(&mut self, owner: usize) -> [Option<usize>; abi::MAX_LAUNCHES] {
        let mut held = [None; abi::MAX_LAUNCHES];
        for (slot, grant) in self.entries[owner].iter_mut().enumerate() {
            if let Some(Grant {
                code: Code::Object { region, .. },
                ..
            }) = grant.take()
            {
                held[slot] = Some(region);
            }
        }
        held
    }
}
