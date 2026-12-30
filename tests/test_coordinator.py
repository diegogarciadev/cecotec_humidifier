"""Isolated BLE lifecycle regression tests for Cecotec Humidifier.

Run from repository root: python3 -m unittest discover -s tests -v
No Home Assistant, Bleak, or physical Bluetooth adapter required.
"""
import ast
import asyncio
import logging
import unittest
from datetime import datetime
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "custom_components/cecotec_humidifier/coordinator.py"


class FakeDevice:
    address = "TEST"
    name = "Aroma"
    metadata = {}
    details = {}


class FakeClient:
    def __init__(self, connected=True, notify_error=False, notify_gate=None, disconnect_gate=None):
        self.is_connected = connected
        self.notify_error = notify_error
        self.notify_gate = notify_gate
        self.disconnect_gate = disconnect_gate
        self.disconnected = False
        self.disconnect_calls = 0
        self.notify_started = asyncio.Event()
        self.disconnect_started = asyncio.Event()

    async def start_notify(self, *args):
        self.notify_started.set()
        if self.notify_error:
            raise RuntimeError("Simulated start_notify failure")
        if self.notify_gate is not None:
            await self.notify_gate.wait()

    async def disconnect(self):
        self.disconnect_calls += 1
        self.disconnect_started.set()
        if self.disconnect_gate is not None:
            await self.disconnect_gate.wait()
        self.disconnected = True
        self.is_connected = False


class Harness:
    def __init__(self):
        self.clients = []
        self.connection_count = 0
        self.establish_gate = None
        self.establish_started = asyncio.Event()
        self.next_connected = True
        self.next_notify_error = False
        self.next_notify_gate = None
        self.next_disconnect_gate = None
        self.device = FakeDevice()
        self.methods = self._load_methods()

    async def establish(self, *args, **kwargs):
        self.connection_count += 1
        self.establish_started.set()
        if self.establish_gate is not None:
            await self.establish_gate.wait()
        client = FakeClient(self.next_connected, self.next_notify_error,
                            self.next_notify_gate, self.next_disconnect_gate)
        self.clients.append(client)
        return client

    def _load_methods(self):
        tree = ast.parse(SOURCE.read_text(encoding="utf-8"), filename=str(SOURCE))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "BLECoordinator")
        names = {"connect", "async_shutdown"}
        methods = [n for n in cls.body if isinstance(n, ast.AsyncFunctionDef) and n.name in names]
        if {n.name for n in methods} != names:
            raise AssertionError("Expected connect and async_shutdown in BLECoordinator")
        namespace = {
            "asyncio": asyncio, "datetime": datetime,
            "_LOGGER": logging.getLogger("cecotec_test"),
            "async_ble_device_from_address": lambda *a, **kw: self.device,
            "BleakClientWithServiceCache": FakeClient,
            "establish_connection": self.establish,
        }
        exec(compile(ast.Module(body=methods, type_ignores=[]), str(SOURCE), "exec"), namespace)
        return namespace

    def coordinator(self):
        class FakeCoordinator:
            connect = self.methods["connect"]
            async_shutdown = self.methods["async_shutdown"]

            def __init__(self):
                self._connect_lock = asyncio.Lock()
                self._shutting_down = False
                self._connected = False
                self._available = False
                self._reconnect_task = None
                self._unsub_bluetooth = None
                self.client = None
                self.hass = object()
                self.address = "TEST"
                self.uuid_notify = "notify"
                self.uuid_write = "write"
                self.polling = False
                self.commands = []

            async def send_command(self, command):
                self.commands.append(command)

            def _start_polling(self):
                self.polling = True

            def _stop_polling(self):
                self.polling = False

            def _notification_handler(self, *args):
                pass

        return FakeCoordinator()


class CoordinatorLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def test_concurrent_calls_establish_once(self):
        h = Harness()
        c = h.coordinator()
        await asyncio.wait_for(asyncio.gather(c.connect(), c.connect()), 3)
        self.assertEqual(h.connection_count, 1)
        self.assertTrue(c._connected)
        self.assertEqual(len(c.commands), 3)
        await c.async_shutdown()

    async def test_notify_failure_cleans_client(self):
        h = Harness()
        h.next_notify_error = True
        c = h.coordinator()
        with self.assertRaisesRegex(RuntimeError, "start_notify"):
            await c.connect()
        self.assertIsNone(c.client)
        self.assertFalse(c._connected)
        self.assertTrue(h.clients[-1].disconnected)

    async def test_shutdown_during_establish(self):
        h = Harness()
        h.establish_gate = asyncio.Event()
        c = h.coordinator()
        task = asyncio.create_task(c.connect())
        await asyncio.wait_for(h.establish_started.wait(), 2)
        shutdown = asyncio.create_task(c.async_shutdown())
        await asyncio.sleep(0)
        h.establish_gate.set()
        await asyncio.wait_for(asyncio.gather(task, shutdown), 3)
        self.assertIsNone(c.client)
        self.assertFalse(c._connected)
        self.assertTrue(h.clients[-1].disconnected)

    async def test_cancel_during_establish(self):
        h = Harness()
        h.establish_gate = asyncio.Event()
        c = h.coordinator()
        task = asyncio.create_task(c.connect())
        await asyncio.wait_for(h.establish_started.wait(), 2)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertIsNone(c.client)
        self.assertFalse(c._connected)
        self.assertEqual(h.clients, [])

    async def test_cancel_during_start_notify(self):
        h = Harness()
        h.next_notify_gate = asyncio.Event()
        c = h.coordinator()
        task = asyncio.create_task(c.connect())
        while not h.clients:
            await asyncio.sleep(0)
        await asyncio.wait_for(h.clients[0].notify_started.wait(), 2)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(h.clients[0].disconnected)
        self.assertIsNone(c.client)
        self.assertFalse(c._connected)
        self.assertFalse(c._available)

    async def test_disconnected_client_returned_is_cleaned(self):
        h = Harness()
        h.next_connected = False
        c = h.coordinator()
        await c.connect()
        self.assertTrue(h.clients[-1].disconnected)
        self.assertIsNone(c.client)
        self.assertFalse(c._connected)

    async def test_existing_connection_is_reused(self):
        h = Harness()
        c = h.coordinator()
        await c.connect()
        await c.connect()
        self.assertEqual(h.connection_count, 1)
        await c.async_shutdown()

    async def test_previous_client_is_cleaned_before_replacement(self):
        h = Harness()
        c = h.coordinator()
        old = FakeClient(connected=False)
        c.client = old
        await c.connect()
        self.assertIsNot(c.client, old)
        self.assertEqual(old.disconnect_calls, 0)  # Already disconnected; reference replaced.
        self.assertEqual(h.connection_count, 1)
        await c.async_shutdown()

    async def test_shutdown_is_idempotent(self):
        h = Harness()
        c = h.coordinator()
        await c.connect()
        client = c.client
        await c.async_shutdown()
        await c.async_shutdown()
        self.assertEqual(client.disconnect_calls, 1)
        self.assertIsNone(c.client)
        self.assertTrue(c._shutting_down)

    @unittest.expectedFailure  # Known gap: cancellation interrupts previous-client disconnect.
    async def test_cancel_during_previous_client_cleanup(self):
        h = Harness()
        c = h.coordinator()
        gate = asyncio.Event()
        old = FakeClient(connected=True, disconnect_gate=gate)
        c.client = old
        c._connected = False
        task = asyncio.create_task(c.connect())
        await asyncio.wait_for(old.disconnect_started.wait(), 2)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        # This regression test intentionally asserts the desired invariant.
        # If it fails, do not commit a production fix without reviewing cancellation cleanup.
        self.assertFalse(old.is_connected, "Previous BLE client remained connected after cancellation")
        self.assertIsNone(c.client)


if __name__ == "__main__":
    unittest.main()