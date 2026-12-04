"""Explicit Rust witnesses for mechanisms not implemented by standalone apps.

Only fixture setup calls these selectors. Normal builds never substitute a
Rust host for a selected Omega executable.
"""


def notes(program, feature):
    if program.get('package') != 'cathedral-notes':
        raise ValueError('Notes probe requires a Notes program entry')
    if feature not in {
        'render-demand-probe', 'capture-source-exit', 'capture-source-stall',
        'input-receiver-probe', 'input-producer-partial', 'input-producer-probe',
        'control-delay-probe', 'render-probes',
    }:
        raise ValueError(f'Unknown Rust Notes probe: {feature}')
    program['entry'] = 'distribution/applications/notes/main.rs'
    program.setdefault('features', []).append(feature)


def chooser(program, feature):
    if program.get('package') != 'cathedral-chooser':
        raise ValueError('Chooser probe requires a chooser program entry')
    if feature not in {'rust-probes', 'recovery-probes',
                       'launcher-startup-fault', 'picker-startup-fault'}:
        raise ValueError(f'Unknown Rust chooser probe: {feature}')
    program['entry'] = 'distribution/applications/chooser/main.rs'
    program.setdefault('features', []).append(feature)


def input_service(program, feature):
    if program.get('package') != 'cathedral-input-service':
        raise ValueError('Input probe requires an input service entry')
    if feature not in {'bootstrap-probes', 'display-wait-probe'}:
        raise ValueError(f'Unknown Rust input probe: {feature}')
    program['entry'] = 'platform/services/input/main.rs'
    features = program.setdefault('features', [])
    if 'absolute-pointer' not in features:
        features.append('absolute-pointer')
    if feature not in features:
        features.append(feature)
