use cathedral_kernel_contracts::framebuffer;
use cathedral_kernel_contracts::user as abi;
use cathedral_platform_contracts::display as wire;

pub struct Surface {
    address: u64,
    pub(crate) width: u64,
    pub(crate) height: u64,
    stride: u64,
    format: u64,
}
impl Surface {
    pub(crate) fn row(&mut self, x: u64, y: u64, pixels: &[u32]) {
        assert!(y < self.height && x + pixels.len() as u64 <= self.width);
        let start = (self.address + (y * self.stride + x) * 4) as *mut u32;
        for (index, &rgb) in pixels.iter().enumerate() {
            // SAFETY: The entire row lies within the checked exclusive aperture.
            unsafe {
                start
                    .add(index)
                    .write_volatile(framebuffer::pixel(self.format, rgb as u64));
            }
        }
    }
    pub(crate) fn read(&self, x: u64, y: u64) -> u32 {
        assert!(x < self.width && y < self.height);
        let pointer = (self.address + (y * self.stride + x) * 4) as *const u32;
        // SAFETY: Live exclusive aperture and checked coordinate within validated geometry.
        let native = unsafe { pointer.read_volatile() } & 0xffffff;
        framebuffer::pixel(self.format, native as u64)
    }
    pub fn open() -> Self {
        let [address, bytes, width, height, stride, format] =
            cathedral_user_runtime::display::mapping().unwrap();
        assert_eq!(address, framebuffer::USER_ADDRESS);
        assert!(
            framebuffer::Framebuffer {
                physical: 4096,
                bytes,
                width,
                height,
                stride,
                format
            }
            .valid()
        );
        Self {
            address,
            width,
            height,
            stride,
            format,
        }
    }
    pub fn request(&mut self, bytes: &[u8]) -> [u64; 6] {
        if bytes.len() == wire::TEXT_BYTES {
            return self.text(bytes);
        }
        let Some([op, x, y, width, height, color]) = wire::decode(bytes) else {
            return [abi::INVALID_ARGUMENT, 0, 0, 0, 0, 0];
        };
        let ok = match op {
            wire::BLIT => return self.buffer(x, y, width, height, color),
            wire::INFO if [x, y, width, height, color] == [0; 5] => {
                return [0, self.width, self.height, self.stride, self.format, 0];
            }
            wire::CLEAR if [x, y, width, height] == [0; 4] && color <= 0xffffff => {
                self.fill(0, 0, self.width, self.height, color);
                true
            }
            wire::RECT
                if color <= 0xffffff
                    && wire::valid_rect(self.width, self.height, x, y, width, height) =>
            {
                self.fill(x, y, width, height, color);
                true
            }
            _ => false,
        };
        [if ok { 0 } else { abi::INVALID_ARGUMENT }, 0, 0, 0, 0, 0]
    }
    fn fill_raw(&mut self, x: u64, y: u64, width: u64, height: u64, pixel: u32) {
        for row in y..y + height {
            let row_start = (self.address + (row * self.stride + x) * 4) as *mut u32;
            for column in 0..width {
                // SAFETY: Exclusive boot-installed aperture lives for this task.
                // Validated geometry/rectangles bound every aligned 32-bit access.
                unsafe {
                    row_start.add(column as usize).write_volatile(pixel);
                }
            }
        }
    }
    fn fill(&mut self, x: u64, y: u64, width: u64, height: u64, color: u64) {
        let pixel = framebuffer::pixel(self.format, color);
        self.fill_raw(x, y, width, height, pixel);
        // Read back both corners before acknowledging the draw. These accesses
        // also check the provider's stride and channel ordering against its writes.
        for (column, row) in [(x, y), (x + width - 1, y + height - 1)] {
            let pointer = (self.address + (row * self.stride + column) * 4) as *const u32;
            // SAFETY: Same bounded live device mapping as above, not ordinary RAM.
            assert_eq!(unsafe { pointer.read_volatile() } & 0xffffff, pixel);
        }
    }
    fn text(&mut self, bytes: &[u8]) -> [u64; 6] {
        let Some(wire::Text {
            x,
            y,
            scale,
            color,
            bytes,
        }) = wire::decode_text(bytes, self.width, self.height)
        else {
            return [abi::INVALID_ARGUMENT, 0, 0, 0, 0, 0];
        };
        let pixel = framebuffer::pixel(self.format, color);
        for (index, &byte) in bytes.iter().enumerate() {
            let cell_x = x + index as u64 * 6 * scale;
            for (row, bits) in cathedral_bitmap_font::glyph(byte).into_iter().enumerate() {
                if bits == 0 {
                    continue;
                }
                let py = y + row as u64 * scale;
                for column in 0..5u64 {
                    if bits & (1 << (4 - column)) != 0 {
                        self.fill_raw(cell_x + column * scale, py, scale, scale, pixel);
                    }
                }
            }
        }
        [0; 6]
    }
}
