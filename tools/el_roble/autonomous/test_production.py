import json
import sqlite3
import tempfile
from pathlib import Path
from unittest import TestCase, mock
import production as p


class Queue(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = sqlite3.connect(self.root / "work.sqlite")
        self.addCleanup(self.db.close)
        self.calls = []
        self.jobs = {i: (order, deps, lambda i=i: self.run_job(i))
                     for i, (order, deps) in enumerate([(2, ()), (1, (0,)), (3, ())])}

    def run_job(self, i):
        self.calls.append(i)
        return {"total": 1}

    def drain(self, now=0):
        p.drain(self.db, self.jobs, lambda: False, lambda: now)

    def test_priority_dependency_restart(self):
        p.drain(self.db, self.jobs, lambda: True)
        self.assertFalse(self.calls)
        self.drain()
        self.drain()
        self.assertEqual(self.calls, [0, 1, 2])

    def test_recover_interrupted(self):
        p.initialize(self.db, self.jobs)
        self.db.execute("UPDATE work SET state='running',tries=1 WHERE id=0")
        self.drain()
        self.assertEqual(self.calls, [0, 1, 2])

    def test_failures(self):
        self.jobs[0] = (2, (), mock.Mock(side_effect=ValueError("private")))
        with self.assertLogs(level="ERROR"):
            for now in [0, 1, 300, 900, 2000]:
                self.drain(now)
        self.assertEqual(self.calls, [2])
        self.assertEqual(self.jobs[0][2].call_count, 3)
        self.assertEqual(self.db.execute("SELECT state FROM work WHERE id=0").fetchone(), ("failed",))

    def test_outbox(self):
        self.drain()
        send = mock.Mock(side_effect=[b"", TimeoutError()])
        with self.assertRaises(TimeoutError):
            p.publish(self.db, send)
        body = send.call_args.args[-1].encode()
        send = mock.Mock(return_value=body)
        p.publish(self.db, send)
        p.publish(self.db, send)
        self.assertEqual(send.call_count, 1)
        self.assertNotIn(b"private", body)

    def test_snapshot(self):
        repo = self.root
        (repo / ".git").mkdir()
        project = repo / "Game.uproject"
        project.write_text('{"Modules":[{"Name":"Game"}]}')
        (repo / "Source").mkdir()
        (repo / "Source/Game.Build.cs").touch()
        (repo / "Source/Game.Target.cs").touch()
        for name in ["a.umap", "b.umap"]:
            (repo / name).write_bytes(b"asset")
        (repo / "empty.png").touch()
        (repo / "task80.json").write_text(json.dumps(
            {"refs":{"HEAD":p.HEAD},"changes":{"xy":{"??":4216}}}))
        raw = b"?? a.umap\0?? b.umap\0?? empty.png\0" + b"".join(
            f"?? file{i}.h\0".encode() for i in range(4213))
        with mock.patch.multiple(p, REPO=repo, ROOT=repo, PROJECT=project, OUT=repo,
                                 git=mock.Mock(side_effect=[p.HEAD.encode(),raw])):
            p.drain(self.db, p.JOBS, lambda: False)
            data = {i: json.loads(result) for i, result in self.db.execute("SELECT id,result FROM work")}
        self.assertEqual(data[81]["total"], 4216)
        self.assertEqual(data[82]["missing_rules"], 0)
        self.assertEqual(data[83]["empty"], 1)
        self.assertEqual(data[83]["duplicate_groups"], 1)

    def test_next_batch(self):
        inbox = self.root / "inbox"
        batch = inbox / "100001"
        batch.mkdir(parents=True)
        (batch / "ignore.py").write_text("raise AssertionError()")
        (batch / "model.glb").write_bytes(b"sample")
        self.assertNotIn(100001, p.discover(inbox))
        (batch / "READY").touch()
        with mock.patch.object(p, "ROOT", self.root):
            self.assertEqual(p.discover(inbox)[100001][2]()["inspected"], 1)
            with self.assertRaises(InterruptedError):
                p.inspect_batch(batch, 100001, lambda: True)

    def test_private_metric_rejected(self):
        self.drain()
        self.db.execute("UPDATE work SET result=?", ('{"private filename":1}',))
        with self.assertRaises(ValueError):
            p.publish(self.db, mock.Mock())

    def test_glb(self):
        path = self.root / "street.glb"
        meta = b'{"asset":{"version":"2.0"}} '
        data = p.struct.pack("<4sIII4s", b"glTF", 2, len(meta)+20, len(meta), b"JSON") + meta
        path.write_bytes(data)
        self.assertTrue(p.glb_header_ok(path))
        path.write_bytes(data[:-1])
        self.assertFalse(p.glb_header_ok(path))

    def test_successful_publication(self):
        self.drain()
        send = mock.Mock(return_value=b"")
        p.publish(self.db, send)
        p.publish(self.db, send)
        self.assertEqual(send.call_count, 2)
        self.assertIn("POST", send.call_args.args)
        self.assertIn("Task 0 done", send.call_args.args[-1])
