//! MARKII platform render-command stream contract (proposal 0003).
//!
//! Flat, unopinionated, zero-widget-policy command stream shared between
//! applications (or thin layout libraries) and the platform compositor/renderer.
//! Designed for zero-copy submission over a persistent shared-memory slot ring:
//! - Paint commands (`FILL_RECT`, `FILL_ROUNDED_RECT`, `STROKE_RECT`)
//! - Shared-atlas font runs (`GLYPH_RUN` referencing `(glyph_id, x, y)` table)
//! - Raw sealed bitmap blits (`IMAGE_BLIT` with sub-rect damage)
//! - Clip & nested Matrix child-surface references (`PUSH_CLIP`, `POP_CLIP`, `CHILD_SURFACE`)

pub const MAGIC: u32 = 0x4D4B_3243; // "MK2C"
pub const VERSION: u16 = 1;
pub const HEADER_BYTES: usize = 32;
pub const COMMAND_BYTES: usize = 32;
pub const GLYPH_INSTANCE_BYTES: usize = 8;

/// Render command opcodes. Zero is reserved as a no-op / ZII sentinel.
pub const OP_NOOP: u16 = 0;
pub const OP_FILL_RECT: u16 = 1;
pub const OP_FILL_ROUNDED_RECT: u16 = 2;
pub const OP_STROKE_RECT: u16 = 3;
pub const OP_GLYPH_RUN: u16 = 4;
pub const OP_IMAGE_BLIT: u16 = 5;
pub const OP_PUSH_CLIP: u16 = 6;
pub const OP_POP_CLIP: u16 = 7;
pub const OP_CHILD_SURFACE: u16 = 8;

/// Persistent slot-ring ownership states for zero-PTE-churn frame submission.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum SlotState {
    /// Producer may write commands / pixels into this pre-mapped slot.
    Writable = 0,
    /// Slot is sealed read-only for the compositor/renderer (CPU or GPU).
    SealedRead = 1,
    /// Renderer/GPU fence completed; producer may reclaim without remapping.
    Released = 2,
}

/// 32-byte flat header at offset 0 of a MARKII command buffer.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct CommandHeader {
    pub magic: u32,
    pub version: u16,
    pub flags: u16,
    pub command_count: u32,
    pub glyph_count: u32,
    pub viewport_w: u16,
    pub viewport_h: u16,
    pub damage_count: u16,
    pub reserved: u16,
    pub revision: u64,
}

impl CommandHeader {
    pub const fn new(
        command_count: u32,
        glyph_count: u32,
        viewport_w: u16,
        viewport_h: u16,
        damage_count: u16,
        revision: u64,
    ) -> Self {
        Self {
            magic: MAGIC,
            version: VERSION,
            flags: 0,
            command_count,
            glyph_count,
            viewport_w,
            viewport_h,
            damage_count,
            reserved: 0,
            revision,
        }
    }

    pub fn encode(self) -> [u8; HEADER_BYTES] {
        let mut out = [0u8; HEADER_BYTES];
        out[0..4].copy_from_slice(&self.magic.to_le_bytes());
        out[4..6].copy_from_slice(&self.version.to_le_bytes());
        out[6..8].copy_from_slice(&self.flags.to_le_bytes());
        out[8..12].copy_from_slice(&self.command_count.to_le_bytes());
        out[12..16].copy_from_slice(&self.glyph_count.to_le_bytes());
        out[16..18].copy_from_slice(&self.viewport_w.to_le_bytes());
        out[18..20].copy_from_slice(&self.viewport_h.to_le_bytes());
        out[20..22].copy_from_slice(&self.damage_count.to_le_bytes());
        out[22..24].copy_from_slice(&self.reserved.to_le_bytes());
        out[24..32].copy_from_slice(&self.revision.to_le_bytes());
        out
    }

    pub fn decode(bytes: &[u8]) -> Option<Self> {
        if bytes.len() < HEADER_BYTES {
            return None;
        }
        let header = Self {
            magic: u32::from_le_bytes(bytes[0..4].try_into().ok()?),
            version: u16::from_le_bytes(bytes[4..6].try_into().ok()?),
            flags: u16::from_le_bytes(bytes[6..8].try_into().ok()?),
            command_count: u32::from_le_bytes(bytes[8..12].try_into().ok()?),
            glyph_count: u32::from_le_bytes(bytes[12..16].try_into().ok()?),
            viewport_w: u16::from_le_bytes(bytes[16..18].try_into().ok()?),
            viewport_h: u16::from_le_bytes(bytes[18..20].try_into().ok()?),
            damage_count: u16::from_le_bytes(bytes[20..22].try_into().ok()?),
            reserved: u16::from_le_bytes(bytes[22..24].try_into().ok()?),
            revision: u64::from_le_bytes(bytes[24..32].try_into().ok()?),
        };
        if header.magic != MAGIC || header.version != VERSION || header.reserved != 0 {
            return None;
        }
        Some(header)
    }

