import hashlib
import tempfile
import unittest
from pathlib import Path
from check_slice import check


class Slice(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        revision = dict(build='test', commit='a'*40)
        config = dict(machine='test-machine', settings='high')

        def file(name):
            content = name.encode()
            (self.root / name).write_bytes(content)
            return dict(**revision, file=name, sha256=hashlib.sha256(content).hexdigest())

        self.data = dict(**revision, **config, video=file('clip'), log=file('log'),
                         views=[dict(**file(str(i)), label=str(i), reference=str(i), inside=True)
                                for i in range(5)],
                         runs=[dict(**file('run'+str(i)), **config, resolution=[1920,1080],
                                    median=60, low1=45) for i in range(3)],
                         playthroughs=[True]*10)

    def test_thresholds(self):
        self.assertEqual(check(self.data, self.root), [])

    def test_bad_run(self):
        run = self.data['runs'][2]
        for key, value in [('median',59.99), ('low1',44.99), ('median',float('inf')),
                           ('low1',True), ('settings','low'), ('machine','other'),
                           ('resolution',[1280,720]), ('build','stale'), ('commit','b'*40)]:
            with self.subTest(key=key, value=value):
                old = run[key]
                run[key] = value
                self.assertTrue(check(self.data, self.root))
                run[key] = old

    def test_reused_capture(self):
        self.data['views'][1] = dict(self.data['views'][0], label='different')
        self.assertTrue(check(self.data, self.root))

    def test_missing_and_failed(self):
        self.data['runs'].pop()
        self.data['views'].pop()
        self.data['views'][0]['inside'] = False
        self.data['playthroughs'][2] = 1
        self.assertEqual(len(check(self.data, self.root)), 4)

    def test_tampering(self):
        (self.root / 'clip').write_bytes(b'changed')
        self.assertTrue(check(self.data, self.root))

    def test_escape(self):
        self.data['log']['file'] = '..'
        with self.assertRaises(ValueError):
            check(self.data, self.root)
