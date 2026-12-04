// Explicit lifecycle: validate assigned space, initialize an engine while marked
// formatting, durably close it, then publish ready. Opening never formats.
use super::Result;
use backend::Backend;
use header::{Header, geometry};
use image::Image;
use redb::{Database, ReadableDatabase, ReadableTable, StorageBackend, TableDefinition};
use region::Region;
use std::{path::Path, sync::Arc};

const TABLE: TableDefinition<&[u8], &[u8]> = TableDefinition::new("volume-lab");
const ID_KEY: &[u8] = b"volume-id";

pub fn run(args: &[String]) -> Result<()> {
    match args.first().map(String::as_str) {
        Some("install") => install::run(&args[1..]),
        Some("capacity-fixture") if args.len() == 4 => cow::edit_via_redb(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, capacity::fill),
        Some("failure-fixture") if args.len() == 6 => {
            let content = std::fs::read(&args[5])?;
            cow::edit_via_redb(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, |p, o, b| failure::prepare(p, o, b, &args[4], &content))
        }
        Some("startup-path-fixture") if args.len() == 5 => cow::edit_via_redb(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, |p, o, b| failure::rename(p, o, b, &args[4])),
        Some("verify-unchanged") if args.len() == 5 => difference::unchanged(Path::new(&args[1]), Path::new(&args[2]), args[3].parse()?, args[4].parse()?),
        Some("compact") if args.len() == 4 => compact::run(Path::new(&args[1]), args[2].parse()?, args[3].parse()?),
        Some("grow") if args.len() == 5 => compact::grow(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, args[4].parse()?),
        Some("configure-fixture") if args.len()==5 => {
            let missing = match args[4].as_str(){"missing"=>true,"renamed"=>false,_=>return Err("fixture mode".into())};
            cow::edit_via_redb(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, |p, o, b| configuration::prepare(p, o, b, missing))
        }
        Some("inspect-hierarchy") if args.len()==4 => hierarchy::inspect(Path::new(&args[1]),args[2].parse()?,args[3].parse()?),
        Some("upgrade-hierarchy") if args.len()>=4 => cow::edit_via_redb(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, |p, o, b| hierarchy::upgrade(p, o, b, &args[4..])),
        Some("upgrade-labels" | "upgrade-app-close") if args.len() == 5 => {
            let leg = labels::legacy(Path::new(&args[4]))?;
            let app_close = args[0] == "upgrade-app-close";
            cow::edit_via_redb(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, |p, o, b| labels::upgrade(p, o, b, &leg, app_close))
        }
        Some("verify-desktop") if args.len() >= 16 => desktop::verify(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, &seed::load(&args[4..16])?, &args[16..]),
        Some("verify-colors") | Some("verify-notes") if args.len() == 6 => {
            let last = [args[4].parse()?, args[5].parse()?];
            if args[0] == "verify-colors" { colors::verify(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, last) }
            else { notes::verify(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, last) }
        }
        Some("verify-objects") | Some("verify-retention") if args.len() == 5 => objects::verify(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, args[4].parse()?, args[0] == "verify-retention"),
        Some("verify-guest") if args.len() == 5 => guest::verify(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, args[4].parse()?),
        Some("seed") if args.len() >= 6 => {
            let progs = seed::load(&args[4..])?;
            cow::edit_via_redb(Path::new(&args[1]), args[2].parse()?, args[3].parse()?, |p, o, b| seed::seed(p, o, b, &progs))
        }
        Some("prove") if args.len() == 2 => proof::run(Path::new(&args[1])),
        Some("format-cow") if args.len() == 4 => {
            let bytes = args[2].parse()?;
            geometry(bytes)?;
            let id = u128::from_str_radix(&args[3], 16)?.to_be_bytes();
            if id == [0; 16] { return Err("volume ID must be nonzero".into()); }
            let image = Arc::new(Image::create(Path::new(&args[1]), bytes)?);
            cow::format_cow(Region::new(image, 0, bytes)?, id)?;
            println!("FORMATTED CoW volume; bytes={bytes} id={}", args[3]);
            Ok(())
        }
        Some("format") if args.len() == 4 => {
            let bytes = args[2].parse()?;
            geometry(bytes)?;
            let id = u128::from_str_radix(&args[3], 16)?.to_be_bytes();
            if id == [0; 16] { return Err("volume ID must be nonzero".into()); }
            let image = Arc::new(Image::create(Path::new(&args[1]), bytes)?);
            format(Region::new(image, 0, bytes)?, id)?;
            println!("FORMATTED experimental volume; bytes={bytes} id={}", args[3]);
            Ok(())
        }
        Some("open") | Some("inspect") if args.len() == 4 => {
            let image = Arc::new(Image::open(Path::new(&args[1]))?);
            let region = Region::new(image, args[2].parse()?, args[3].parse()?)?;
            let header = region.headers()?;
            if args[0] == "open" { let _rows = cow::read_region_records(&region)?; }
            println!("VOLUME ready={} generation={} capacity={} logical_length={} id={:032x}", header.ready, header.generation, header.capacity(), header.length, u128::from_be_bytes(header.id));
            Ok(())
        }
        _ => Err("usage: engines volume prove NEW_DIRECTORY | format NEW_IMAGE BYTES ID_HEX | open IMAGE OFFSET BYTES | inspect IMAGE OFFSET BYTES | compact IMAGE OFFSET BYTES | grow IMAGE OFFSET OLD_BYTES NEW_BYTES | verify-guest/verify-objects/verify-retention IMAGE OFFSET BYTES REVISION | verify-desktop IMAGE OFFSET BYTES (PARENT FILE)... | verify-colors/verify-notes IMAGE OFFSET BYTES LAST0 LAST1 | seed IMAGE OFFSET BYTES (PARENT FILE)... | upgrade-labels/upgrade-app-close IMAGE OFFSET BYTES LEGACY_LIST | failure-fixture IMAGE OFFSET BYTES login|notes|launcher|user CONTENT_FILE | startup-path-fixture IMAGE OFFSET BYTES login|users | verify-unchanged BEFORE AFTER OFFSET BYTES".into()),
    }
}