    pub fn required_bytes(self) -> Option<usize> {
        let cmds = (self.command_count as usize).checked_mul(COMMAND_BYTES)?;
        let glyphs = (self.glyph_count as usize).checked_mul(GLYPH_INSTANCE_BYTES)?;
        HEADER_BYTES.checked_add(cmds)?.checked_add(glyphs)
    }
}

/// 32-byte flat render command record (2 commands per 64-byte cache line).
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct RenderCommand {
    pub op: u16,
    /// Radius (px) for rounded rect, border width for stroke, font_id for glyph run,
    /// or resource/surface slot index for image blit / child surface.
    pub param0: u16,
    /// Border width for rounded rect, px_size for glyph run, or source X for image blit.
    pub param1: u16,
    /// Source Y for image blit, or alpha (0..=255, 0 = opaque 255 for ZII) / flags.
    pub param2: u16,
    pub x: i32,
    pub y: i32,
    pub w: u32,
    pub h: u32,
    /// Primary ARGB8 color (fill / text), or first_glyph index for `OP_GLYPH_RUN`.
    pub color_or_offset: u32,
    /// Secondary ARGB8 color (border), or glyph_count for `OP_GLYPH_RUN`.
    pub border_or_count: u32,
}

impl RenderCommand {
    pub const fn fill_rect(x: i32, y: i32, w: u32, h: u32, argb: u32) -> Self {
        Self {
            op: OP_FILL_RECT,
            param0: 0,
            param1: 0,
            param2: 0,
            x,
            y,
            w,
            h,
            color_or_offset: argb,
            border_or_count: 0,
        }
    }

    pub const fn fill_rounded_rect(
        x: i32,
        y: i32,
        w: u32,
        h: u32,
        radius: u16,
        border_w: u16,
        fill_argb: u32,
        border_argb: u32,
    ) -> Self {
        Self {
            op: OP_FILL_ROUNDED_RECT,
            param0: radius,
            param1: border_w,
            param2: 0,
            x,
            y,
            w,
            h,
            color_or_offset: fill_argb,
            border_or_count: border_argb,
        }
    }

    pub const fn glyph_run(
        font_id: u16,
        px_size: u16,
        x: i32,
        y: i32,
        argb: u32,
        first_glyph: u32,
        glyph_count: u32,
    ) -> Self {
        Self {
            op: OP_GLYPH_RUN,
            param0: font_id,
            param1: px_size,
            param2: 0,
            x,
            y,
            w: argb,
            h: 0,
            color_or_offset: first_glyph,
            border_or_count: glyph_count,
        }
    }

    pub const fn image_blit(
        resource_slot: u16,
        src_x: u16,
        src_y: u16,
        dst_x: i32,
        dst_y: i32,
        w: u32,
        h: u32,
    ) -> Self {
        Self {
            op: OP_IMAGE_BLIT,
            param0: resource_slot,
            param1: src_x,
            param2: src_y,
            x: dst_x,
            y: dst_y,
            w,
            h,
            color_or_offset: 0,
            border_or_count: 0,
        }
    }

    pub const fn push_clip(x: i32, y: i32, w: u32, h: u32) -> Self {
        Self {
            op: OP_PUSH_CLIP,
            param0: 0,
            param1: 0,
            param2: 0,
            x,
            y,
            w,
            h,
            color_or_offset: 0,
            border_or_count: 0,
        }
    }

    pub const fn pop_clip() -> Self {
        Self {
            op: OP_POP_CLIP,
            param0: 0,
            param1: 0,
            param2: 0,
            x: 0,
            y: 0,
            w: 0,
            h: 0,
            color_or_offset: 0,
            border_or_count: 0,
        }
    }

    pub const fn child_surface(surface_slot: u16, x: i32, y: i32, w: u32, h: u32) -> Self {
        Self {
            op: OP_CHILD_SURFACE,
            param0: surface_slot,
            param1: 0,
            param2: 0,
            x,
            y,
            w,
            h,
            color_or_offset: 0,
            border_or_count: 0,
        }
    }

