#!/usr/bin/env python3
"""Original inert topology expectations, including pin deviations."""
import argparse,json
from fixed_model import HERE,ROOT
from header_fixtures import fixture_program
IMPORTS={'topology':['TopologyHeader','topology_header','ObservedBootApic','Processor','processor','TopologyStep','TopologyFact','topology_fact','topology_next','NmiProcessor','LocalInterruptLine'],
 'madt':['MadtEntry','Polarity','TriggerMode'],
 'fixed_types':['LocalApicEntry','LocalX2ApicEntry','IoApicEntry','InterruptSourceOverrideEntry','NmiSourceEntry','LocalApicNmiEntry','X2ApicNmiEntry','LocalApicAddressOverrideEntry','MultiprocessorWakeupEntry','GiccEntry','GicdEntry','GicMsiFrameEntry','GicRedistributorEntry','GicInterruptTranslationServiceEntry','EntryHeader','Fadt'],
 'timers':['pm_timer','PmTimerResult'],
 'gas':['OptionalRawGas','RawGenericAddress'],
 'pci_regions':['PciConfigRegion','PciRegionResult','PciAddressResult','physical_address','find_address','pci_region']}


def cases():
 return json.loads((HERE/'topology-cases.json').read_text())['cases']


def render(rows,evaluate=True):
 out=['// SPDX-License-Identifier: MIT OR Apache-2.0','// Original inert topology semantic fixtures.']
 for row in rows:
  if row['helper']:out.append(row['helper'])
  out += [f'machine test_{row["name"]}() -> bool {{','    let mut input: [u8; 4096];']
  out += [f'    input[{i}] = {b};'for i,b in enumerate(bytes.fromhex(row['bytes']))if b]
  out += ['    '+line for line in row['body']]+['    '+' &&\n    '.join(row['checks']),'}']
 if evaluate:
  out += ['machine test_result() -> i32 { transition '+' && '.join('test_'+r['name']+'()'for r in rows)+' { true -> (0) _ -> (1) } }','const TEST_RESULT: i32 = test_result();','machine require_success(value: i32) requires value == 0; {}','data Main {}','machine Main::main(&mut self) { require_success(TEST_RESULT); }']
 else:out +=['data Main {}','machine Main::main(&mut self) {}']
 return fixture_program(out, IMPORTS)


def main():
 import os, subprocess
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
 cmd=[os.environ.get('OMEGA','omega'),'run','--psi-work-budget','100000000',str(HERE/'gen-fixtures/build.omg'),'--','topology']
 if args.check:
  cmd.append('--check')
 subprocess.run(cmd,cwd=ROOT,stdin=subprocess.DEVNULL,check=True)

if __name__=='__main__':main()
