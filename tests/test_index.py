import hashlib
from pathlib import Path
import tempfile
import unittest
from noctuaindex.core import ArchiveError, add, connect, search, verify

class IndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.conn = connect(Path(self.temp.name)/"db.sqlite")
        self.addCleanup(self.conn.close)
        self.p = Path(self.temp.name)/"sample.txt"
        self.p.write_bytes(b"Fictional record.\nEvidence Provenance.\n")
        self.meta = dict(title="Demo", source="https://example.org/test",
                         retrieved="2026-12-27T05:30:00+05:30", category="fictional-demo")

    def ingest(self, **kw):
        return add(self.conn,self.p,**(self.meta|kw))

    def test_digest_and_time(self):
        result=self.ingest()
        self.assertEqual(result["sha256"],hashlib.sha256(self.p.read_bytes()).hexdigest())
        row=search(self.conn,"provenance")[0]
        self.assertEqual(row["retrieved_utc"],"2026-12-27T00:00:00Z")
        self.assertEqual(row["line"],2)

    def test_duplicate(self):
        self.assertEqual(self.ingest()["status"],"added")
        self.assertEqual(self.ingest()["status"],"duplicate")
        self.assertEqual(verify(self.conn)["records"],1)

    def test_multiple_sources(self):
        self.ingest()
        self.ingest(source="https://example.org/another")
        self.assertEqual(len(search(self.conn,"fictional")),2)

    def test_missing_match(self):
        self.ingest()
        self.assertEqual(search(self.conn,"none"),[])

    def test_literal_search(self):
        self.ingest()
        self.assertEqual(search(self.conn,"%"),[])

    def test_integrity(self):
        self.ingest()
        self.assertTrue(verify(self.conn)["ok"])
        with self.conn:
            self.conn.execute("UPDATE records SET content='edited'")
        self.assertFalse(verify(self.conn)["ok"])

    def test_provenance_integrity(self):
        self.ingest()
        with self.conn:
            self.conn.execute("UPDATE records SET title='edited'")
        self.assertFalse(verify(self.conn)["ok"])

    def test_metadata_rejected(self):
        for opts in ({"title":""},{"source":"file:///tmp/a"},{"retrieved":"2026-12-27"},{"category":"unknown"}):
            with self.subTest(opts=opts),self.assertRaises(ArchiveError):
                self.ingest(**opts)

    def test_input_rejected(self):
        self.p.write_bytes(b"\xff")
        with self.assertRaises(ArchiveError):
            self.ingest()

    def test_excessive_input(self):
        self.p.write_bytes(b"a"*(1048576+1))
        with self.assertRaises(ArchiveError):
            self.ingest()

    def test_result_limit(self):
        self.ingest()
        self.ingest(source="https://example.org/b")
        self.assertEqual(len(search(self.conn,"record",limit=1)),1)
        with self.assertRaises(ArchiveError):
            search(self.conn,"record",limit=0)
