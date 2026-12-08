"""One long desktop session: enter, edit, save and tear down a nested subtree
repeatedly, watching that memory returns, saves stay exact and providers live.

Run through desktop_test.py --soak CYCLES [--nested-depth D]. Boot one runs
every cycle on a fresh lab; boot two reopens the saved tree cold and runs two
more. Serial-log parsing, resume bookkeeping, and soak report formatting are
implemented in pure Omega at `tools/boot-harness-rs/desktop-soak/build.omg`.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time

import elf_trim
from nested_desktop_test import Nested

# Serial markers that mean the session did not stay healthy on its own.
FAILURES = (
    'Cathedral desktop: storage replacement starting',
    'storage offline',
    'stalled storage cancelled',
    'matrix-service-exit',
    'STORAGE_TRACE collect-workspace-exhausted',
    'STORAGE_TRACE bulk-reply-refused',
)
# The provider must keep this much heap free at every report; closer than this
# and one copy or collection away from exhausting the allocator.
HEAP_HEADROOM = 32 * 1024
COLD_CYCLES = 2

_REPO = Path(__file__).resolve().parents[2]
_SOAK_BUILD = Path(__file__).resolve().parent / 'desktop-soak' / 'build.omg'


def _omega_env():
    env = os.environ.copy()
    if 'OMEGA_LIBRARY_ROOT' not in env:
        repo = Path(os.environ.get('OMEGA_REPO', _REPO.parent / 'Omega'))
        lib = repo / 'source' / 'library'
        if lib.is_dir():
            env['OMEGA_LIBRARY_ROOT'] = str(lib.resolve())
    return env


def _run_soak_tool(mount_dir, args):
    result = subprocess.run(
        [
            elf_trim._find_compiler(),
            'run',
            '--psi-work-budget',
            '100000000',
            '--run-directories-readonly',
            f'{Path(mount_dir).resolve()}::/in',
            str(_SOAK_BUILD),
            '--',
            *args,
        ],
        cwd=_REPO,
        env=_omega_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f'desktop-soak {args[0]} failed')
    lines = [line for line in result.stdout.splitlines() if line != 'Psi exit 0']
    return ('\n'.join(lines) + '\n') if lines else ''


def _analyze_file(path, offset=0):
    target = Path(path).resolve()
    raw = _run_soak_tool(target.parent, ['analyze', f'/in/{target.name}', str(int(offset))])
    return json.loads(raw)


def _analyze_text(log):
    with tempfile.TemporaryDirectory() as directory:
        sample = Path(directory) / 'delta.log'
        sample.write_text(log, encoding='utf-8')
        return _analyze_file(sample, 0)


def reclaimed(log):
    """Each matrix's account after it reclaimed a child: pages and frames still
    charged and launch slots free. The cycle's last sample is the root's teardown.
    The Rust host traces it in decimal; the Omega matrix reports it in hex."""
    return _analyze_text(log)['accounts']


def shell_accounts(log):
    """The shell's own account, sampled about once a second while it idles."""
    return _analyze_text(log)['shell']


def heap_reports(log):
    """The provider's reports: its allocator, and the private pages and frames
    the kernel charges it, which include reply pages their readers still hold."""
    return _analyze_text(log)['heaps']


def _resume_info(output):
    out_dir = Path(output).resolve()
    raw = _run_soak_tool(out_dir, ['resume', '/in/soak-boot-1.json'])
    return json.loads(raw)


