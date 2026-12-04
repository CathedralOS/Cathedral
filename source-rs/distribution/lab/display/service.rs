//! Smoke-lab direct framebuffer server and hardware fault/guard-page probes.
use cathedral_kernel_contracts::{framebuffer, user as abi};
use cathedral_platform_contracts::display as wire;
use cathedral_user_runtime::{
    Error,
    server::{Server, SharedSlot},
};

pub fn run(fault_after: u64, generation: u64) -> u64 {
    if fault_after == u64::MAX {
        return hardware_probes(generation);
    }
    let mut surface = Surface::open();
    let mut server = Server::open().unwrap();
    static mut CONTROL: SharedSlot = SharedSlot::empty();
    let slot = &raw mut CONTROL;
    // SAFETY: One smoke-lab service entry exclusively owns this control slot.
    server.enable_shared_control(unsafe { &mut *slot }).unwrap();
    let mut requests = 0u64;
    loop {
        let request = match server.next_request() {
            Ok(request) => request,
            Err(Error(code)) if code == abi::PEER_CLOSED as i64 => return 0,
            Err(_) => return 1,
        };
        requests += 1;
        if fault_after != 0 && generation == 0 && requests == fault_after {
            // SAFETY: Deliberate userspace fault for kernel supervision recovery test.
            unsafe {
                core::arch::asm!("ud2", options(noreturn));
            }
        }
        let reply = surface.request(&request.bytes[..request.len]);
        server.reply(&request, &wire::encode(reply)).unwrap();
    }
}

struct Surface {
    address: u64,
    width: u64,
    height: u64,
    stride: u64,
    format: u64,
}

impl Surface {
    fn open() -> Self {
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
                format,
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

    fn request(&mut self, bytes: &[u8]) -> [u64; 6] {
        let Some([op, x, y, width, height, color]) = wire::decode(bytes) else {
            return [abi::INVALID_ARGUMENT, 0, 0, 0, 0, 0];
        };
        match op {
            wire::INFO if [x, y, width, height, color] == [0; 5] => {
                [0, self.width, self.height, self.stride, self.format, 0]
            }
            wire::CLEAR if [x, y, width, height] == [0; 4] && color <= 0xffffff => {
                self.fill(0, 0, self.width, self.height, color);
                [0; 6]
            }
            wire::RECT
                if color <= 0xffffff
                    && wire::valid_rect(self.width, self.height, x, y, width, height) =>
            {
                self.fill(x, y, width, height, color);
                [0; 6]
            }
            wire::BLIT => [abi::DENIED, 0, 0, 0, 0, 0],
            _ => [abi::INVALID_ARGUMENT, 0, 0, 0, 0, 0],
        }
    }

    fn fill(&mut self, x: u64, y: u64, width: u64, height: u64, color: u64) {
        let pixel = framebuffer::pixel(self.format, color);
        for row in y..y + height {
            let row_start = (self.address + (row * self.stride + x) * 4) as *mut u32;
            for column in 0..width {
                // SAFETY: Exclusive boot-installed aperture lives for this task,
                // and validated geometry bounds every aligned 32-bit write.
                unsafe {
                    row_start.add(column as usize).write_volatile(pixel);
                }
            }
        }
        for (column, row) in [(x, y), (x + width - 1, y + height - 1)] {
            let pointer = (self.address + (row * self.stride + column) * 4) as *const u32;
            // SAFETY: Same bounded live device mapping, reading back written corners.
            assert_eq!(unsafe { pointer.read_volatile() } & 0xffffff, pixel);
        }
    }
}

fn raw_syscall(number: u64, address: u64, length: u64) -> u64 {
    let result;
    // SAFETY: Hostile integer arguments enter only the checked syscall boundary.
    unsafe {
        core::arch::asm!(
            "int 0x80",
            inlateout("rax") number => result,
            in("rdi") address,
            in("rsi") length,
            in("rdx") 0,
            options(nostack, preserves_flags),
        );
    }
    result
}

fn hardware_probes(mode: u64) -> u64 {
    let info = cathedral_user_runtime::display::mapping().unwrap();
    match mode {
        0 => {
            for address in [
                0,
                u64::MAX,
                b"readonly".as_ptr() as u64,
                framebuffer::USER_ADDRESS,
            ] {
                assert_eq!(
                    raw_syscall(abi::DISPLAY_INFO, address, 48),
                    abi::BAD_ADDRESS
                );
            }
            assert_eq!(raw_syscall(abi::DISPLAY_INFO, 0, 47), abi::INVALID_ARGUMENT);
            assert_eq!(
                raw_syscall(abi::WRITE, framebuffer::USER_ADDRESS, 4),
                abi::BAD_ADDRESS
            );
            0
        }
        1 => {
            // SAFETY: Deliberate NX probe; no Rust callable pointer is fabricated.
            unsafe {
                core::arch::asm!(
                    "jmp rax",
                    in("rax") framebuffer::USER_ADDRESS,
                    options(noreturn),
                );
            }
        }
        2 | 3 => {
            let address = if mode == 2 {
                framebuffer::USER_ADDRESS - 4096
            } else {
                framebuffer::USER_ADDRESS + info[1]
            };
            // SAFETY: Deliberate guard-page access, expected to fault in userspace.
            unsafe {
                core::arch::asm!(
                    "mov rax, [rax]",
                    "ud2",
                    in("rax") address,
                    options(noreturn),
                );
            }
        }
        _ => 254,
    }
}