    pub fn encode(self) -> [u8; COMMAND_BYTES] {
        let mut out = [0u8; COMMAND_BYTES];
        out[0..2].copy_from_slice(&self.op.to_le_bytes());
        out[2..4].copy_from_slice(&self.param0.to_le_bytes());
        out[4..6].copy_from_slice(&self.param1.to_le_bytes());
        out[6..8].copy_from_slice(&self.param2.to_le_bytes());
        out[8..12].copy_from_slice(&self.x.to_le_bytes());
        out[12..16].copy_from_slice(&self.y.to_le_bytes());
        out[16..20].copy_from_slice(&self.w.to_le_bytes());
        out[20..24].copy_from_slice(&self.h.to_le_bytes());
        out[24..28].copy_from_slice(&self.color_or_offset.to_le_bytes());
        out[28..32].copy_from_slice(&self.border_or_count.to_le_bytes());
        out
    }

    pub fn decode(bytes: &[u8]) -> Option<Self> {
        if bytes.len() < COMMAND_BYTES {
            return None;
        }
        let op = u16::from_le_bytes(bytes[0..2].try_into().ok()?);
        if op > OP_CHILD_SURFACE {
            return None;
        }
        Some(Self {
            op,
            param0: u16::from_le_bytes(bytes[2..4].try_into().ok()?),
            param1: u16::from_le_bytes(bytes[4..6].try_into().ok()?),
            param2: u16::from_le_bytes(bytes[6..8].try_into().ok()?),
            x: i32::from_le_bytes(bytes[8..12].try_into().ok()?),
            y: i32::from_le_bytes(bytes[12..16].try_into().ok()?),
            w: u32::from_le_bytes(bytes[16..20].try_into().ok()?),
            h: u32::from_le_bytes(bytes[20..24].try_into().ok()?),
            color_or_offset: u32::from_le_bytes(bytes[24..28].try_into().ok()?),
            border_or_count: u32::from_le_bytes(bytes[28..32].try_into().ok()?),
        })
    }
}

/// 8-byte positioned glyph instance (8 instances per 64-byte cache line).
#[derive(Clone, Copy, Debug, Default, PartialEq, Eq)]
pub struct GlyphInstance {
    pub glyph_id: u32,
    pub x_offset: i16,
    pub y_offset: i16,
}

impl GlyphInstance {
    pub const fn new(glyph_id: u32, x_offset: i16, y_offset: i16) -> Self {
        Self {
            glyph_id,
            x_offset,
            y_offset,
        }
    }

    pub fn encode(self) -> [u8; GLYPH_INSTANCE_BYTES] {
        let mut out = [0u8; GLYPH_INSTANCE_BYTES];
        out[0..4].copy_from_slice(&self.glyph_id.to_le_bytes());
        out[4..6].copy_from_slice(&self.x_offset.to_le_bytes());
        out[6..8].copy_from_slice(&self.y_offset.to_le_bytes());
        out
    }

    pub fn decode(bytes: &[u8]) -> Option<Self> {
        if bytes.len() < GLYPH_INSTANCE_BYTES {
            return None;
        }
        Some(Self {
            glyph_id: u32::from_le_bytes(bytes[0..4].try_into().ok()?),
            x_offset: i16::from_le_bytes(bytes[4..6].try_into().ok()?),
            y_offset: i16::from_le_bytes(bytes[6..8].try_into().ok()?),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn header_commands_and_glyphs_round_trip() {
        let hdr = CommandHeader::new(4, 2, 3840, 2160, 2, 42);
        let raw_hdr = hdr.encode();
        assert_eq!(CommandHeader::decode(&raw_hdr), Some(hdr));
        assert_eq!(hdr.required_bytes(), Some(32 + 4 * 32 + 2 * 8));

        let cmds = [
            RenderCommand::fill_rounded_rect(10, 20, 200, 40, 8, 1, 0xFF1E_2024, 0xFF3A_3D45),
            RenderCommand::glyph_run(0, 16, 24, 30, 0xFFFF_FFFF, 0, 2),
            RenderCommand::image_blit(3, 0, 0, 300, 20, 64, 64),
            RenderCommand::child_surface(1, 0, 80, 1024, 600),
        ];
        for cmd in cmds {
            assert_eq!(RenderCommand::decode(&cmd.encode()), Some(cmd));
        }

        let g = GlyphInstance::new(65, 0, 0);
        assert_eq!(GlyphInstance::decode(&g.encode()), Some(g));
    }

    #[test]
    fn invalid_magic_and_opcode_fail_closed() {
        let mut bad_hdr = CommandHeader::new(0, 0, 640, 480, 0, 1).encode();
        bad_hdr[0] ^= 1;
        assert_eq!(CommandHeader::decode(&bad_hdr), None);

        let mut bad_cmd = RenderCommand::fill_rect(0, 0, 10, 10, 0).encode();
        bad_cmd[0..2].copy_from_slice(&99u16.to_le_bytes());
        assert_eq!(RenderCommand::decode(&bad_cmd), None);
    }
}
