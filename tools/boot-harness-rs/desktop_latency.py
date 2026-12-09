"""The F5 desktop through the selected depth: launch and input/save completion.

Run through desktop_test.py --latency. Each boot uses the same workload; no
latency threshold depends on host load. Screenshots and QMP add measurement cost.
"""
import shutil
import capture


def exercise(stream, output, click, point, scan, width, height, reboot, timings, nested_depth=3):
    ppm = output / 'display.ppm'

    def check(*ops):
        return capture.check_ppm(ppm, ops)

    def key(code):
        # No artificial key dwell: observation still includes QMP and capture.
        capture.command(stream, 'input-send-event', {'events': [
            {'type': 'key', 'data': {'down': down, 'key': {'type': 'qcode', 'data': code}}}
            for down in (True, False)]})

    for depth in range(nested_depth+1):
        # Every nested user matrix has the same 8px inset and 80px taskbar.
        x = y = 8*depth
        w, h = width-16*depth, height-104*depth
        if depth:
            parent = depth-1
            top = y+(h-96)//2
            left = x+(w-(280 if reboot else 128))//2
            with timings.step(f'depth-{depth}-launch-picker'):
                click(8*parent+40+56*(3 if depth == 1 else 2), 8*parent+height-104*parent-48)
                label = 'USER 1' if reboot else 'NEW USER'
                lx = left + (28 if reboot else 16)
                scan(lambda _sw, _d, lx=lx, top=top, label=label: check(f'text:{lx},{top+76},ffffff,{label}'), 'nested picker')
            if not reboot:
                with timings.step(f'depth-{depth}-create-user'):
                    click(left+64, top+48)
                    left = x+(w-280)//2
                    scan(lambda _sw, _d, left=left, top=top: check(f'text:{left+28},{top+76},ffffff,USER 1'), 'nested user')
            with timings.step(f'depth-{depth}-enter-user'):
                click(left+64, top+48)
                scan(lambda _sw, _d, x=x, y=y, w=w, h=h: check(
                    f'px:{x+148},{y+h-48},c7a2ed',
                    f'text:{x+w-150},{y+h-32},ffffff,SETTINGS',
                ), 'nested taskbar')

        def note(value, dirty=False):
            status_hex = '9b7028' if dirty else '27664a'
            scan(lambda _sw, _d, status_hex=status_hex, value=value: check(
                f'px:{x+13},{y+18},{status_hex}',
                f'text:{x+18},{y+28},ffffff,{value} ',
            ), f'depth {depth} note {value!r}, dirty={dirty}')

        with timings.step(f'depth-{depth}-launch-notes'):
            click(x+40, y+h-48)
            note('xyz' if reboot else '')
        click(x+13, y+120)
        for offset in (240, 280):
            px, py = x+offset, y+160
            with timings.step(f'depth-{depth}-pointer-{offset}'):
                # One absolute position, or the paced relative steps there under PS/2.
                point(px, py)
                scan(lambda _sw, _d, px=px, py=py: check(f'px:{px},{py},ffffff'), 'root pointer tip')
        # Reproduce the same edits after a cold reopen, including a durable save.
        if reboot:
            value = 'xyz'
            for _ in range(3):
                key('backspace')
                value = value[:-1]
                note(value, True)
        value = ''
        for char in ('uvw' if reboot else 'xyz'):
            with timings.step(f'depth-{depth}-type-{char}'):
                key(char)
                value += char
                note(value, True)
        with timings.step(f'depth-{depth}-save'):
            key('f1')
            note(value)
        shutil.copyfile(output/'display.png', output/f'boot-{2 if reboot else 1}-depth-{depth}.png')
        with timings.step(f'depth-{depth}-close-notes'):
            click(x+w-22, y+18)
            close_x = x+249+(56 if depth == 0 else 0)
            scan(lambda _sw, _d, x=x, y=y, h=h, close_x=close_x: check(
                f'px:{x+13},{y+18},101827',
                f'px:{close_x},{y+h-60},101827',
            ), 'closed and collected Notes')
