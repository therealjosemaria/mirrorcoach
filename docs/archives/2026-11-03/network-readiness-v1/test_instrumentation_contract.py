import unittest
from instrumentation_contract import Event, Evidence, Kind as K, Role as R


class ContractTests(unittest.TestCase):
    def emit(self, evidence, role, kind, seq, at, generation=1, peer=None):
        evidence.accept(Event(role, kind, seq, at, 77, generation),
                        authenticated_role=peer or role, now_ns=at)

    def positive(self):
        e = Evidence(77)
        self.emit(e, R.NATIVE, K.REQUEST_PENDING, 1, 1)
        self.emit(e, R.TLS_CLIENT, K.TLS_OPEN, 1, 2)
        self.emit(e, R.TLS_CLIENT, K.TLS_NORMAL_TRUST_PASSED, 2, 3)
        self.emit(e, R.TLS_CLIENT, K.TLS_IO_SUCCEEDED, 3, 4)
        return e

    def test_complete_synthetic_sequence_is_sufficient(self):
        self.assertTrue(self.positive().sufficient(4))

    def test_native_end_stops_even_if_tls_client_still_lives(self):
        e = self.positive()
        self.emit(e, R.NATIVE, K.REQUEST_ENDED, 2, 5)
        self.emit(e, R.TLS_CLIENT, K.TLS_IO_SUCCEEDED, 4, 6)
        self.assertFalse(e.sufficient(6))

    def test_tls_error_or_close_cannot_be_overwritten_by_success(self):
        e = self.positive()
        self.emit(e, R.TLS_CLIENT, K.TLS_ENDED, 4, 5)
        self.emit(e, R.TLS_CLIENT, K.TLS_IO_SUCCEEDED, 5, 6)
        self.assertFalse(e.sufficient(6))

    def test_certificate_only_is_insufficient(self):
        e = Evidence(77)
        self.emit(e, R.NATIVE, K.REQUEST_PENDING, 1, 1)
        self.emit(e, R.TLS_CLIENT, K.TLS_OPEN, 1, 2)
        self.emit(e, R.TLS_CLIENT, K.TLS_NORMAL_TRUST_PASSED, 2, 3)
        self.assertFalse(e.sufficient(3))

    def test_io_without_normal_trust_is_rejected(self):
        e = Evidence(77)
        self.emit(e, R.TLS_CLIENT, K.TLS_OPEN, 1, 1)
        self.emit(e, R.TLS_CLIENT, K.TLS_IO_SUCCEEDED, 2, 2)
        self.assertTrue(e.stopped)

    def test_stale_pending_heartbeat_blocks(self):
        self.assertFalse(self.positive().sufficient(3_000_000_000))

    def test_peer_cannot_impersonate_other_role(self):
        e = Evidence(77)
        self.emit(e, R.NATIVE, K.REQUEST_PENDING, 1, 1, peer=R.TLS_CLIENT)
        self.assertTrue(e.stopped)

    def test_new_tls_generation_discards_previous_trust_and_io(self):
        e = self.positive()
        self.emit(e, R.TLS_CLIENT, K.TLS_OPEN, 4, 5, generation=2)
        self.assertFalse(e.sufficient(5))

    def test_replay_stops(self):
        e = self.positive()
        self.emit(e, R.TLS_CLIENT, K.TLS_IO_SUCCEEDED, 3, 5)
        self.assertTrue(e.stopped)

    def test_text_or_extra_secret_fields_are_unrepresentable(self):
        with self.assertRaises(ValueError):
            Event(R.NATIVE, K.REQUEST_PENDING, 1, 1, 'password')
        with self.assertRaises(TypeError):
            Event(R.NATIVE, K.REQUEST_PENDING, 1, 1, 77, cookie='secret')


if __name__ == '__main__':
    unittest.main()
