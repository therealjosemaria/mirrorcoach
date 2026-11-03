"""Fail-closed VPN readiness controller; no activation or authentication API.

The caller must provide trusted, metadata-only observations from the native
request and the SAME TLS client. Public NM state and TCP ESTAB alone cannot
populate secret_pending or tls_verified_io_at. Missing evidence blocks READY.
Historical trial runners must not be reused as a live evidence adapter.
"""
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass(frozen=True)
class Identity:
    pid: int
    start_ticks: int
    parent_pid: int
    uuid: str


@dataclass(frozen=True)
class Observation:
    at: float                         # same monotonic clock as activation
    active_path: str
    uuid: str
    active_state: int                 # NM Active: 1=activating, 2=activated
    vpn_state: int                    # NM VPN: 2=need-auth, 5=activated
    dialog: Optional[Identity] = None
    interactive: bool = False         # actual -i helper, not discovery probe
    isolated: bool = False             # all three XDG paths + trusted parent
    save_passwords: Optional[bool] = None
    secret_pending: Optional[bool] = None
    secret_call: Optional[str] = None  # opaque local generation, never payload
    secret_started_at: Optional[float] = None
    tls_dialog: Optional[Identity] = None
    tls_secret_call: Optional[str] = None
    tls_verified_io_at: Optional[float] = None
    tls_error: bool = False
    native_read_ok: bool = True


@dataclass(frozen=True)
class Decision:
    state: str
    reason: str
    close: tuple = ()


class Readiness:
    """One activation only. A terminal result cannot reopen or retry itself."""
    def __init__(self, active_path, uuid, activation_at, *, evidence_ttl=2.0):
        if not active_path.startswith('/org/freedesktop/NetworkManager/ActiveConnection/'):
            raise ValueError('Pin the exact ActivateConnection result')
        self.path, self.uuid, self.started = active_path, uuid, activation_at
        self.ttl = evidence_ttl
        self.last_at = activation_at
        self.owned = set()
        self.current = None
        self.secret_call = None
        self.terminal = None
        self.was_ready = False

    def _stop(self, reason):
        self.terminal = Decision('STOP', reason, tuple(sorted(
            self.owned, key=lambda x: (x.pid, x.start_ticks))))
        return self.terminal

    def _blocked(self, reason):
        if self.was_ready:
            return self._stop('readiness_revoked_' + reason)
        return Decision('BLOCKED', reason)

    def update(self, o: Observation, now: float):
        if self.terminal:
            return self.terminal
        # Retain only verified identities for narrowly scoped closure, even
        # when the native request dies in this same observation.
        if (o.uuid == self.uuid and o.dialog and o.dialog.uuid == self.uuid
                and o.interactive and o.isolated):
            self.owned.add(o.dialog)
        if not (self.last_at <= o.at <= now and now - o.at <= self.ttl):
            return self._stop('stale_or_out_of_order_observation')
        self.last_at = o.at
        if not o.native_read_ok:
            return self._stop('native_request_unverifiable')
        if o.active_path != self.path or o.uuid != self.uuid:
            return self._stop('native_request_changed_or_missing')
        # Conservative upper bound from activation, never extend NM's 120s
        # GetSecrets timeout or assume a fresh request from an orphaned form.
        if now - self.started >= 120:
            return self._stop('native_request_deadline')
        if o.active_state == 2 and o.vpn_state == 5:
            self.terminal = Decision('CONNECTED', 'verify_route_and_transport_separately',
                                     tuple(self.owned))
            return self.terminal
        if o.active_state != 1 or o.vpn_state != 2:
            return self._stop('native_request_not_waiting_for_auth')
        if o.secret_pending is False:
            return self._stop('native_secret_request_ended')
        if o.tls_error:
            return self._stop('same_client_tls_error')
        if not (o.secret_pending is True and o.secret_call
                and o.secret_started_at is not None):
            return self._blocked('native_secret_request_evidence_missing')
        if not (self.started <= o.secret_started_at <= o.at):
            return self._stop('invalid_secret_request_timing')
        if self.secret_call is not None and self.secret_call != o.secret_call:
            return self._stop('secret_request_generation_changed')
        self.secret_call = o.secret_call
        if not (o.dialog and o.dialog in self.owned and o.interactive and o.isolated):
            return self._blocked('verified_interactive_dialog_missing')
        # A replacement helper must present fresh evidence for its own TLS
        # connection. Readiness is recomputed; it is never latched.
        self.current = o.dialog
        if o.save_passwords is not False:
            return self._blocked('no_save_setting_not_verified')
        if (o.tls_dialog != o.dialog or o.tls_secret_call != o.secret_call
                or o.tls_verified_io_at is None):
            return self._blocked('same_client_tls_evidence_missing')
        if not (o.secret_started_at <= o.tls_verified_io_at <= o.at
                and now - o.tls_verified_io_at <= self.ttl):
            return self._blocked('same_client_tls_evidence_stale')
        self.was_ready = True
        return Decision('READY', 'fresh_native_request_and_verified_client_io')

    def tick(self, now):
        """Must be called even if an evidence producer stalls or disconnects."""
        if self.terminal:
            return self.terminal
        if now - self.started >= 120:
            return self._stop('native_request_deadline')
        if now - self.last_at > self.ttl:
            return self._stop('evidence_stream_stalled')
        return Decision('BLOCKED', 'awaiting_fresh_observation')


class Controller:
    """Wire decisions to owner-only closer and metadata-only notification.

    No shell, profile, network, credential, timeout-extension or retry methods.
    Callbacks are injected; tests use fakes and never signal real processes.
    """
    def __init__(self, gate, close_owned: Callable, notify: Callable):
        self.gate, self.close_owned, self.notify = gate, close_owned, notify
        self.previous = None
        self.closed = set()

    def deliver(self, decision):
        if decision.state in ('STOP', 'CONNECTED'):
            for identity in decision.close:
                if identity not in self.closed:
                    try:
                        self.close_owned(identity)  # revalidate at action time
                    except Exception:
                        # No raw exception/client data in the notice. The
                        # caller's restoration watchdog remains independent.
                        self.notify({'state': 'STOP', 'reason': 'owned_dialog_closure_failed'})
                        raise
                    self.closed.add(identity)
        key = (decision.state, decision.reason)
        if key != self.previous:
            self.notify({'state': decision.state, 'reason': decision.reason})
            self.previous = key
        return decision

    def update(self, observation, now):
        return self.deliver(self.gate.update(observation, now))

    def tick(self, now):
        return self.deliver(self.gate.tick(now))
