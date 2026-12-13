import base64
import importlib.util
import json
import os
import tempfile
import unittest

SOURCE = os.path.join(os.path.dirname(__file__), "bridge.py")
spec = importlib.util.spec_from_file_location("pushbridge_under_test", SOURCE)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class SyncHardeningTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        bridge.ROOT = self.tmp.name
        bridge.JOURNAL = os.path.join(self.tmp.name, "journal.json")
        bridge.OUTBOX = os.path.join(self.tmp.name, "outbox")
        bridge.sync_lock = __import__("threading").Lock()
        self.command = {"id": "test-sync-1", "sequence": 7, "status": "ready"}
        self.remote_result = None
        self.fail_result_upload = False

        def getfile(path, ref):
            if path == bridge.CMD:
                return json.dumps(self.command), "command-sha"
            if path == bridge.RESULT and self.remote_result is not None:
                return json.dumps(self.remote_result), "result-sha"
            raise RuntimeError("HTTP 404")

        def putfile(path, content, message):
            if self.fail_result_upload:
                raise RuntimeError("simulated network outage")
            self.remote_result = json.loads(content)
            return {}

        def api(method, path, data):
            if path.endswith("/" + bridge.CMD):
                self.command = json.loads(base64.b64decode(data["content"]))
            return {}

        bridge.getfile = getfile
        bridge.putfile = putfile
        bridge.api = api
        bridge.log = lambda message: None
        bridge.writej(bridge.JOURNAL, {"last_sequence": 6, "items": [],
                                      "active": {"id": "test-sync-1", "sequence": 7,
                                                 "status": "running", "started_at": "start"}})

    def tearDown(self):
        self.tmp.cleanup()

    def result(self, status="completed"):
        return {"version": 1, "id": "test-sync-1", "sequence": 7, "status": status,
                "started_at": "start", "finished_at": "finish", "exit_code": 0,
                "stdout": "ok", "stderr": "", "error": None}

    def test_outbox_persists_until_remote_result_and_command_are_synced(self):
        result = self.result()
        bridge.persist_outbox(result)
        bridge.finalize_local_result(result)
        bridge.sync_pending_once()
        self.assertEqual(self.remote_result["id"], "test-sync-1")
        self.assertEqual(self.command["status"], "completed")
        self.assertEqual(bridge.pending_sync_ids(), [])
        journal = bridge.journal()
        self.assertIsNone(journal["active"])
        self.assertEqual(journal["items"][-1]["sync_status"], "synced")

    def test_network_failure_keeps_outbox_and_blocks_loss(self):
        result = self.result()
        bridge.persist_outbox(result)
        bridge.finalize_local_result(result)
        self.fail_result_upload = True
        bridge.sync_pending_once()
        self.assertEqual(bridge.pending_sync_ids(), ["test-sync-1"])
        self.fail_result_upload = False
        bridge.sync_pending_once()
        self.assertEqual(bridge.pending_sync_ids(), [])
        self.assertEqual(self.command["status"], "completed")

    def test_restart_recovery_persists_interrupted_result(self):
        bridge.recover_active()
        journal = bridge.journal()
        self.assertIsNone(journal["active"])
        self.assertEqual(journal["items"][-1]["status"], "interrupted")
        self.assertEqual(bridge.pending_sync_ids(), ["test-sync-1"])
        saved = bridge.readj(bridge.outbox_path("test-sync-1"), {})
        self.assertEqual(saved["exit_code"], 125)

    def test_outbox_replay_repairs_journal_if_process_died_between_writes(self):
        result = self.result()
        bridge.persist_outbox(result)
        # Simulate crash before finalize_local_result: active journal remains.
        bridge.sync_pending_once()
        journal = bridge.journal()
        self.assertIsNone(journal["active"])
        self.assertEqual(journal["items"][-1]["sync_status"], "synced")
        self.assertEqual(bridge.pending_sync_ids(), [])

    def test_running_status_is_published_before_terminal_status(self):
        bridge.set_remote_command_status("test-sync-1", "running", "start")
        self.assertEqual(self.command["status"], "running")
        result = self.result("completed")
        bridge.persist_outbox(result)
        bridge.finalize_local_result(result)
        bridge.sync_pending_once()
        self.assertEqual(self.command["status"], "completed")


if __name__ == "__main__":
    unittest.main()
