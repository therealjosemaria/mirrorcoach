"""Verify that reachability is checked through the same private worker as voice."""

from http.server import HTTPServer
import threading
import unittest

from mac_worker import MacClient, WorkerHandler


class MacHealthTests(unittest.TestCase):
    def test_worker_must_respond_and_authenticate(self):
        try:
            server = HTTPServer(("127.0.0.1", 0), WorkerHandler)
        except PermissionError:
            self.skipTest("Loopback listeners are unavailable in this shell")
        with server:
            server.token = "worker-only-token"
            server.work = lambda action, args: {"ready": action == "/health" and args == {}}
            task = threading.Thread(target=server.serve_forever, daemon=True)
            task.start()
            available = MacClient(server.server_port, server.token)
            try:
                self.assertTrue(available.available())
                self.assertFalse(MacClient(server.server_port, "wrong-token").available())
            finally:
                server.shutdown()
                task.join(2)
        self.assertFalse(available.available())
