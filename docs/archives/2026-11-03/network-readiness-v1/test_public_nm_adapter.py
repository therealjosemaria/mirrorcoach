import subprocess
from types import SimpleNamespace
import unittest
from public_nm_adapter import sample
from readiness import Readiness

PATH = '/org/freedesktop/NetworkManager/ActiveConnection/123'


class AdapterTests(unittest.TestCase):
    def reader(self, values):
        self.calls = []
        def run(args, **kwargs):
            self.calls.append((args, kwargs))
            return SimpleNamespace(stdout=values[args[-1]])
        return run

    def test_need_auth_public_properties_never_imply_ready(self):
        o = sample(PATH, 'trial', run=self.reader(
            {'Uuid': 's "trial"', 'State': 'u 1', 'VpnState': 'u 2'}), clock=lambda: 5)
        self.assertIsNone(o.secret_pending)
        self.assertIsNone(o.tls_verified_io_at)
        self.assertEqual(Readiness(PATH, 'trial', 0).update(o, 5).state, 'BLOCKED')
        self.assertEqual([x[0][-1] for x in self.calls], ['Uuid', 'State', 'VpnState'])
        for args, kwargs in self.calls:
            self.assertEqual(args[2], 'get-property')
            self.assertNotIn('shell', kwargs)

    def test_native_failed_stops_gate(self):
        o = sample(PATH, 'trial', run=self.reader(
            {'Uuid': 's "trial"', 'State': 'u 4', 'VpnState': 'u 7'}), clock=lambda: 5)
        self.assertEqual(Readiness(PATH, 'trial', 0).update(o, 5).state, 'STOP')

    def test_replaced_uuid_stops_gate(self):
        o = sample(PATH, 'trial', run=self.reader(
            {'Uuid': 's "other"', 'State': 'u 1', 'VpnState': 'u 2'}), clock=lambda: 5)
        self.assertEqual(Readiness(PATH, 'trial', 0).update(o, 5).state, 'STOP')

    def test_unknown_object_or_timeout_fails_closed_without_raw_error(self):
        for error in (subprocess.TimeoutExpired('busctl', .5),
                      subprocess.CalledProcessError(1, 'busctl', stderr='private')):
            def run(*args, **kwargs):
                raise error
            o = sample(PATH, 'trial', run=run, clock=lambda: 5)
            self.assertFalse(o.native_read_ok)
            self.assertNotIn('private', repr(o))
            self.assertEqual(Readiness(PATH, 'trial', 0).update(o, 5).state, 'STOP')

    def test_malformed_metadata_fails_closed(self):
        o = sample(PATH, 'trial', run=self.reader({'Uuid': 'a{sv} unexpected'}), clock=lambda: 5)
        self.assertFalse(o.native_read_ok)

    def test_nonactivation_path_never_invokes_reader(self):
        with self.assertRaises(ValueError):
            sample('/org/freedesktop/NetworkManager/Settings/1', 'trial',
                   run=lambda *_: self.fail('must not execute'))


if __name__ == '__main__':
    unittest.main()
