"""Explicit Rust witnesses for mechanisms not implemented by standalone apps.

Only fixture setup calls these selectors. Normal builds never substitute a
Rust host for a selected Omega executable.
"""


NOTES_PROBES = {
    'render-demand-probe': 'render-demand',
    'capture-source-exit': 'capture-source-exit',
    'capture-source-stall': 'capture-source-stall',
    'input-receiver-probe': 'input-receiver',
    'input-producer-partial': 'input-producer-partial',
    'input-producer-probe': 'input-producer',
    'control-delay-probe': 'control-delay',
    'render-probes': 'render-gates',
    'startup-fault': 'startup-fault',
    'admitted-fault': 'admitted-fault',
    'management-probes': 'management',
}


def notes(program, feature):
    if program.get('package') != 'cathedral-notes':
        raise ValueError('Notes probe requires a Notes program entry')
    variant = NOTES_PROBES.get(feature)
    if variant is None:
        raise ValueError(f'Unknown Omega Notes probe: {feature}')
    program['entry'] = f'distribution/applications/notes/probes/{variant}/main.omg'
    program.pop('features', None)


def chooser(program, feature):
    if program.get('package') != 'cathedral-chooser':
        raise ValueError('Chooser probe requires a chooser program entry')
    variants = {
        'recovery-probes': 'recovery',
        'launcher-startup-fault': 'launcher-startup-fault',
        'picker-startup-fault': 'picker-startup-fault',
    }
    if feature not in variants:
        raise ValueError(f'Unknown Omega chooser probe: {feature}')
    program['entry'] = f'distribution/applications/chooser/probes/{variants[feature]}/main.omg'
    program.pop('features', None)


def input_service(program, feature):
    if program.get('package') != 'cathedral-input-service':
        raise ValueError('Input probe requires an input service entry')
    variants = {
        'bootstrap-probes': 'bootstrap',
        'display-wait-probe': 'display-wait',
    }
    if feature not in variants:
        raise ValueError(f'Unknown Omega input probe: {feature}')
    program['entry'] = f'platform/services/input/probes/{variants[feature]}/main.omg'
    program.pop('features', None)


def input_demo(program, variant):
    if program.get('package') != 'cathedral-input-demo':
        raise ValueError('Input participant probe requires an input-demo program entry')
    if variant not in {'cursor', 'hold', 'disconnect', 'pressure'}:
        raise ValueError(f'Unknown Omega input-demo probe: {variant}')
    program['entry'] = f'distribution/applications/input-demo/probes/{variant}/main.omg'
    program.pop('features', None)


def capture_demo(program, variant):
    if program.get('package') != 'cathedral-capture-demo':
        raise ValueError('Capture viewer probe requires a capture-demo program entry')
    if variant not in {'verify', 'recipient-exit', 'timeout'}:
        raise ValueError(f'Unknown Omega capture-demo probe: {variant}')
    program['entry'] = f'distribution/applications/capture-demo/probes/{variant}/main.omg'
    program.pop('features', None)


def split(program, variant):
    if program.get('package') != 'cathedral-split':
        raise ValueError('Split probe requires a Split program entry')
    if variant not in {'render-demand'}:
        raise ValueError(f'Unknown Omega split probe: {variant}')
    program['entry'] = f'distribution/applications/split/probes/{variant}/main.omg'
    program.pop('features', None)


def display_service(program, variant):
    if program.get('package') != 'cathedral-display-service':
        raise ValueError('Display probe requires a display service entry')
    if variant == 'bootstrap-probes':
        probe = 'bootstrap'
    elif variant == 'presentation-delay':
        probe = 'presentation-delay'
    else:
        raise ValueError(f'Unknown Omega display probe: {variant}')
    program['entry'] = f'platform/services/display/probes/{probe}/main.omg'
    program.pop('features', None)


def stock_matrix(program, *features):
    if program.get('package') != 'cathedral-stock-matrix':
        raise ValueError('Stock matrix probe requires a stock matrix program entry')
    allowed = {
        'desktop-host', 'bootstrap-probes', 'trace-storage', 'trace-input',
        'startup-fault', 'interaction-delay', 'construction-probe', 'handoff-probe',
        'funding-delay', 'loss-query-probe', 'recovery-delay', 'launch-delay',
        'binding-delay', 'binding-drop-reply', 'launch-bind-failure',
        'launch-place-failure', 'input-producer-probe', 'control-failure-probe',
        'selection-delay', 'scene-delay', 'scene-failure', 'scene-commit-hold',
    }
    for feature in features:
        if feature not in allowed:
            raise ValueError(f'Unknown Rust stock matrix probe: {feature}')
    program['entry'] = 'distribution/matrix/main.rs'
    selected = program.setdefault('features', [])
    if program.get('path') == 'Nested' and 'desktop-host' not in selected:
        selected.append('desktop-host')
    for feature in features:
        if feature not in selected:
            selected.append(feature)


def desktop(program, *requested):
    if program.get('package') != 'cathedral-desktop':
        raise ValueError('Desktop probe requires a desktop shell entry')
    allowed = {
        'bootstrap-display', 'bootstrap-input', 'bootstrap-root',
        'bootstrap-stall', 'bootstrap-malformed', 'bootstrap-bad-ready',
        'bootstrap-refusal', 'bootstrap-repeat',
        'display-wait-probe', 'login-recovery-probe', 'notes-probes',
        'launcher-stop-probe', 'launcher-revoke-probe',
        'launcher-read-revoke-probe', 'launcher-read-stop-probe',
        'launch-read-revoke-probe', 'launch-read-stop-probe',
        'launch-pending-loss-probe', 'launch-target-stop-probe',
        'selection-stop-probe', 'management-revoke-probe',
        'storage-startup-fault', 'storage-startup-stall',
        'storage-startup-bad-ready', 'storage-startup-bad-setup',
        'storage-startup-repeat', 'storage-live-probes',
        'storage-live-nested', 'storage-live-deep',
        'storage-live-postcommit', 'storage-live-repeat',
        'storage-live-readiness-stall',
    }
    if not requested or any(feature not in allowed for feature in requested):
        raise ValueError(f'Unknown Rust desktop probe: {requested}')
    program['entry'] = 'distribution/desktop/main.rs'
    features = program.setdefault('features', [])
    if 'shell' not in features:
        features.append('shell')
    for feature in requested:
        if feature not in features:
            features.append(feature)