fn format(region: Region, id: [u8; 16]) -> Result<()> {
    if id == [0; 16] {
        return Err("volume ID must be nonzero".into());
    }
    region.blank()?; // Inspect the whole range before the first mutation.
    let header = Header {
        id,
        generation: 0,
        region_bytes: region.bytes,
        length: 0,
        ready: false,
    };
    region.publish_header(&header)?;
    let backend = Backend::new(region, header);
    let db = Database::builder()
        .set_cache_size(1024 * 1024)
        .create_with_backend(backend.clone())?;
    let mut tx = db.begin_write()?;
    tx.set_durability(redb::Durability::Immediate)?;
    tx.open_table(TABLE)?.insert(ID_KEY, id.as_slice())?;
    tx.commit()?;
    drop(db); // Includes any engine close-time housekeeping while still formatting.
    backend.sync_data()?;
    backend.mark_ready()?;
    Ok(())
}

fn open(region: Region) -> Result<Database> {
    let header = region.headers()?;
    if !header.ready || header.length == 0 {
        return Err("volume formatting is incomplete".into());
    }
    let id = header.id;
    // redb's custom backend entry also permits creation, but it creates only at
    // length zero. The ready envelope above forbids that state; nonempty invalid
    // engine headers are rejected by redb, never treated as a new database.
    let db = Database::builder()
        .set_cache_size(1024 * 1024)
        .create_with_backend(Backend::new(region, header))?;
    {
        let read = db.begin_read()?;
        let table = read.open_table(TABLE)?;
        let found = table.get(ID_KEY)?.ok_or("missing volume identity record")?;
        if found.value() != id {
            return Err("envelope/engine identity mismatch".into());
        }
    }
    Ok(db)
}
