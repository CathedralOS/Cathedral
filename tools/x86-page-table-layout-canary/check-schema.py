#!/usr/bin/env python3
"""Check the canonical PTE fields and the requested packed bit positions."""
import re
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
original=(ROOT/'source/platform/drivers/facts/x86_page_table_entry.omg').read_text()
record = re.search(r'public data X86PageTableEntry.*?\{([^}]*)\}', original, re.S)[1]
fields = re.findall(r'(\w+): (\w+);', record)
expected_flags = ['present','writable','user','write_through','cache_disable','accessed','dirty','page_size_or_pat','global']
assert fields == [(name, 'bool') for name in expected_flags] + [
    ('software_low', 'u8'), ('frame_number', 'u64'), ('software_high', 'u8'),
    ('protection_key', 'u8'), ('no_execute', 'bool'),
]
policy=(ROOT/'source/platform/drivers/facts/x86_page_table_layout.omg').read_text()
rows=re.findall(r'key: schema.fields\[(\d+)\].key,\s*representation: \|layout\|::FieldPlan::Bits \{\s*container: (\d+),\s*container_width: (\d+),\s*destination_lsb: (\d+),\s*source_lsb: (\d+),\s*width: (\d+),',policy)
expected=[(i,0,64,offset,0,width) for i,(offset,width) in enumerate([(i,1) for i in range(9)]+[(9,3),(12,40),(52,7),(59,4),(63,1)])]
assert [tuple(map(int,row)) for row in rows]==expected
for text in ['entry_count: 14','size_fixed: 8','size_is_dynamic: false','align: 8']:assert text in policy
print('Canonical 14-field schema and all 64 requested bit positions agree.')
