#!/usr/bin/env python3
"""Verify that the current gate schema requests the original seven placements."""
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
old = subprocess.check_output(
    ['git', 'show', 'd4b8fa5aae189e9ee10768a1e6de5c1370fb5dcb:source/drivers/facts/x86_idt_gate.omg'],
    cwd=ROOT, text=True,
)
facts = ROOT / 'source/platform/drivers/facts'
new = (facts / 'x86_idt_gate.omg').read_text()
plan = (facts / 'x86_idt_gate_layout.omg').read_text()


def fields(source):
    record = re.search(r'data X86IdtGate\b[^{]*\{([^}]+)\}', source)[1]
    return re.findall(r'(\w+): (\w+)(?: \[[^\]]+\])?;', record)


def placements(source):
    normalized = source.replace('|layout|::', '').replace('placement:', 'representation:')
    rows = re.findall(r'entries\[(\d+)\]\s*=\s*FieldEntry\s*\{(.*?)\n\s*\};', normalized, re.S)
    return [(int(index), ''.join(row.split())) for index, row in rows]


assert fields(old) == fields(new), 'canonical gate fields changed'
assert re.findall(r'\bconst [^;]+;', old) == re.findall(r'\bconst [^;]+;', new)
for field, bound in [('ist', 7), ('reserved', 0)]:
    assert re.search(rf'{field}: u\d+ \[0\.\.={bound}\]', old)
    assert f'0 <= self.{field} && self.{field} <= {bound}' in new
assert len(placements(old)) == 7 and placements(old) == placements(plan)
for field, value in [('entry_count', '7'), ('size_fixed', '16'), ('size_is_dynamic', 'false'), ('align', '16')]:
    assert all(re.search(rf'{field}:\s*{value}\b', source) for source in [old, plan])
print('PASS canonical gate fields, bounds, constants and seven 16-byte/align16 placements')
