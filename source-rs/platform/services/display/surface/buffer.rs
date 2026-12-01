//! Consume an immutable pixel lease. Validate the whole payload before scanout.
use super::{Surface, abi, wire};
use cathedral_kernel_contracts::framebuffer;
use cathedral_user_runtime::{Error, memory::Shared};
impl Surface {
    pub(super) fn buffer(
        &mut self,
        x: u64,
        y: u64,
        width: u64,
        height: u64,
        handle: u64,
    ) -> [u64; 6] {
        let result = self.blit(x, y, width, height, handle);
        [
            result.err().map_or(0, |Error(code)| code as u64),
            0,
            0,
            0,
            0,
            0,
        ]
    }
    fn blit(&mut self, x: u64, y: u64, width: u64, height: u64, handle: u64) -> Result<(), Error> {
        // Even malformed geometry completes an authorized offer, so the caller
        // can reclaim it after the error reply. Foreign handles still fail closed.
        let region = Shared::accept_from(handle, cathedral_user_runtime::link::Link::at(0)?)?;
        let length = width.checked_mul(height).and_then(|n| n.checked_mul(4));
        if !wire::valid_rect(self.width, self.height, x, y, width, height)
            || length.is_none_or(|n| n > region.bytes().len() as u64)
        {
            return Err(Error(abi::INVALID_ARGUMENT as i64));
        }
        let pixels = &region.bytes()[..length.unwrap() as usize];
        if pixels.chunks_exact(4).any(|pixel| pixel[3] != 0) {
            return Err(Error(abi::INVALID_ARGUMENT as i64));
        }
        let row_bytes_len = (width * 4) as usize;
        for (row_offset, row_slice) in pixels.chunks_exact(row_bytes_len).enumerate() {
            let row_start =
                (self.address + ((y + row_offset as u64) * self.stride + x) * 4) as *mut u32;
            for (col, bytes) in row_slice.chunks_exact(4).enumerate() {
                let color = u32::from_le_bytes([bytes[0], bytes[1], bytes[2], bytes[3]]);
                // SAFETY: Exclusive device aperture and fully validated rectangle.
                unsafe {
                    row_start
                        .add(col)
                        .write_volatile(framebuffer::pixel(self.format, u64::from(color)));
                }
            }
        }
        // Drop unmaps the pinned read lease before main sends completion.
        Ok(())
    }
}
