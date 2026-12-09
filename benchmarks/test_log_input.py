import codecs,json,tempfile,unittest
from pathlib import Path
from log_input import summarize_file,LINE_LIMIT
from support_report import summarize
from test_runtime_evidence import REQ

class LogInputTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"private.log"
    def read(self,raw):
        self.path.write_bytes(raw)
        return summarize_file(self.path,summarize)
    def test_windows_encodings(self):
        text="private/path\r\n"+REQ+"\r\n"
        for raw,label in ((text.encode("utf-8"),"utf8_assumed"),
                          (codecs.BOM_UTF8+text.encode(),"utf8_bom"),
                          (codecs.BOM_UTF16_LE+text.encode("utf-16-le"),"utf16_le_bom"),
                          (codecs.BOM_UTF16_BE+text.encode("utf-16-be"),"utf16_be_bom")):
            with self.subTest(label=label):
                r=self.read(raw)
                self.assertEqual(r["log_input"]["encoding"],label)
                self.assertEqual(r["log_input"]["lines_seen"],2)
                self.assertTrue(r["log_input"]["ingestion_no_observed_line_loss"])
                self.assertEqual(r["marker_counts"]["runtime.request"],1)
                self.assertNotIn("private/path",json.dumps(r))
    def test_discard_whole_long_record_and_corrupt_text(self):
        raw=(("x"*(LINE_LIMIT*3)+REQ+"\n").encode()+b"\xff"+REQ.encode()+b"\n"+REQ.encode()+b"\n")
        r=self.read(raw);m=r["log_input"]
        self.assertEqual((m["lines_seen"],m["lines_yielded"],m["overlong_lines"],m["invalid_text_lines"]),(3,1,1,1))
        self.assertEqual(r["marker_counts"]["runtime.request"],1)
        self.assertFalse(m["ingestion_no_observed_line_loss"])
    def test_unterminated_and_binary(self):
        r=self.read(REQ.encode())
        self.assertTrue(r["log_input"]["unterminated_final_line"])
        self.assertEqual(r["marker_counts"]["runtime.request"],1)
        self.assertFalse(r["log_input"]["ingestion_no_observed_line_loss"])
        for raw in (REQ.encode("utf-16-le"),codecs.BOM_UTF32_LE+REQ.encode("utf-32-le")):
            with self.assertRaises(ValueError):self.read(raw)
    def test_oversized_unterminated(self):
        r=self.read(b"x"*(LINE_LIMIT+5))
        self.assertTrue(r["log_input"]["unterminated_final_line"])
        self.assertEqual(r["log_input"]["overlong_lines"],1)

    def test_clean_ingestion_gate(self):
        import copy
        from log_input import require_clean_ingestion
        good=self.read((REQ+"\n").encode())
        require_clean_ingestion(good)
        for field,value in (("lines_yielded",0),("lines_seen",True),("invalid_text_lines",1),
                            ("overlong_lines",1),("unterminated_final_line",True),("encoding","unknown")):
            r=copy.deepcopy(good);r["log_input"][field]=value
            with self.assertRaises(ValueError):require_clean_ingestion(r,allow_legacy=True)
        for report in ({},self.read(b""),self.read(REQ.encode()),self.read(b"\xff\n")):
            with self.assertRaises(ValueError):require_clean_ingestion(report)
        require_clean_ingestion({},allow_legacy=True)
