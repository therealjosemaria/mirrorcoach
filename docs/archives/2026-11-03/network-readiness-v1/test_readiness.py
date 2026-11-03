from dataclasses import replace
import os
import unittest
from readiness import Controller, Identity, Observation, Readiness
from owned_dialog import close_owned

PATH = '/org/freedesktop/NetworkManager/ActiveConnection/1'
UUID = 'd0e9daf4-a2e7-4604-9a07-004a261a26a1'
ACTOR = Identity(1700777, 555, 1700660, UUID)


def observation(at=10, **changes):
    # SYNTHETIC positive TLS/request events, not observations of a real VPN.
    return replace(Observation(at, PATH, UUID, 1, 2, ACTOR, True, True, False,
                               True, 'synthetic-call-1', 1, ACTOR,
                               'synthetic-call-1', at), **changes)


class GateTests(unittest.TestCase):
    def setUp(self):
        self.closed, self.events = [], []
        self.gate = Readiness(PATH, UUID, 0)
        self.controller = Controller(self.gate, self.closed.append, self.events.append)

    def update(self, o):
        return self.controller.update(o, o.at)

    def test_trial10_replay_native_timeout_closes_and_notifies_once(self):
        # Short-lived noninteractive probe must never become ready.
        probe = replace(ACTOR, pid=1700761)
        self.assertEqual(self.update(observation(dialog=probe, interactive=False)).state,
                         'BLOCKED')
        self.assertEqual(self.update(observation(11)).state, 'READY')
        # Original monitor latched READY here despite native request failure.
        failed = observation(120.245, active_state=4, vpn_state=7,
                             secret_pending=False)
        self.assertEqual(self.update(failed).state, 'STOP')
        self.update(failed)
        self.assertEqual(self.closed, [ACTOR])
        self.assertEqual(sum(x['state'] == 'STOP' for x in self.events), 1)
        self.assertEqual(self.update(observation(121)).state, 'STOP')

    def test_tcp_established_cannot_substitute_for_tls_evidence(self):
        self.assertEqual(self.update(observation(tls_verified_io_at=None)).state,
                         'BLOCKED')

    def test_public_nm_state_cannot_substitute_for_pending_secret_call(self):
        self.assertEqual(self.update(observation(secret_pending=None)).state, 'BLOCKED')

    def test_closure_failure_notifies_without_leaking_exception(self):
        def fail(_):
            raise RuntimeError('private detail must not escape notification')
        self.controller.close_owned = fail
        with self.assertRaises(RuntimeError):
            self.update(observation(secret_pending=False))
        self.assertEqual(self.events[-1],
                         {'state': 'STOP', 'reason': 'owned_dialog_closure_failed'})

    def test_unknown_tls_after_ready_closes_instead_of_leaving_stale_form(self):
        self.update(observation())
        self.assertEqual(self.update(observation(11, tls_verified_io_at=None)).state, 'STOP')
        self.assertEqual(self.closed, [ACTOR])

    def test_push_error_revokes_ready_and_closes(self):
        self.update(observation())
        self.assertEqual(self.update(observation(11, tls_error=True)).state, 'STOP')
        self.assertEqual(self.closed, [ACTOR])

    def test_replacement_helper_needs_own_tls_evidence(self):
        self.update(observation())
        replacement = replace(ACTOR, pid=1700778, start_ticks=556)
        self.assertEqual(self.update(observation(11, dialog=replacement)).state, 'STOP')
        self.assertEqual(self.update(observation(12, dialog=replacement,
                                                tls_dialog=replacement)).state, 'STOP')

    def test_wrong_request_is_terminal(self):
        self.assertEqual(self.update(observation(active_path=PATH+'0')).state, 'STOP')
        self.assertEqual(self.closed, [ACTOR])

    def test_wrong_uuid_is_never_closed(self):
        self.assertEqual(self.update(observation(uuid='other',
                         dialog=replace(ACTOR, uuid='other'))).state, 'STOP')
        self.assertEqual(self.closed, [])

    def test_secret_generation_cannot_reopen_activation(self):
        self.update(observation())
        self.assertEqual(self.update(observation(11, secret_call='new')).state, 'STOP')

    def test_save_passwords_unknown_or_enabled_blocks(self):
        for value in (True, None):
            self.assertEqual(self.update(observation(save_passwords=value)).state, 'BLOCKED')

    def test_stale_or_future_tls_event_blocks(self):
        for value in (1, 11):
            self.assertEqual(self.update(observation(tls_verified_io_at=value)).state,
                             'BLOCKED')

    def test_native_query_failure_closes(self):
        self.assertEqual(self.update(observation(native_read_ok=False)).state, 'STOP')
        self.assertEqual(self.closed, [ACTOR])

    def test_missing_stream_heartbeat_closes_without_next_event(self):
        self.update(observation())
        self.assertEqual(self.controller.tick(13).state, 'STOP')
        self.assertEqual(self.closed, [ACTOR])

    def test_deadline_does_not_extend_to_gui_watchdog(self):
        self.update(observation(119))
        self.assertEqual(self.controller.tick(120).reason, 'native_request_deadline')

    def test_out_of_order_observation_is_terminal(self):
        self.update(observation(11))
        self.assertEqual(self.update(observation(10)).state, 'STOP')


class ClosureTests(unittest.TestCase):
    def test_pid_reuse_does_not_signal_successor(self):
        sent = []
        fd = os.open(os.devnull, os.O_RDONLY)
        result = close_owned(ACTOR, '/unused', pidfd_open=lambda *_: fd,
            inspect=lambda *_: replace(ACTOR, start_ticks=999),
            send_signal=lambda *args: sent.append(args))
        self.assertFalse(result)
        self.assertEqual(sent, [])

    def test_exact_owned_identity_signals_only_pidfd(self):
        sent = []
        fd = os.open(os.devnull, os.O_RDONLY)
        self.assertTrue(close_owned(ACTOR, '/unused', pidfd_open=lambda *_: fd,
            inspect=lambda *_: ACTOR, send_signal=lambda *args: sent.append(args)))
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0][0], fd)


if __name__ == '__main__':
    unittest.main()
