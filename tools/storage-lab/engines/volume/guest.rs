//! Independent host verification of the actual guest's atomic three-record update.
use super::*;
use redb::ReadableTable;
use redb::ReadableTableMetadata;
pub fn verify(path: &Path, offset: u64, bytes: u64, revision: u64) -> Result<()> {
    let image = Arc::new(Image::open(path)?);
    let region = Region::new(image, offset, bytes)?;
    if cow::is_cow_region(&region)? {
        let all = cow::read_region_records(&region)?;
        let records = all.get(cow::OBJECTS_TABLE).ok_or("missing CoW records")?;
        assert_eq!(records.len(), 3);
        for key in 1u64..=3 {
            assert_eq!(
                records
                    .get(&key.to_be_bytes()[..])
                    .ok_or("missing guest record")?
                    .as_slice(),
                revision.to_le_bytes()
            );
        }
        println!("VERIFIED: guest record/head/event at revision {revision}");
        return Ok(());
    }
    let db = open(region)?;
    let tx = db.begin_read()?;
    let table = tx.open_table(TableDefinition::<u64, &[u8]>::new("guest-runtime"))?;
    assert_eq!(table.len()?, 3);
    for key in 1..=3 {
        assert_eq!(
            table.get(key)?.ok_or("missing guest record")?.value(),
            revision.to_le_bytes()
        );
    }
    println!("VERIFIED: guest record/head/event at revision {revision}");
    Ok(())
}
