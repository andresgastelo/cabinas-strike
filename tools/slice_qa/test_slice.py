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
            if name.startswith('run'):
                content = ('FrameTime,Run\n' + ('16,'+name+'\n')*99 + '20,'+name+'\n').encode()
            (self.root / name).write_bytes(content)
            return dict(**revision, file=name, sha256=hashlib.sha256(content).hexdigest())

        self.data = dict(**revision, **config, video=file('clip'), log=file('log'),
                         views=[dict(**file(str(i)), label=str(i), reference=str(i), inside=True)
                                for i in range(5)],
                         runs=[dict(**file('run'+str(i)), **config, resolution=[1920,1080],
                                    median=62.5, low1=50) for i in range(3)],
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

    def test_reported_pass_hides_hitch(self):
        payload = b'FrameTime\n' + b'16\n'*99 + b'22.223\n'
        (self.root / 'run2').write_bytes(payload)
        self.data['runs'][2].update(sha256=hashlib.sha256(payload).hexdigest(), low1=45)
        self.assertEqual(check(self.data, self.root), ['run 2 measured low1 below target'])

    def test_inflated_median(self):
        self.data['runs'][0]['median'] = 80
        self.assertEqual(check(self.data, self.root), ['run 0 median differs from capture'])

    def test_tail_rounds_up(self):
        from frame_metrics import metrics
        from io import StringIO
        result = metrics(StringIO('FrameTime\n' + '10\n'*99 + 'FrameTime\n20\n30\n'))
        self.assertEqual(result, dict(median=100, low1=40))

    def test_malformed(self):
        from frame_metrics import metrics
        from io import StringIO
        for data in ['FrameTime,FrameTime\n', 'FrameTime\n'+'10\n'*99,
                     'FrameTime\n'+'10\n'*100+'NaN\n', 'FrameTime\n'+'10\n'*100+'0\n']:
            with self.assertRaises(ValueError):
                metrics(StringIO(data))
