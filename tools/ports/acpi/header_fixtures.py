#!/usr/bin/env python3
"""Original synthetic ACPI header fixtures; no firmware or upstream AML inputs."""
import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def fixture_selectors(declarations):
    """Resolve the fixture templates' named ACPI declarations to their files."""
    names = {name: f'|{module}|::{name}' for module, members in declarations.items() for name in members}
    # A record field, variant or explicit selector already has an owner.
    references = re.compile(r'(?<![.:\w])\b(?:' + '|'.join(map(re.escape, names)) + r')\b(?!\s*:(?!:))')
    return lambda source: references.sub(lambda match: names[match[0]], source)


def fixture_program(lines, declarations):
    body = '\n'.join(lines[2:])
    imports = [f'use {{acpi}}/{name}.omg;' for name in declarations if f'|{name}|::' in body]
    return '\n'.join([*lines[:2], *imports, body]) + '\n'


def fix(data, offset, length=None):
    data[offset] = 0
    data[offset] = (-sum(data[:length])) & 255
    return data


def sdt(signature=b'RSDT', payload=b'', revision=1):
    data = bytearray(36) + payload
    data[:4] = signature
    data[4:8] = len(data).to_bytes(4, 'little')
    data[8] = revision
    data[10:16] = b'CATOS '
    data[16:24] = b'ORIGINAL'
    data[24:28] = (0x12345678).to_bytes(4, 'little')
    data[28:32] = b'CATL'
    data[32:36] = (0x87654321).to_bytes(4, 'little')
    return fix(data, 9)


def cases():
    return json.loads((HERE / 'header-cases.json').read_text())['cases']


def render(rows, evaluate=True):
    out=['// SPDX-License-Identifier: MIT OR Apache-2.0',
         '// Generated original fixtures by header_fixtures.py; do not edit.',
         'use {acpi}/headers.omg;', 'use {acpi}/parser.omg;', 'use {acpi}/bytes.omg;']
    for row in rows:
        kind=row['kind'];length=row['length'];xsdt=str(row.get('xsdt',False)).lower()
        out += [f"machine test_{row['name']}() -> bool {{",'    let mut input: [u8; 4096];']
        out += [f'    input[{i}] = {b};'for i,b in enumerate(bytes.fromhex(row['bytes'])) if b]
        typ={'rsdp':'|headers|::RsdpResult','sdt':'|headers|::SdtResult','root':'|headers|::RootResult','checksum':'|headers|::ChecksumResult','entry':'|headers|::EntryResult'}[kind]
        call={'rsdp':f'|parser|::parse_rsdp(&input, {length})','sdt':f'|parser|::parse_sdt(&input, {length}, |headers|::SIGNATURE_RSDT)',
              'root':f'|parser|::parse_root(&input, {length}, {xsdt})','checksum':f'|bytes|::checksum(&input, {length})','entry':f"|parser|::root_entry(&input, {length}, {xsdt}, {row.get('index',0)})"}[kind]
        out += [f'    let result: {typ} = {call};']
        checks=[f"result.error == {row['error']}"]
        if not row['error']:
            for key,field in [('address','rsdt_address'),('declared','length'),('revision','revision')]:
                if key in row and kind in ('rsdp','sdt'):checks.append(f"result.value.{field} == {row[key]}")
            if kind=='rsdp' and isinstance(row.get('xsdt'),int):checks.append(f"result.value.xsdt_address == {row['xsdt']}")
            if kind=='rsdp' and 'reserved_index' in row:checks.append(f"result.value.reserved[{row['reserved_index']}] == 1")
            if row.get('raw_oem') is not None:checks.append(f"result.value.oem_id[0] == {row['raw_oem']}")
            if row.get('raw_table') is not None:checks.append(f"result.value.oem_table_id[0] == {row['raw_table']}")
            if kind=='sdt':checks += ['result.value.oem_revision == 0x12345678','result.value.creator_id == 0x4c544143','result.value.creator_revision == 0x87654321']
            if kind=='root':
                checks += [f"result.entry_count == {row['count']}",f"result.entry_size == {8 if row['xsdt'] else 4}"]
                for i,address in enumerate(row['addresses']):
                    out += [f'    let entry{i}: |headers|::EntryResult = |parser|::root_entry(&input, {length}, {xsdt}, {i});']
                    checks += [f'entry{i}.error == 0',f'entry{i}.address == {address}']
                out += [f"    let end: |headers|::EntryResult = |parser|::root_entry(&input, {length}, {xsdt}, {row['count']});",
                        f'    let huge: |headers|::EntryResult = |parser|::root_entry(&input, {length}, {xsdt}, 18446744073709551615);']
                checks += ['end.error == 10','huge.error == 10']
            if kind=='entry':checks.append(f"result.address == {row['address']}")
            if kind=='rsdp' and 'selected' in row:
                out += ['    let selected: |headers|::RootPointer = |parser|::select_root(result, false);']
                checks += [f"selected.address == {row['selected']}",f"selected.available == {str(row['selected'] != 0).lower()}",'selected.entry_size == 4']
            if kind=='checksum': checks.append(f"result.sum == {row['sum']}")
            if row['name']=='rsdp_extended':
                out += ['    let preferred: |headers|::RootPointer = |parser|::select_root(result, false);','    let fallback: |headers|::RootPointer = |parser|::select_root(result, true);']
                checks += ['preferred.available','preferred.address == 0xfedcba9876543210','preferred.entry_size == 8',
                           'fallback.available','fallback.address == 0x81234567','fallback.entry_size == 4']
        elif kind=='rsdp':
            out += ['    let selected: |headers|::RootPointer = |parser|::select_root(result, false);']
            checks += ['!selected.available','selected.address == 0']
        out += ['    '+' &&\n    '.join(checks),' }']
    if evaluate:
        out += ['machine test_result() -> i32 {','    transition '+' &&\n        '.join(f"test_{r['name']}()"for r in rows)+' { true -> (0) _ -> (1) }','}',
                'const TEST_RESULT: i32 = test_result();','machine require_success(value: i32) requires value == 0; {}',
                'data Main {}','machine Main::main(&mut self) { require_success(TEST_RESULT); }','']
    else:
        out += ['// Source-check every authored fixture; check.py evaluates bounded groups separately.',
                'data Main {}','machine Main::main(&mut self) {}','']
    return '\n'.join(out)


def main():
    import os, subprocess
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    cmd=[os.environ.get('OMEGA','omega'),'run','--psi-work-budget','100000000',str(HERE/'gen-fixtures/build.omg'),'--','header']
    if args.check:
        cmd.append('--check')
    subprocess.run(cmd,cwd=ROOT,stdin=subprocess.DEVNULL,check=True)


if __name__=='__main__':main()
