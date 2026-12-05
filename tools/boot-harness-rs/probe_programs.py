"""Explicit pure-Omega probe variants for mechanisms not implemented by shipping apps.

Only fixture setup calls these selectors. Every selector routes to a standalone
Omega probe ELF under source/, leaving default shipping binaries probe-free.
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
    omega_variants = {
        frozenset({'bootstrap-probes'}): 'bootstrap',
        frozenset({'startup-fault'}): 'startup-fault',
        frozenset({'input-producer-probe'}): 'input-producer',
        frozenset({'control-failure-probe'}): 'control-failure',
        frozenset({'recovery-delay'}): 'recovery-delay',
        frozenset({'launch-delay'}): 'launch-delay',
        frozenset({'launch-delay', 'launch-bind-failure'}): 'launch-bind-failure',
        frozenset({'launch-delay', 'launch-place-failure'}): 'launch-place-failure',
        frozenset({'binding-delay'}): 'binding-delay',
        frozenset({'binding-delay', 'binding-drop-reply'}): 'binding-timeout',
        frozenset({'scene-delay'}): 'scene-delay',
        frozenset({'scene-delay', 'scene-failure'}): 'scene-failure',
        frozenset({'scene-delay', 'scene-commit-hold'}): 'scene-commit-hold',
        frozenset({'selection-delay'}): 'selection-delay',
        frozenset({'selection-delay', 'scene-failure'}): 'selection-failure',
        frozenset({'selection-delay', 'scene-commit-hold'}): 'selection-commit-hold',
        frozenset({'interaction-delay'}): 'interaction-delay',
        frozenset({'interaction-delay', 'loss-query-probe'}): 'loss-query',
        frozenset({'interaction-delay', 'funding-delay'}): 'funding-delay',
        frozenset({'interaction-delay', 'construction-probe'}): 'construction',
        frozenset({'interaction-delay', 'handoff-probe'}): 'handoff',
        frozenset({'interaction-delay', 'construction-probe', 'handoff-probe'}): 'handoff',
    }
    if features == ('trace-storage',):
        program['entry'] = 'distribution/matrix/probes/trace-storage/main.omg'
        program.pop('features', None)
        return
    key = frozenset(f for f in features if f not in ('trace-storage', 'trace-input', 'desktop-host'))
    if not key:
        program['entry'] = 'distribution/matrix/native/main.omg'
        program.pop('features', None)
        return
    if key not in omega_variants:
        raise ValueError(f'Unknown stock matrix probe: {features}')
    program['entry'] = f'distribution/matrix/probes/{omega_variants[key]}/main.omg'
    program.pop('features', None)


_DESKTOP_VARIANTS = {
    **{
        frozenset(
            [f'bootstrap-{stage}']
            + ([] if mode == 'death' else [f'bootstrap-{mode}'])
            + (['bootstrap-repeat'] if repeat else [])
        ): f'bootstrap-{stage}-{mode}-{"repeat" if repeat else "once"}'
        for stage in ('display', 'input', 'root')
        for mode in ('death', 'stall', 'malformed', 'refusal', 'bad-ready')
        for repeat in (False, True)
    },
    frozenset(('storage-startup-fault',)): 'storage-startup-fault',
    frozenset(('storage-startup-stall',)): 'storage-startup-stall',
    frozenset(('storage-startup-bad-ready',)): 'storage-startup-bad-ready',
    frozenset(('storage-startup-bad-setup',)): 'storage-startup-bad-setup',
    frozenset(('storage-startup-fault', 'storage-startup-repeat')): 'storage-startup-fault-repeat',
    frozenset(('storage-live-probes',)): 'storage-live-precommit',
    frozenset(('storage-live-postcommit',)): 'storage-live-postcommit',
    frozenset(('storage-live-repeat',)): 'storage-live-repeat',
    frozenset(('storage-live-readiness-stall',)): 'storage-live-readiness-stall',
    frozenset(('storage-live-nested',)): 'storage-live-nested',
    frozenset(('storage-live-deep',)): 'storage-live-deep',
    frozenset(('notes-probes',)): 'notes-probes',
    frozenset(('login-recovery-probe',)): 'login-recovery',
    frozenset(('display-wait-probe',)): 'display-wait',
    frozenset(('launcher-stop-probe',)): 'launcher-stop',
    frozenset(('launcher-revoke-probe',)): 'launcher-revoke',
    frozenset(('management-revoke-probe',)): 'management-revoke',
    frozenset(('launcher-read-stop-probe',)): 'launcher-read-stop',
    frozenset(('launcher-read-revoke-probe',)): 'launcher-read-revoke',
    frozenset(('launch-read-stop-probe',)): 'launch-read-stop',
    frozenset(('launch-read-revoke-probe',)): 'launch-read-revoke',
    frozenset(('launch-read-stop-probe', 'launch-pending-loss-probe')): 'launch-read-stop-loss',
    frozenset(('launch-read-revoke-probe', 'launch-pending-loss-probe')): 'launch-read-revoke-loss',
    frozenset(('launch-target-stop-probe', 'launch-pending-loss-probe')): 'launch-target-stop-loss',
    frozenset(('selection-stop-probe', 'launch-pending-loss-probe')): 'selection-stop-loss',
}


def desktop(program, *requested):
    if program.get('package') != 'cathedral-desktop':
        raise ValueError('Desktop probe requires a desktop shell entry')
    variant = _DESKTOP_VARIANTS.get(frozenset(requested)) if requested else None
    if variant is None:
        raise ValueError(f'Unknown Omega desktop probe: {requested}')
    program['entry'] = f'distribution/desktop/shell/probes/{variant}/main.omg'
    program.pop('features', None)
