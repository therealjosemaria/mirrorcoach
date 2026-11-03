"""Supported public NM metadata only; cannot positively attest auth/TLS readiness.

No GetSecrets, GetSettings, monitor/eavesdrop, agent registration, activation,
profile edits, client output or socket payload access. Import has no side effects.
"""
import re
import shlex
import subprocess
import time
from readiness import Observation

ACTIVE = 'org.freedesktop.NetworkManager.Connection.Active'
VPN = 'org.freedesktop.NetworkManager.VPN.Connection'


def sample(active_path, expected_uuid, *, run=subprocess.run, clock=time.monotonic):
    if not re.fullmatch(r'/org/freedesktop/NetworkManager/ActiveConnection/[0-9]+', active_path):
        raise ValueError('exact_native_activation_path_required')

    def scalar(interface, name, signature):
        args = ['busctl', '--system', 'get-property',
                'org.freedesktop.NetworkManager', active_path, interface, name]
        p = run(args, capture_output=True, text=True, timeout=0.5, check=True)
        fields = shlex.split(p.stdout)
        if len(fields) != 2 or fields[0] != signature:
            raise ValueError('unexpected_public_property_type')
        if signature == 'u':
            if not fields[1].isascii() or not fields[1].isdigit():
                raise ValueError('unexpected_public_property_value')
            return int(fields[1])
        return fields[1]

    try:
        uuid = scalar(ACTIVE, 'Uuid', 's')
        state = scalar(ACTIVE, 'State', 'u')
        vpn_state = scalar(VPN, 'VpnState', 'u')
        return Observation(clock(), active_path, uuid, state, vpn_state)
    except (OSError, ValueError, subprocess.SubprocessError):
        # Do not log raw stdout/stderr or exception contents. A missing object,
        # denied read or timed-out sample must revoke any prior readiness.
        return Observation(clock(), active_path, expected_uuid, 0, 0,
                           native_read_ok=False)
