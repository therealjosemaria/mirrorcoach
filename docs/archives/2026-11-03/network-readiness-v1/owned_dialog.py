"""Linux-only narrow dialog closer. Importing this module has no side effects."""
import os
from pathlib import Path
import signal
from readiness import Identity


def inspect_identity(pid, runtime, *, proc=Path('/proc')):
    """Read identity/isolation metadata only; never read client I/O or memory."""
    p = proc / str(pid)
    if p.stat().st_uid != 1000:
        return None
    if Path(os.readlink(p / 'exe')).name != 'nm-openconnect-auth-dialog':
        return None
    args = (p / 'cmdline').read_bytes().split(b'\0')
    if b'-i' not in args or b'--external-ui-mode' in args or b'-u' not in args:
        return None
    uuid = args[args.index(b'-u') + 1].decode('ascii')
    # Environment is inspected only for exact XDG paths, never printed/saved.
    environment = dict(x.split(b'=', 1) for x in
                       (p / 'environ').read_bytes().split(b'\0') if b'=' in x)
    for field in ('DATA', 'CACHE', 'CONFIG'):
        if environment.get(('XDG_' + field + '_HOME').encode()) != str(
                Path(runtime) / field.lower()).encode():
            return None
    # comm may contain spaces/parentheses; fields after the final ')' start at3.
    fields = (p / 'stat').read_text().rsplit(')', 1)[1].split()
    return Identity(pid, int(fields[19]), int(fields[1]), uuid)


def close_owned(expected, runtime, *, inspect=inspect_identity,
                pidfd_open=None, send_signal=None):
    """Never signal a PID reused since observation; never kill a process group.

    Open a pidfd FIRST, then validate the current identity. If the original
    process exits after validation, pidfd signaling cannot target its successor.
    """
    pidfd_open = pidfd_open or getattr(os, 'pidfd_open', None)
    send_signal = send_signal or getattr(signal, 'pidfd_send_signal', None)
    if pidfd_open is None or send_signal is None:
        raise RuntimeError('safe_pidfd_closure_unavailable')
    try:
        fd = pidfd_open(expected.pid, 0)
    except ProcessLookupError:
        return False
    try:
        try:
            actual = inspect(expected.pid, runtime)
        except (FileNotFoundError, ProcessLookupError):
            return False
        if actual != expected:
            return False
        try:
            send_signal(fd, signal.SIGTERM, None, 0)
        except ProcessLookupError:
            return False
        return True
    finally:
        os.close(fd)
