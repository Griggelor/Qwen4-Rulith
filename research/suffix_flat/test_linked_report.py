"""Negative evidence fixtures; independent of any compiled model."""
from pathlib import Path
import tempfile
import unittest
from linked_report import check, MARK, ROUTE

PHASES="".join(f"{MARK}_PHASE {p}\n" for p in ("timer_init","timer_ready","spec_ready","begin_ready"))
ROW=f"{ROUTE} recent=951 chain=7 flat=7 fallback=88 promotions=1 disabled=0 max_chain=128\n"
def marker(mode):
    return f"{MARK} PASS mode={mode} cases=1224 physical_gpu=NOT_RUN\n"

class ReportTest(unittest.TestCase):
    def run_report(self, text, mode):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"smoke.log"
            p.write_bytes(text.encode("utf-8"))
            check(p,mode)
    def test_valid(self):
        self.run_report(PHASES+marker("off"),"off")
        self.run_report((PHASES+ROW+marker("on")).replace("\n","\r\n"),"on")
    def test_bad_evidence(self):
        good=PHASES+ROW+marker("on")
        variants=[(good,"off"),(good,"other"),(good+marker("on"),"on"),
                  (good.replace("cases=1224","cases=1223"),"on"),
                  (good.replace("physical_gpu=NOT_RUN","physical_gpu=PASS"),"on"),
                  (good.replace("timer_ready","missing"),"on"),
                  (good.replace("chain=7","chain=0"),"on"),
                  (good.replace("disabled=0","disabled=1"),"on"),
                  (good.replace("max_chain=128","max_chain=127"),"on"),
                  (good.replace(ROW,""),"on"),(good+ROW,"on"),
                  (good+ROUTE+" malformed\n","on"),
                  (good.replace(ROW,"prefix "+ROW),"on"),
                  (PHASES+ROW+marker("off"),"off")]
        for evidence,mode in variants:
            with self.subTest(evidence=evidence,mode=mode),self.assertRaises(ValueError):
                self.run_report(evidence,mode)
if __name__=="__main__":
    unittest.main()
