import subprocess
import tempfile
from pathlib import Path
from unittest import TestCase
from compare_history import compare


class Graph(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name)
        self.git("init", "-q", "--object-format=sha1")
        self.tree = self.git("mktree")
        self.a = self.commit("a")
        self.b = self.commit("b", self.a)
        self.c = self.commit("c", self.a)
        self.git("update-ref", "refs/heads/check", self.b)

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Fixture",
            "-c", "user.email=fixture@example.invalid", *args],
            cwd=self.repo, input=b"").decode().strip()

    def commit(self, name, *parents):
        args = [item for parent in parents for item in ("-p", parent)]
        return self.git("commit-tree", self.tree, "-m", name, *args)

    def test_graphs(self):
        orphan = self.commit("orphan")
        refs = self.git("show-ref")
        for x, y, kind, l, r, bases in [
            (self.a,self.a,"identical",0,0,1),
            (self.a,self.b,"preserved_is_ancestor",0,1,1),
            (self.b,self.a,"published_is_ancestor",1,0,1),
            (self.b,self.c,"diverged",1,1,1),
            (self.b,orphan,"unrelated",2,1,0)]:
            self.assertEqual(compare(self.repo,x,y),dict(relation=kind,
                preserved_only=l,published_only=r,common_bases=bases))
        self.assertEqual(self.git("show-ref"), refs)

    def test_criss_cross(self):
        x = self.commit("x", self.b, self.c)
        y = self.commit("y", self.c, self.b)
        self.assertEqual(compare(self.repo,x,y)["common_bases"], 2)

    def test_reject_incomplete(self):
        for oid in ["HEAD", "0"*40, self.tree]:
            with self.assertRaises(ValueError):
                compare(self.repo,self.a,oid)
        (self.repo/".git/shallow").write_text(self.b+"\n")
        with self.assertRaises(ValueError):
            compare(self.repo,self.a,self.b)

    def test_no_replacements(self):
        orphan = self.commit("orphan")
        self.git("replace", orphan, self.b)
        self.assertEqual(compare(self.repo,self.a,orphan)["relation"], "unrelated")
