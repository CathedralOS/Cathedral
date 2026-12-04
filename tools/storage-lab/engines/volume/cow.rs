//! Host codec for Cathedral's pure-Omega Copy-on-Write B+tree engine
//! (`source/platform/libraries/storage-engine/`).
//!
//! Reads and writes `CATH-KV-COW-V1\0\0` payloads inside the shared
//! `cathedral-storage-volume` two-copy BLAKE3 envelope so the host installer,
//! fixture tools and independent oracles work identically on both CoW and redb
//! volumes.
use super::*;
use std::collections::BTreeMap;

const PAGE_BYTES: usize = 4096;
const PAGE_USABLE: usize = 4064;
const MAX_KEY_BYTES: usize = 64;
const INLINE_VALUE_LIMIT: usize = 256;
const MAX_VALUE_BYTES: usize = 32768;
const MIN_PAGES: u64 = 4;
const MAX_PAGES: u64 = 16384;
const BITMAP_BYTES: usize = 2048;
const BITMAP_OFFSET: usize = 128;
const ENGINE_VERSION: u64 = 1;
const MAX_TREE_DEPTH: usize = 4;

const KIND_LEAF: u64 = 1;
const KIND_BRANCH: u64 = 2;
const KIND_OVERFLOW: u64 = 3;

const LEAF_HEADER_BYTES: usize = 32;
const MAX_LEAF_ENTRIES: usize = 128;
const ENTRY_HEADER_BYTES: usize = 4;
const ENTRY_FLAG_INLINE: u8 = 0;
const ENTRY_FLAG_OVERFLOW: u8 = 1;
const OVERFLOW_DESC_BYTES: usize = 16;

const BRANCH_HEADER_BYTES: usize = 32;
const BRANCH_SLOT_BYTES: usize = 80;
const MAX_BRANCH_KEYS: usize = 48;

const OVERFLOW_HEADER_BYTES: usize = 24;
const OVERFLOW_PAYLOAD_CAPACITY: usize = 4040;

const SUPER_MAGIC: &[u8; 16] = b"CATH-KV-COW-V1\0\0";
const DOMAIN_SUPER: &[u8] = b"cathedral-kv-cow-super-v1\0";
const DOMAIN_PAGE: &[u8] = b"cathedral-kv-cow-page-v1\0";

pub const OBJECTS_TABLE: &str = "private-objects-v3";

fn page_digest(domain: &[u8], page: &[u8; PAGE_BYTES]) -> [u8; 32] {
    let mut hasher = blake3::Hasher::new();
    hasher.update(domain);
    hasher.update(&page[..PAGE_USABLE]);
    *hasher.finalize().as_bytes()
}

fn seal_page(domain: &[u8], page: &mut [u8; PAGE_BYTES]) {
    let digest = page_digest(domain, page);
    page[PAGE_USABLE..].copy_from_slice(&digest);
}

fn verify_page(domain: &[u8], page: &[u8; PAGE_BYTES]) -> bool {
    page[PAGE_USABLE..] == page_digest(domain, page)
}

fn get_u64(page: &[u8], off: usize) -> u64 {
    u64::from_le_bytes(page[off..off + 8].try_into().unwrap())
}

fn put_u64(page: &mut [u8], off: usize, val: u64) {
    page[off..off + 8].copy_from_slice(&val.to_le_bytes());
}

fn bitmap_is_set(bm: &[u8; BITMAP_BYTES], idx: u64) -> bool {
    let b = (idx >> 3) as usize;
    let bit = (idx & 7) as u8;
    (bm[b] & (1u8 << bit)) != 0
}

fn bitmap_set(bm: &mut [u8; BITMAP_BYTES], idx: u64) {
    let b = (idx >> 3) as usize;
    let bit = (idx & 7) as u8;
    bm[b] |= 1u8 << bit;
}

#[derive(Clone)]
struct Superblock {
    volume_id: [u8; 16],
    generation: u64,
    page_count: u64,
    root_page: u64,
    record_count: u64,
    bitmap: [u8; BITMAP_BYTES],
}

