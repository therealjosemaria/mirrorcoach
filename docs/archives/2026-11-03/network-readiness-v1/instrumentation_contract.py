"""Offline typed-event contract for a PROPOSED custom diagnostic build.

No IPC, client loading, D-Bus access or hooks are installed by this module.
Authentication strings, buffers, hashes, headers and URLs have no event fields.
The trusted receiver must authenticate producer identity independently; a valid
event structure is NOT proof of its origin. Tests use synthetic events only.
"""
from dataclasses import dataclass
from enum import IntEnum
from typing import Optional


class Role(IntEnum):
    NATIVE = 1
    TLS_CLIENT = 2


class Kind(IntEnum):
    REQUEST_PENDING = 1
    REQUEST_ENDED = 2
    TLS_OPEN = 3
    TLS_NORMAL_TRUST_PASSED = 4
    TLS_IO_SUCCEEDED = 5
    TLS_ENDED = 6


@dataclass(frozen=True)
class Event:
    role: Role
    kind: Kind
    sequence: int
    monotonic_ns: int
    request_id: int
    tls_generation: int = 0

    def __post_init__(self):
        if not isinstance(self.role, Role) or not isinstance(self.kind, Kind):
            raise ValueError('typed_enum_required')
        for n in (self.sequence, self.monotonic_ns, self.request_id, self.tls_generation):
            if type(n) is not int or n < 0 or n >= 2**63:
                raise ValueError('bounded_integer_metadata_only')
        native = self.kind in (Kind.REQUEST_PENDING, Kind.REQUEST_ENDED)
        if native != (self.role == Role.NATIVE):
            raise ValueError('event_role_mismatch')


class Evidence:
    """One request/generation. Terminal observations cannot be resurrected."""
    def __init__(self, request_id, *, freshness_ns=2_000_000_000):
        self.request_id = request_id
        self.freshness_ns = freshness_ns
        self.sequence = {Role.NATIVE: -1, Role.TLS_CLIENT: -1}
        self.last_time = {Role.NATIVE: -1, Role.TLS_CLIENT: -1}
        self.pending_at: Optional[int] = None
        self.generation = None
        self.trust_passed = False
        self.io_at: Optional[int] = None
        self.stopped = False

    def accept(self, e: Event, *, authenticated_role: Role, now_ns: int):
        if self.stopped:
            return
        if (authenticated_role != e.role or e.request_id != self.request_id
                or e.sequence <= self.sequence[e.role]
                or e.monotonic_ns < self.last_time[e.role]
                or not 0 <= now_ns - e.monotonic_ns <= self.freshness_ns):
            self.stopped = True
            return
        self.sequence[e.role] = e.sequence
        self.last_time[e.role] = e.monotonic_ns
        if e.kind == Kind.REQUEST_PENDING:
            self.pending_at = e.monotonic_ns
        elif e.kind in (Kind.REQUEST_ENDED, Kind.TLS_ENDED):
            self.stopped = True
        elif e.kind == Kind.TLS_OPEN:
            if self.generation is not None and e.tls_generation <= self.generation:
                self.stopped = True
                return
            self.generation = e.tls_generation
            self.trust_passed = False
            self.io_at = None
        elif e.tls_generation != self.generation:
            self.stopped = True
        elif e.kind == Kind.TLS_NORMAL_TRUST_PASSED:
            self.trust_passed = True
        elif e.kind == Kind.TLS_IO_SUCCEEDED:
            if not self.trust_passed:
                self.stopped = True
            else:
                self.io_at = e.monotonic_ns

    def sufficient(self, now_ns):
        return (not self.stopped and self.pending_at is not None
                and self.io_at is not None and self.trust_passed
                and 0 <= now_ns - self.pending_at <= self.freshness_ns
                and 0 <= now_ns - self.io_at <= self.freshness_ns)