def exercise(output, click, key, scan, width, height, reboot, cycles, pointer_stress=False, nested_depth=2, collection_pressure=False):
    n = Nested(click, key, scan, width, height, pointer_stress)
    serial = output / 'serial.log'
    path = output / f'soak-boot-{2 if reboot else 1}.json'
    progress_path = output / f'soak-progress-boot-{2 if reboot else 1}.json'
    records = []
    # The cold boot continues the fresh boot's numbering and expects its last save.
    if reboot:
        info = _resume_info(output)
        done, saved = info['cycles_before'], info['last_token']
        cycles = COLD_CYCLES
    else:
        done, saved = 0, ''
    for cycle in range(1, cycles + 1):
        offset = serial.stat().st_size
        started = time.monotonic()
        phases = {}
        edit_steps = {}

        def phase(name, action):
            begin = time.monotonic()
            def progress(status):
                progress_path.write_text(json.dumps(dict(
                    cycle=cycle, phase=name, status=status, phases=phases,
                    edit_steps=edit_steps), indent=2))
            progress('running')
            print(f'Soak cycle {cycle}: {name} started', flush=True)
            completed = False
            try:
                action()
                completed = True
            finally:
                phases[name] = round(time.monotonic() - begin, 2)
                progress('complete' if completed else 'failed')
                print(f'Soak cycle {cycle}: {name} {"complete" if completed else "failed"} after {phases[name]}s', flush=True)

        for depth in range(1, nested_depth + 1):
            phase(f'enter-{depth}', lambda depth=depth: n.enter(depth, cycle == 1 and not reboot))
        token = f'c{done + cycle}'

        def edit():
            # Separate starting/loading Notes from delivering keys and repainting;
            # one large edit duration cannot locate an intermittent idle wait.
            begin = time.monotonic()
            n.launch(nested_depth, 0)
            n.note(nested_depth, saved)
            edit_steps['launch'] = round(time.monotonic() - begin, 2)
            begin = time.monotonic()
            n.focus_note(nested_depth)
            for _ in saved:
                key('backspace')
            for ch in token:
                key(ch)
            n.note(nested_depth, token, True)
            edit_steps['input'] = round(time.monotonic() - begin, 2)

        def save():
            key('f1')
            n.note(nested_depth, token)

        def close_app():
            n.app_close(nested_depth)
            n.background(nested_depth)

        def teardown():
            n.task_close(0)
            n.background(0)

        phase('edit', edit)
        phase('save', save)
        saved = token
        phase('close-app', close_app)
        phase('teardown', teardown)
        elapsed = round(time.monotonic() - started, 2)
        parsed = _analyze_file(serial, offset)
        heaps = parsed['heaps']
        accounts = parsed['accounts']
        shell = parsed['shell']
        failures = parsed['failures']
        record = dict(cycle=cycle, token=token, seconds=elapsed, phases=phases, edit_steps=edit_steps,
                      windows=parsed['windows'],
                      heap_live_end=heaps[-1]['live'] if heaps else None,
                      heap_peak=max((h['peak'] for h in heaps), default=None),
                      heap_capacity=heaps[-1]['capacity'] if heaps else None,
                      provider_pages_low=min((h['pages'] for h in heaps), default=None),
                      provider_frames_low=min((h['frames'] for h in heaps), default=None),
                      shell_low=None if not shell else (min(a['private_pages'] for a in shell), min(a['reader_pages'] for a in shell), min(a['frames'] for a in shell), max(a['free_slots'] for a in shell)),
                      provider_requests=parsed['provider_requests'],
                      collection_passes=parsed['collection_passes'],
                      account=accounts[-1] if accounts else None,
                      accounts=accounts,
                      failures=failures)
        records.append(record)
        path.write_text(json.dumps(dict(nested_depth=nested_depth, reboot=reboot, cycles=records), indent=2))
        print(f"Soak cycle {cycle}: {elapsed}s; heap live {record['heap_live_end']} peak {record['heap_peak']} of {record['heap_capacity']}; "
              f"provider requests {record['provider_requests']}", flush=True)
        assert not failures, f'cycle {cycle} saw {failures}; logs: {output}'
        # Every cycle does the same work, so every matrix that reclaimed a child
        # (the nested desktop closing Notes, then the root tearing the Nested
        # subtree down) must report the same pages, frames and free slots as in
        # the first cycle, in the same order.
        assert accounts, f'cycle {cycle} recorded no reclamation sample; logs: {output}'
        assert record['accounts'] == records[0]['accounts'], f"cycle {cycle} kernel accounting drifted: {records[0]['accounts']} -> {record['accounts']}"
        # The provider's quiescent charge: its heap objects plus whatever reply
        # pages readers still held at its quietest report. A reply nobody
        # releases would raise this floor from one cycle to the next.
        assert (record['provider_pages_low'], record['provider_frames_low']) == (records[0]['provider_pages_low'], records[0]['provider_frames_low']), \
            f"cycle {cycle} provider custody drifted: pages {records[0]['provider_pages_low']} -> {record['provider_pages_low']}, frames {records[0]['provider_frames_low']} -> {record['provider_frames_low']}"
        # The owner's own account at its quietest in the cycle must not grow either.
        assert shell, f'cycle {cycle} recorded no shell account sample; logs: {output}'
        assert record['shell_low'] == records[0]['shell_low'], f"cycle {cycle} shell account drifted: {records[0]['shell_low']} -> {record['shell_low']}"
        assert all(h['failures'] == 0 for h in heaps), f'provider allocation failed in cycle {cycle}: {heaps}'
        assert all(h['capacity'] - h['peak'] >= HEAP_HEADROOM for h in heaps), f'provider heap headroom lost in cycle {cycle}: {heaps}'
        if collection_pressure:
            # The pressure build collects before every write inside a tiny
            # workspace, so every cycle must show passes that split windows.
            assert record['collection_passes'] and record['windows'] > 4, f'cycle {cycle} ran no windowed collection under pressure: {record}'
    # The outer realm never sees the inner note, however many cycles ran.
    n.launch(0, 0)
    n.note(0, '')
    n.app_close(0)
    n.background(0)
    print(f'PASS: {cycles} soak cycles through {nested_depth} nested desktops; last saved {saved!r}')


def cycles_before(output):
    """Cycles the fresh boot completed, so the cold boot continues their numbering."""
    return _resume_info(output)['cycles_before']


def last_token(output):
    """The text the fresh boot saved last, which the cold boot must find."""
    return _resume_info(output)['last_token']


def report(output):
    out_dir = Path(output).resolve()
    files = sorted(out_dir.glob('soak-boot-*.json'))
    if not files:
        return
    print(_run_soak_tool(out_dir, ['report', *(f'/in/{f.name}' for f in files)]), end='')