enum SuperDecode {
    Valid(Superblock),
    Damaged,
    Corrupt(&'static str),
}

fn decode_superblock(bytes: &[u8; PAGE_BYTES]) -> SuperDecode {
    if !verify_page(DOMAIN_SUPER, bytes) {
        return SuperDecode::Damaged;
    }
    if &bytes[0..16] != SUPER_MAGIC {
        return SuperDecode::Corrupt("superblock magic mismatch");
    }
    let ver = get_u64(bytes, 16);
    let generation = get_u64(bytes, 40);
    let pages = get_u64(bytes, 48);
    let root = get_u64(bytes, 56);
    let recs = get_u64(bytes, 64);
    if ver != ENGINE_VERSION || generation == 0 || !(MIN_PAGES..=MAX_PAGES).contains(&pages) {
        return SuperDecode::Corrupt("superblock version/generation/pages invalid");
    }
    let bad_root = root != 0 && (root < 2 || root >= pages);
    let empty_mismatch = (root == 0 && recs != 0) || (root != 0 && recs == 0);
    if bad_root || empty_mismatch {
        return SuperDecode::Corrupt("superblock root/record_count mismatch");
    }
    let mut vid = [0u8; 16];
    vid.copy_from_slice(&bytes[24..40]);
    let mut bm = [0u8; BITMAP_BYTES];
    bm.copy_from_slice(&bytes[BITMAP_OFFSET..BITMAP_OFFSET + BITMAP_BYTES]);
    if vid == [0u8; 16]
        || !bitmap_is_set(&bm, 0)
        || !bitmap_is_set(&bm, 1)
        || (root != 0 && !bitmap_is_set(&bm, root))
    {
        return SuperDecode::Corrupt("superblock identity/bitmap invalid");
    }
    SuperDecode::Valid(Superblock {
        volume_id: vid,
        generation,
        page_count: pages,
        root_page: root,
        record_count: recs,
        bitmap: bm,
    })
}

fn encode_superblock(sb: &Superblock) -> [u8; PAGE_BYTES] {
    let mut out = [0u8; PAGE_BYTES];
    out[0..16].copy_from_slice(SUPER_MAGIC);
    put_u64(&mut out, 16, ENGINE_VERSION);
    out[24..40].copy_from_slice(&sb.volume_id);
    put_u64(&mut out, 40, sb.generation);
    put_u64(&mut out, 48, sb.page_count);
    put_u64(&mut out, 56, sb.root_page);
    put_u64(&mut out, 64, sb.record_count);
    out[BITMAP_OFFSET..BITMAP_OFFSET + BITMAP_BYTES].copy_from_slice(&sb.bitmap);
    seal_page(DOMAIN_SUPER, &mut out);
    out
}

fn select_superblock(
    payload: &[u8],
    expected_id: [u8; 16],
    expected_pages: u64,
) -> Result<Superblock> {
    if payload.len() < 2 * PAGE_BYTES {
        return Err("CoW payload too small for superblocks".into());
    }
    let s0: &[u8; PAGE_BYTES] = payload[0..PAGE_BYTES].try_into().unwrap();
    let s1: &[u8; PAGE_BYTES] = payload[PAGE_BYTES..2 * PAGE_BYTES].try_into().unwrap();
    let sb = match (decode_superblock(s0), decode_superblock(s1)) {
        (SuperDecode::Corrupt(m), _) | (_, SuperDecode::Corrupt(m)) => return Err(m.into()),
        (SuperDecode::Damaged, SuperDecode::Damaged) => {
            return Err("both CoW superblocks damaged".into());
        }
        (SuperDecode::Valid(a), SuperDecode::Damaged) => a,
        (SuperDecode::Damaged, SuperDecode::Valid(b)) => b,
        (SuperDecode::Valid(a), SuperDecode::Valid(b)) => {
            if a.volume_id != b.volume_id
                || a.page_count != expected_pages
                || b.page_count != expected_pages
                || (a.generation == b.generation
                    && (a.root_page != b.root_page || a.record_count != b.record_count))
            {
                return Err("conflicting CoW superblocks".into());
            }
            if a.generation >= b.generation { a } else { b }
        }
    };
    if sb.volume_id != expected_id {
        return Err("CoW superblock volume identity mismatch".into());
    }
    if sb.page_count != expected_pages {
        return Err("CoW superblock page count mismatch".into());
    }
    Ok(sb)
}

/// Detect whether the engine payload inside a storage volume is `CATH-KV-COW-V1\0\0`.
pub fn is_cow_payload(payload: &[u8]) -> bool {
    if payload.len() < 2 * PAGE_BYTES {
        return false;
    }
    let s0: &[u8; PAGE_BYTES] = payload[0..PAGE_BYTES].try_into().unwrap();
    let s1: &[u8; PAGE_BYTES] = payload[PAGE_BYTES..2 * PAGE_BYTES].try_into().unwrap();
    matches!(decode_superblock(s0), SuperDecode::Valid(_))
        || matches!(decode_superblock(s1), SuperDecode::Valid(_))
}

pub fn is_cow_region(region: &Region) -> Result<bool> {
    let mut supers = vec![0u8; 2 * PAGE_BYTES];
    region.read(header::DATA_START, &mut supers)?;
    Ok(is_cow_payload(&supers))
}

fn read_page(payload: &[u8], page_index: u64) -> Result<&[u8; PAGE_BYTES]> {
    let start = usize::try_from(page_index)?
        .checked_mul(PAGE_BYTES)
        .ok_or("page index overflow")?;
    let end = start.checked_add(PAGE_BYTES).ok_or("page end overflow")?;
    if end > payload.len() {
        return Err("CoW page index out of bounds".into());
    }
    Ok(payload[start..end].try_into().unwrap())
}

fn read_overflow(
    payload: &[u8],
    page_count: u64,
    first_page: u64,
    total_len: usize,
) -> Result<Vec<u8>> {
    if total_len == 0 || total_len > MAX_VALUE_BYTES {
        return Err("invalid overflow value length".into());
    }
    let mut out = Vec::with_capacity(total_len);
    let mut cur = first_page;
    let mut hops = 0usize;
    while out.len() < total_len {
        if cur < 2 || cur >= page_count || hops >= 10 {
            return Err("corrupt CoW overflow chain".into());
        }
        let page = read_page(payload, cur)?;
        if !verify_page(DOMAIN_PAGE, page) {
            return Err("corrupt CoW overflow page checksum".into());
        }
        if get_u64(page, 0) != KIND_OVERFLOW {
            return Err("unexpected page kind in CoW overflow chain".into());
        }
        let next = get_u64(page, 8);
        let chunk_len = usize::try_from(get_u64(page, 16))?;
        if chunk_len == 0 || chunk_len > OVERFLOW_PAYLOAD_CAPACITY {
            return Err("invalid CoW overflow chunk length".into());
        }
        if out.len() + chunk_len > total_len {
            return Err("CoW overflow chain exceeds declared length".into());
        }
        out.extend_from_slice(&page[OVERFLOW_HEADER_BYTES..OVERFLOW_HEADER_BYTES + chunk_len]);
        cur = next;
        hops += 1;
    }
    if cur != 0 {
        return Err("trailing page in CoW overflow chain".into());
    }
    Ok(out)
}

fn walk_node(
    payload: &[u8],
    page_count: u64,
    page_idx: u64,
    depth: usize,
    out: &mut BTreeMap<Vec<u8>, Vec<u8>>,
    last_key: &mut Option<Vec<u8>>,
) -> Result<()> {
    if depth > MAX_TREE_DEPTH || page_idx < 2 || page_idx >= page_count {
        return Err("CoW tree depth or page index invalid".into());
    }
    let page = read_page(payload, page_idx)?;
    if !verify_page(DOMAIN_PAGE, page) {
        return Err(format!("CoW data page {page_idx} checksum mismatch").into());
    }
    match get_u64(page, 0) {
        KIND_LEAF => {
            let count = usize::try_from(get_u64(page, 8))?;
            let used = usize::try_from(get_u64(page, 16))?;
            if count == 0 || count > MAX_LEAF_ENTRIES || !(LEAF_HEADER_BYTES..=PAGE_USABLE).contains(&used) {
                return Err("corrupt CoW leaf header".into());
            }
            let mut off = LEAF_HEADER_BYTES;
            for _ in 0..count {
                if used.saturating_sub(off) < ENTRY_HEADER_BYTES {
                    return Err("truncated CoW leaf entry header".into());
                }
                let klen = page[off] as usize;
                let flags = page[off + 1];
                let ilen = u16::from_le_bytes([page[off + 2], page[off + 3]]) as usize;
                if klen > MAX_KEY_BYTES || ilen > INLINE_VALUE_LIMIT {
                    return Err("invalid CoW leaf entry lengths".into());
                }
                let size = ENTRY_HEADER_BYTES + klen + ilen;
                if off + size > used {
                    return Err("truncated CoW leaf entry body".into());
                }
                let key = page[off + ENTRY_HEADER_BYTES..off + ENTRY_HEADER_BYTES + klen].to_vec();
                if let Some(prev) = last_key.as_ref() {
                    if key <= *prev {
                        return Err("CoW leaf keys not strictly ordered".into());
                    }
                }
                let voff = off + ENTRY_HEADER_BYTES + klen;
                let val = match flags {
                    ENTRY_FLAG_INLINE => page[voff..voff + ilen].to_vec(),
                    ENTRY_FLAG_OVERFLOW => {
                        if ilen != OVERFLOW_DESC_BYTES {
                            return Err("invalid CoW overflow descriptor size".into());
                        }
                        let total_len = usize::try_from(get_u64(page, voff))?;
                        let first_page = get_u64(page, voff + 8);
                        read_overflow(payload, page_count, first_page, total_len)?
                    }
                    _ => return Err("unknown CoW leaf entry flag".into()),
                };
                *last_key = Some(key.clone());
                out.insert(key, val);
                off += size;
            }
            if off != used {
                return Err("CoW leaf trailing bytes mismatch".into());
            }
            Ok(())
        }
        KIND_BRANCH => {
            let key_count = usize::try_from(get_u64(page, 8))?;
            if key_count == 0 || key_count > MAX_BRANCH_KEYS {
                return Err("invalid CoW branch key count".into());
            }
            let first = get_u64(page, 16);
            walk_node(payload, page_count, first, depth + 1, out, last_key)?;
            for i in 0..key_count {
                let slot = BRANCH_HEADER_BYTES + i * BRANCH_SLOT_BYTES;
                let child = get_u64(page, slot);
                walk_node(payload, page_count, child, depth + 1, out, last_key)?;
            }
            Ok(())
        }
        _ => Err("unknown CoW page kind".into()),
    }
}

pub fn load_records(payload: &[u8], expected_id: [u8; 16]) -> Result<BTreeMap<Vec<u8>, Vec<u8>>> {
    if payload.len() % PAGE_BYTES != 0 {
        return Err("CoW payload not page-aligned".into());
    }
    let pages = (payload.len() / PAGE_BYTES) as u64;
    let sb = select_superblock(payload, expected_id, pages)?;
    let mut records = BTreeMap::new();
    if sb.root_page != 0 {
        let mut last_key = None;
        walk_node(payload, pages, sb.root_page, 0, &mut records, &mut last_key)?;
    }
    if records.len() as u64 != sb.record_count {
        return Err(format!(
            "CoW record count mismatch: superblock {}, tree {}",
            sb.record_count,
            records.len()
        )
        .into());
    }
    Ok(records)
}

pub fn build_payload(
    records: &BTreeMap<Vec<u8>, Vec<u8>>,
    volume_id: [u8; 16],
    pages: u64,
    generation: u64,
) -> Result<Vec<u8>> {
    if !(MIN_PAGES..=MAX_PAGES).contains(&pages) || volume_id == [0u8; 16] || generation == 0 {
        return Err("invalid CoW volume parameters".into());
    }
    let mut buf = vec![0u8; usize::try_from(pages)? * PAGE_BYTES];
    let mut bm = [0u8; BITMAP_BYTES];
    bitmap_set(&mut bm, 0);
    bitmap_set(&mut bm, 1);
    let mut next_page = 2u64;
    let mut alloc = |bm: &mut [u8; BITMAP_BYTES]| -> Result<u64> {
        if next_page >= pages {
            return Err("CoW volume capacity exhausted".into());
        }
        let p = next_page;
        next_page += 1;
        bitmap_set(bm, p);
        Ok(p)
    };

    let write_page = |buf: &mut [u8], page_idx: u64, data: &[u8; PAGE_BYTES]| {
        let start = page_idx as usize * PAGE_BYTES;
        buf[start..start + PAGE_BYTES].copy_from_slice(data);
    };

    // Pack all entries into leaf pages (with overflow chains for values > 256 bytes).
    let mut leaves: Vec<(Vec<u8>, u64)> = Vec::new();
    let mut cur_leaf = [0u8; PAGE_BYTES];
    let mut cur_count = 0usize;
    let mut cur_off = LEAF_HEADER_BYTES;
    let mut cur_first_key: Option<Vec<u8>> = None;

    let flush_leaf = |buf: &mut [u8],
                      bm: &mut [u8; BITMAP_BYTES],
                      alloc: &mut dyn FnMut(&mut [u8; BITMAP_BYTES]) -> Result<u64>,
                      leaves: &mut Vec<(Vec<u8>, u64)>,
                      leaf: &mut [u8; PAGE_BYTES],
                      count: &mut usize,
                      off: &mut usize,
                      first_key: &mut Option<Vec<u8>>|
     -> Result<()> {
        if *count == 0 {
            return Ok(());
        }
        put_u64(leaf, 0, KIND_LEAF);
        put_u64(leaf, 8, *count as u64);
        put_u64(leaf, 16, *off as u64);
        seal_page(DOMAIN_PAGE, leaf);
        let page_idx = alloc(bm)?;
        write_page(buf, page_idx, leaf);
        leaves.push((first_key.take().unwrap(), page_idx));
        *leaf = [0u8; PAGE_BYTES];
        *count = 0;
        *off = LEAF_HEADER_BYTES;
        Ok(())
    };

    for (key, value) in records {
        if key.len() > MAX_KEY_BYTES {
            return Err("CoW key exceeds 64 bytes".into());
        }
        if value.len() > MAX_VALUE_BYTES {
            return Err("CoW value exceeds 32768 bytes".into());
        }
        let is_overflow = value.len() > INLINE_VALUE_LIMIT;
        let ilen = if is_overflow { OVERFLOW_DESC_BYTES } else { value.len() };
        let entry_size = ENTRY_HEADER_BYTES + key.len() + ilen;
        if cur_count > 0 && (cur_count >= MAX_LEAF_ENTRIES || cur_off + entry_size > PAGE_USABLE) {
            flush_leaf(
                &mut buf,
                &mut bm,
                &mut alloc,
                &mut leaves,
                &mut cur_leaf,
                &mut cur_count,
                &mut cur_off,
                &mut cur_first_key,
            )?;
        }
        let ov_first = if is_overflow {
            let chunks: Vec<&[u8]> = value.chunks(OVERFLOW_PAYLOAD_CAPACITY).collect();
            let mut chain_pages = Vec::with_capacity(chunks.len());
            for _ in 0..chunks.len() {
                chain_pages.push(alloc(&mut bm)?);
            }
            for (i, chunk) in chunks.iter().enumerate() {
                let mut ov = [0u8; PAGE_BYTES];
                put_u64(&mut ov, 0, KIND_OVERFLOW);
                put_u64(&mut ov, 8, chain_pages.get(i + 1).copied().unwrap_or(0));
                put_u64(&mut ov, 16, chunk.len() as u64);
                ov[OVERFLOW_HEADER_BYTES..OVERFLOW_HEADER_BYTES + chunk.len()]
                    .copy_from_slice(chunk);
                seal_page(DOMAIN_PAGE, &mut ov);
                write_page(&mut buf, chain_pages[i], &ov);
            }
            chain_pages[0]
        } else {
            0
        };
        if cur_first_key.is_none() {
            cur_first_key = Some(key.clone());
        }
        cur_leaf[cur_off] = key.len() as u8;
        cur_leaf[cur_off + 1] = if is_overflow {
            ENTRY_FLAG_OVERFLOW
        } else {
            ENTRY_FLAG_INLINE
        };
        cur_leaf[cur_off + 2..cur_off + 4].copy_from_slice(&(ilen as u16).to_le_bytes());
        let koff = cur_off + ENTRY_HEADER_BYTES;
        cur_leaf[koff..koff + key.len()].copy_from_slice(key);
        let voff = koff + key.len();
        if is_overflow {
            put_u64(&mut cur_leaf, voff, value.len() as u64);
            put_u64(&mut cur_leaf, voff + 8, ov_first);
        } else {
            cur_leaf[voff..voff + ilen].copy_from_slice(value);
        }
        cur_off += entry_size;
        cur_count += 1;
    }
    flush_leaf(
        &mut buf,
        &mut bm,
        &mut alloc,
        &mut leaves,
        &mut cur_leaf,
        &mut cur_count,
        &mut cur_off,
        &mut cur_first_key,
    )?;

    // Build balanced branch levels bottom-up until a single root remains.
    let mut level = leaves;
    let mut depth = 0usize;
    while level.len() > 1 {
        depth += 1;
        if depth > MAX_TREE_DEPTH {
            return Err("CoW tree exceeds maximum depth 4".into());
        }
        let max_fanout = MAX_BRANCH_KEYS + 1;
        let mut ranges: Vec<(usize, usize)> = Vec::new();
        let mut pos = 0usize;
        while pos < level.len() {
            let rem = level.len() - pos;
            let take = if rem > max_fanout && rem - max_fanout == 1 {
                // Avoid a 1-child trailing branch; split evenly so every branch has >= 2 children.
                rem / 2
            } else {
                rem.min(max_fanout)
            };
            ranges.push((pos, pos + take));
            pos += take;
        }
        let mut next_level = Vec::with_capacity(ranges.len());
        for (start, end) in ranges {
            let group = &level[start..end];
            let mut br = [0u8; PAGE_BYTES];
            put_u64(&mut br, 0, KIND_BRANCH);
            put_u64(&mut br, 8, (group.len() - 1) as u64);
            put_u64(&mut br, 16, group[0].1);
            for (i, (sep, child)) in group[1..].iter().enumerate() {
                let slot = BRANCH_HEADER_BYTES + i * BRANCH_SLOT_BYTES;
                put_u64(&mut br, slot, *child);
                put_u64(&mut br, slot + 8, sep.len() as u64);
                br[slot + 16..slot + 16 + sep.len()].copy_from_slice(sep);
            }
            seal_page(DOMAIN_PAGE, &mut br);
            let p = alloc(&mut bm)?;
            write_page(&mut buf, p, &br);
            next_level.push((group[0].0.clone(), p));
        }
        level = next_level;
    }

    let root_page = level.first().map_or(0, |(_, p)| *p);
    let sb = Superblock {
        volume_id,
        generation,
        page_count: pages,
        root_page,
        record_count: records.len() as u64,
        bitmap: bm,
    };
    let sb_bytes = encode_superblock(&sb);
    write_page(&mut buf, 0, &sb_bytes);
    write_page(&mut buf, 1, &sb_bytes);

    // Self-check every checksum and key before returning.
    let verified = load_records(&buf, volume_id)?;
    if verified != *records {
        return Err("CoW rebuild round-trip mismatch".into());
    }
    Ok(buf)
}

pub fn format_cow(region: Region, id: [u8; 16]) -> Result<()> {
    if id == [0u8; 16] {
        return Err("volume ID must be nonzero".into());
    }
    region.blank()?;
    let capacity = region.bytes - header::DATA_START;
    let pages = capacity / PAGE_BYTES as u64;
    let payload = build_payload(&BTreeMap::new(), id, pages, 1)?;
    let header = Header {
        id,
        generation: 1,
        region_bytes: region.bytes,
        length: capacity,
        ready: true,
    };
    region.write(header::DATA_START, &payload)?;
    region.sync()?;
    region.publish_header(&header)?;
    region.sync()?;
    Ok(())
}

pub fn build_volume(records: &BTreeMap<Vec<u8>, Vec<u8>>, target_header: &Header) -> Result<Vec<u8>> {
    let capacity = target_header.capacity();
    let pages = capacity / PAGE_BYTES as u64;
    let generation = target_header.generation.max(1);
    let payload = build_payload(records, target_header.id, pages, generation)?;
    let mut header = target_header.clone();
    header.ready = true;
    header.length = capacity;
    let hdr_block = header.encode();
    let mut volume = Vec::with_capacity(usize::try_from(target_header.region_bytes)?);
    volume.extend_from_slice(&hdr_block);
    volume.extend_from_slice(&hdr_block);
    volume.extend_from_slice(&payload);
    Ok(volume)
}

pub fn read_region_records(region: &Region) -> Result<compact::Records> {
    let header = region.headers()?;
    if !header.ready || header.length == 0 {
        return Err("volume formatting is incomplete".into());
    }
    if is_cow_region(region)? {
        let capacity = usize::try_from(header.capacity())?;
        let mut payload = vec![0u8; capacity];
        region.read(header::DATA_START, &mut payload)?;
        let rows = load_records(&payload, header.id)?;
        let mut all = compact::Records::new();
        all.insert(OBJECTS_TABLE.to_owned(), rows);
        let mut meta = BTreeMap::new();
        meta.insert(ID_KEY.to_vec(), header.id.to_vec());
        all.insert("volume-lab".to_owned(), meta);
        Ok(all)
    } else {
        let db = open(region.clone())?;
        compact::records(&db)
    }
}

pub fn read_private_objects(path: &Path, offset: u64, bytes: u64) -> Result<BTreeMap<Vec<u8>, Vec<u8>>> {
    let region = Region::new(Arc::new(Image::open(path)?), offset, bytes)?;
    let all = read_region_records(&region)?;
    Ok(all.get(OBJECTS_TABLE).cloned().unwrap_or_default())
}

/// Apply an existing redb-based host fixture mutation to either a redb or CoW volume.
pub fn edit_via_redb(
    path: &Path,
    offset: u64,
    bytes: u64,
    edit: impl FnOnce(&Path, u64, u64) -> Result<()>,
) -> Result<()> {
    let is_cow = {
        let region = Region::new(Arc::new(Image::open(path)?), offset, bytes)?;
        is_cow_region(&region)?
    };
    if !is_cow {
        return edit(path, offset, bytes);
    }
    let image = Arc::new(Image::open(path)?);
    let region = Region::new(image.clone(), offset, bytes)?;
    let header = region.headers()?;
    let before = read_region_records(&region)?;
    let scratch_bytes = header
        .region_bytes
        .checked_mul(4)
        .ok_or("scratch overflow")?;
    let dir = std::env::temp_dir().join(format!(
        "cathedral-cow-edit-{}-{}",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap_or_default()
            .as_nanos()
    ));
    std::fs::create_dir_all(&dir)?;
    let scratch_path = dir.join("scratch.raw");
    let result = (|| -> Result<Vec<u8>> {
        let mut scratch_hdr = header.clone();
        scratch_hdr.region_bytes = scratch_bytes;
        let rebuilt_redb = compact::rebuild_redb(&before, &scratch_hdr)?;
        let scratch_img = Image::create(&scratch_path, scratch_bytes)?;
        scratch_img.write(0, &rebuilt_redb)?;
        scratch_img.sync_data()?;
        drop(scratch_img);
        edit(&scratch_path, 0, scratch_bytes)?;
        let db = open(Region::new(Arc::new(Image::open(&scratch_path)?), 0, scratch_bytes)?)?;
        let after = compact::records(&db)?;
        drop(db);
        let mut next_hdr = header.clone();
        next_hdr.generation = header.generation.checked_add(1).ok_or("generation exhausted")?;
        let rows = after.get(OBJECTS_TABLE).cloned().unwrap_or_default();
        build_volume(&rows, &next_hdr)
    })();
    let _ = std::fs::remove_dir_all(&dir);
    let volume = result?;
    region.write(0, &volume)?;
    region.sync()?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cow_roundtrip_inline_overflow_and_multilevel_btree() {
        let mut records = BTreeMap::new();
        for i in 0u64..400 {
            let mut key = vec![0u8, b'h'];
            key.extend_from_slice(&i.to_be_bytes());
            let val = if i % 17 == 0 {
                vec![(i & 0xff) as u8; 4032]
            } else if i % 29 == 0 {
                vec![(i & 0xff) as u8; 9000]
            } else {
                vec![(i & 0xff) as u8; 56]
            };
            records.insert(key, val);
        }
        let id = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1];
        let payload = build_payload(&records, id, 1024, 1).unwrap();
        assert!(is_cow_payload(&payload));
        let loaded = load_records(&payload, id).unwrap();
        assert_eq!(loaded, records);
    }
}
