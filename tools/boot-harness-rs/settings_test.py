"""Edit saved matrix layout through F5; verify cancel, live apply, retained drafts and clone isolation."""
import probe_programs
import argparse
import json
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import capture
import database_image
import disk_image
import pointer_test
import run as harness


def exercise(stream, output, serial, boot, recovery=False, render_race=False):
    width, height, _ = pointer_test.read_scanout(stream, output)
    font = bytes.fromhex((harness.REPO / 'source/platform/libraries/bitmap-font/font.hex').read_text(encoding='utf-8'))

    def click(x, y):
        capture.command(stream, 'input-send-event', {'events': [
            {'type': 'abs', 'data': {'axis': 'x', 'value': round(x * 32767 / (width - 1))}},
            {'type': 'abs', 'data': {'axis': 'y', 'value': round(y * 32767 / (height - 1))}}]})
        time.sleep(0.07)
        for down in (True, False):
            capture.command(stream, 'input-send-event', {'events': [
                {'type': 'btn', 'data': {'button': 'left', 'down': down}}]})
            time.sleep(0.1)

    def pixel(data, x, y):
        return data[(y * width + x) * 3:(y * width + x) * 3 + 3].hex()

    def text(data, x, y, value):
        for i, ch in enumerate(value):
            for row, bits in enumerate(font[(ord(ch) - 32) * 7:(ord(ch) - 31) * 7]):
                for col in range(5):
                    white = pixel(data, x + i * 12 + col * 2, y + row * 2) == 'ffffff'
                    if white != bool(bits & (1 << (4 - col))):
                        return False
        return True

    def scan(check, description):
        deadline = time.monotonic() + 30
        while True:
            log = (output / 'serial.log').read_text(encoding='utf-8', errors='replace')
            assert all(s not in log for s in ('user panic:', 'CATHEDRAL_RS_PANIC', 'storage offline')), log[-3000:]
            w, h, data = pointer_test.read_scanout(stream, output)
            if check(data):
                capture.save_png(output, w, h, data)
                return data
            if time.monotonic() >= deadline:
                capture.save_png(output, w, h, data)
                raise AssertionError(f'{description}: {output}')
            time.sleep(0.08)

    if boot == 3:
        click((width - 280) // 2 + 216, height // 2)  # NEW USER
        scan(lambda d: pixel(d, width // 2, height // 2 - 12) == 'c7a2ed', 'second user')
        click(width // 2, height // 2)
    else:
        click((width - 280) // 2 + 64, height // 2)
    margin, bar = (24, 96) if boot == 2 else (8, 80)
    center = margin + 32
    scan(lambda d: pixel(d, margin+24, height-margin-bar//2-8) == 'd6e5ef', 'launcher')
    click(margin+32+(0 if render_race else 56), height-margin-bar//2)
    app_x = margin

    def gate(marker):
        deadline = time.monotonic() + 90
        while marker not in (output / 'serial.log').read_text(encoding='utf-8', errors='replace'):
            assert time.monotonic() < deadline, marker
            time.sleep(0.1)

    if render_race:
        gate('render gate create')
    else:
        scan(lambda d: pixel(d, app_x + 5, margin + 10) in ('315ca8', 'd18b35'), 'Colors')

    def open_settings():
        click(width-margin-100, height-margin-16)
        scan(lambda d: text(d, (width-512)//2+4, height-margin-bar+10, 'BAR HEIGHT'), 'settings panel')

    def action(row, right):
        click((width-512)//2 + row*176 + (120 if right else 40), height-margin-bar+60)

    def values(expected_width, expected_margin):
        def x(value):
            return (width-512)//2 + (160 - len(str(value)) * 12) // 2
        scan(lambda d: text(d, x(expected_width), height-margin-bar+30, str(expected_width))
             and text(d, x(expected_margin)+176, height-margin-bar+30, str(expected_margin)), 'saved values')

    open_settings()
    values(bar, margin)
    if render_race:
        action(0, True)
        action(2, False)
        bar = 96
        center = margin + 32
        app_x = margin
        scan(lambda d: text(d, width-margin-184, height-margin-48, 'APPLIED'), 'resize during creation')
        gate('render gate image')
        action(1, True)
        action(2, False)
        margin = 24
        center = margin + 32
        app_x = margin
        scan(lambda d: text(d, width-margin-184, height-margin-48, 'APPLIED'), 'resize during bitmap publication')
        # Both invalidation paths must actually execute, not just leave a green screen.
        deadline = time.monotonic() + 90
        while True:
            log = (output / 'serial.log').read_text(encoding='utf-8', errors='replace')
            if log.count('render invalidated; draft retained') == 2:
                break
            assert time.monotonic() < deadline, log[-3000:]
            time.sleep(0.1)
        scan(lambda d: pixel(d, app_x + 5, margin + 10) == '27664a', 'Notes rebuilt after both invalidations')
        assert log.count('note-loaded') == 1, 'app restarted or reloaded instead of retaining its document'
        action(2, True)
        click(app_x + 200, margin + 130)
        for down in (True, False):
            capture.command(stream, 'input-send-event', {'events': [
                {'type': 'key', 'data': {'down': down, 'key': {'type': 'qcode', 'data': 'z'}}}]})
            time.sleep(0.07)
        scan(lambda d: pixel(d, app_x + 5, margin + 10) == '9b7028', 'Notes input after forced render races')
        return
    if boot == 1:
        action(0, True)
        action(1, True)
        values(96, 24)
        action(2, True)  # CANCEL
        open_settings()
        values(80, 8)
        action(0, True)
        action(1, True)
        action(2, False)  # SAVE
        if recovery:
            scan(lambda d: text(d, width-margin-184, height-margin-48, 'SAVE FAILED'), 'lost save acknowledgement')
            deadline = time.monotonic() + 45
            while 'storage replaced; explicit grants restored' not in (output / 'serial.log').read_text(encoding='utf-8', errors='replace'):
                assert time.monotonic() < deadline, 'provider was not restored'
                time.sleep(0.1)
            action(2, False)  # Reconcile the committed bytes before retrying.
        margin, bar = 24, 96
        center = margin + 32
        app_x = margin
        data = scan(lambda d: text(d, width-margin-184, height-margin-48, 'APPLIED'), 'live layout acknowledgement')
        if recovery:
            log = (output / 'serial.log').read_text(encoding='utf-8', errors='replace')
            commits = log.count('STORAGE_TRACE provider-begin 0 3 ') or log.count('Cathedral objects heap: committed')
            assert commits == 1, 'reconciliation repeated the committed write'
        assert pixel(data, app_x + 5, margin + 10) in ('315ca8', 'd18b35'), 'live layout lost the running Colors app'
        values(96, 24)
        shutil.copyfile(output / 'display.png', output / 'settings-panel.png')
    action(2, True)
    scan(lambda d: pixel(d, margin+24, height-margin-bar//2-8) == 'd6e5ef', 'return to apps')

    if boot == 1 and not recovery:
        # Keep a dirty Notes process alive through two more live arrangements.
        def key(code):
            for down in (True, False):
                capture.command(stream, 'input-send-event', {'events': [
                    {'type': 'key', 'data': {'down': down, 'key': {'type': 'qcode', 'data': code}}}]})
                time.sleep(0.07)

        def note_bitmap(data):
            return b''.join(data[((margin + 20 + y) * width + app_x + 10) * 3:
                                 ((margin + 20 + y) * width + app_x + 190) * 3] for y in range(64))

        click(width - margin - 14, margin + 10)  # Close Colors at its new position.
        scan(lambda d: pixel(d, app_x + 5, margin + 10) == '101827', 'resized Colors close')
        click(margin+32, height-margin-bar//2)  # A later launch must use the new standing layout.
        clean = note_bitmap(scan(lambda d: pixel(d, app_x + 5, margin + 10) == '27664a'
                                 and b'\xff\xff\xff' in note_bitmap(d), 'Notes under new layout'))
        click(app_x + 200, margin + 130)
        key('z')
        draft = note_bitmap(scan(lambda d: pixel(d, app_x + 5, margin + 10) == '9b7028'
                                 and note_bitmap(d) != clean, 'dirty note'))
        open_settings()
        action(0, True)
        action(1, False)
        action(2, False)
        margin, bar = 8, 112
        center = margin + 32
        app_x = margin
        scan(lambda d: text(d, width-margin-184, height-margin-48, 'APPLIED')
             and note_bitmap(d) == draft and pixel(d, app_x + 5, margin + 10) == '9b7028', 'dirty note survived resize')
        action(2, True)
        click(app_x + 200, margin + 130)
        key('x')
        draft = note_bitmap(scan(lambda d: note_bitmap(d) != draft, 'input after resize'))
        open_settings()
        action(0, False)
        action(1, True)
        action(2, False)
        margin, bar = 24, 96
        center = margin + 32
        app_x = margin
        scan(lambda d: text(d, width-margin-184, height-margin-48, 'APPLIED')
             and note_bitmap(d) == draft, 'second live resize preserved edited draft')
        action(2, True)
        click(width - margin - 14, margin + 10)
        scan(lambda d: text(d, app_x + 10, margin + 20, 'UNSAVED NOTE'), 'resized Notes close protects draft')
        click(app_x + 30, margin + 76)  # Cancel the close dialog.
        click(app_x + 200, margin + 130)  # Move the cursor outside the compared bitmap.
        scan(lambda d: note_bitmap(d) == draft, 'cancel close retains resized draft')
        key('f1')
        scan(lambda d: pixel(d, app_x + 5, margin + 10) == '27664a', 'save after resize')
        click(width - margin - 14, margin + 10)
        scan(lambda d: pixel(d, app_x + 5, margin + 10) == '101827', 'clean Notes close after resize')
        click(margin+88, height-margin-bar//2)
        scan(lambda d: pixel(d, app_x + 5, margin + 10) in ('315ca8', 'd18b35'), 'future launch follows final layout')


def run(source, recovery=False, render_race=False, source_profile=None):
    here = Path(__file__).resolve().parent
    output = harness.BUILD / 'settings' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    profile = source_profile or harness.REPO / 'source/distribution/profile.json'
    esp = harness.BUILD / 'interactive/esp'
    build = [sys.executable, str(here / 'run.py'), '--release', '--build-only']
    if source_profile is not None and not (recovery or render_race):
        build += ['--profile', str(profile)]
        esp = harness.BUILD / (profile.stem + '-interactive/esp')
    if recovery or render_race:
        composition = json.loads(profile.read_text(encoding='utf-8'))
        startup = composition['startup']
        if recovery:
            for program in [startup['initial'], *startup['programs']]:
                if program.get('package') == 'cathedral-desktop':
                    probe_programs.desktop(program, 'notes-probes')
            startup['launches'][3]['entry'] = 'platform/services/storage/native-probes/main.omg'
            startup['launches'][3].pop('features', None)
        else:
            for program in startup['programs']:
                if program.get('package') == 'cathedral-notes':
                    probe_programs.notes(program, 'render-probes')
        profile = output / ('settings-recovery.json' if recovery else 'settings-render-race.json')
        profile.write_text(json.dumps(composition, indent=2), encoding='utf-8', newline='\n')
        build += ['--profile', str(profile), '--trace-storage']
        esp = harness.BUILD / (profile.stem + '-interactive/esp')
    subprocess.run(build, cwd=harness.REPO, check=True)
    shutil.copytree(esp, output / 'esp')
    image = output / 'guest.raw'
    shutil.copyfile(source, image)
    programs = harness.seeded_programs(profile, True)
    migration = harness.REPO / 'source/distribution/migrations/readable-labels.txt'
    database_image.prepare(image, programs, migration, True)
    qemu = harness.find_qemu()
    command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(output / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
    command += harness.firmware_args(qemu, output)
    command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
    command += disk_image.arguments(image)
    for boot in ((1,) if render_race else (1, 2) if recovery else (1, 2, 3)):
        capture.run(command, output, 180, subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
                    'Cathedral desktop: ready; choose a user',
                    lambda stream, folder, serial: exercise(stream, folder, serial, boot, recovery, render_race))
        for name in ('serial.log', 'display.png'):
            shutil.copyfile(output / name, output / f'boot-{boot}-{name}')
        before = image.read_bytes()
        database_image.prepare(image, programs, migration, True)
        assert image.read_bytes() == before, 'installation overwrote the saved arrangement'
    if render_race:
        print(f'PASS: two forced render invalidations, retained document and working input; artifacts: {output}')
        return
    print(f'PASS: cancel, saved/live layout, running apps, cold persistence; '
          f'{"lost save reply reconciled" if recovery else "independent user defaults"}; artifacts: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='one-user desktop fixture, opened only through copies')
    parser.add_argument('--profile', type=Path, help='desktop composition, including an Omega matrix profile')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--render-race', action='store_true', help='resize Notes during creation and bitmap publication')
    mode.add_argument('--recovery', action='store_true', help='lose one committed settings-save reply, then reconcile')
    args = parser.parse_args()
    run(args.image, args.recovery, args.render_race, args.profile)
