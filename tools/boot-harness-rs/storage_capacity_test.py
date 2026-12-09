"""Full retained quota in the ordinary desktop: saves refuse and drafts survive.

The interactive QMP verification driver lives in native pure Omega at
`tools/boot-harness-rs/desktop-runner/workloads_core.omg` (`storage-capacity`).
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import shutil
import subprocess
import sys
import database_image
import disk_image
import run as harness
import volume_cli


def run(source):
    before=source.read_bytes()
    output=harness.BUILD/'storage-capacity'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    profile=output/'storage-capacity.json'
    shutil.copyfile(harness.WORKSPACE/'distribution/profile.json',profile)
    subprocess.run([sys.executable,str(Path(__file__).with_name('run.py')),'--release','--build-only','--profile',str(profile)],check=True)
    shutil.copytree(harness.BUILD/'storage-capacity-interactive/esp',output/'esp')
    image=output/'guest.raw';shutil.copyfile(source,image)
    volume_cli.capacity_fixture(image, database_image.OFFSET, database_image.VOLUME_BYTES)
    full=output/'full-before.raw';shutil.copyfile(image,full)
    qemu=harness.find_qemu()
    command=[qemu,'-machine','q35','-cpu',harness.QEMU_X86_64_CPU,'-accel','tcg','-smp','1','-m', harness.guest_memory_mib(output / 'esp')]+harness.QEMU_VIRTIO_TABLET_ARGS+harness.firmware_args(qemu,output)
    command+=['-drive',harness.QEMU_ESP_DRIVE,'-nic','none','-monitor','none','-no-reboot','-display','none']+disk_image.arguments(image)
    for boot in range(2):
        harness.run_desktop_runner(output, 240, 'storage-capacity', command, reboot=True)
        shutil.copyfile(output/'serial.log',output/f'boot-{boot+1}-serial.log')
    volume_cli.verify_unchanged(full, image, database_image.OFFSET, database_image.VOLUME_BYTES)
    assert source.read_bytes()==before
    print(f'PASS: full-store desktop and cold reopen, exact records preserved; artifacts: {output}')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image',type=Path,help='completed ordinary desktop fixture; copies only')
    run(parser.parse_args().image)
