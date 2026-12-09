"""Bounded local Windows log ingestion; do not retain raw input or paths."""
import codecs
import io
from contextlib import contextmanager

LINE_LIMIT=8192

@contextmanager
def open_log(path):
    """Recognize UTF BOMs, never guess an arbitrary legacy code page.

    Return a line iterator and mutable numeric ingestion metadata. Drain
    overlong records in bounded chunks; never treat their suffix as a
    separate marker. NUL-bearing records and decoding replacement
    characters are excluded from evidence, with counts.
    """
    with path.open("rb") as raw:
        prefix=raw.read(4096);raw.seek(0)
        if prefix.startswith((codecs.BOM_UTF32_LE,codecs.BOM_UTF32_BE)):
            raise ValueError("unsupported UTF-32 log; export as UTF-8 or UTF-16 with BOM")
        if prefix.startswith(codecs.BOM_UTF16_LE):
            encoding,label="utf-16","utf16_le_bom"
        elif prefix.startswith(codecs.BOM_UTF16_BE):
            encoding,label="utf-16","utf16_be_bom"
        elif prefix.startswith(codecs.BOM_UTF8):
            encoding,label="utf-8-sig","utf8_bom"
        else:
            if b"\x00" in prefix:
                raise ValueError("binary or BOM-less UTF-16 log; export as UTF-8 or UTF-16 with BOM")
            encoding,label="utf-8","utf8_assumed"
        meta=dict(encoding=label,lines_seen=0,lines_yielded=0,overlong_lines=0,
                  invalid_text_lines=0,unterminated_final_line=False)
        with io.TextIOWrapper(raw,encoding=encoding,errors="replace",newline=None) as f:
            def lines():
                while True:
                    line=f.readline(LINE_LIMIT+1)
                    if not line:break
                    meta["lines_seen"]+=1
                    if len(line)>LINE_LIMIT:
                        meta["overlong_lines"]+=1
                        while line and not line.endswith("\n"):
                            line=f.readline(LINE_LIMIT+1)
                        if not line:meta["unterminated_final_line"]=True
                        continue
                    if not line.endswith("\n"):meta["unterminated_final_line"]=True
                    if "\ufffd" in line or "\x00" in line:
                        meta["invalid_text_lines"]+=1
                        continue
                    meta["lines_yielded"]+=1
                    yield line
            yield lines(),meta

def summarize_file(path,summarizer):
    with open_log(path) as (lines,meta):
        report=summarizer(lines)
    complete=not (meta["overlong_lines"] or meta["invalid_text_lines"] or meta["unterminated_final_line"])
    report["log_input"]=dict(meta,ingestion_no_observed_line_loss=complete,
        limitations=["A clean ingestion is not proof of a complete or authentic log, or a healthy process.",
                     "Overlong and invalid-text records are excluded; their markers or failure signatures may be missing.",
                     "No source path, raw lines, or log text retained. UTF-8 without BOM is assumed, not guessed.",
                     "A final record without newline is parsed but flagged; it may be a truncated capture."])
    return report


def require_clean_ingestion(report,*,allow_legacy=False):
    """Reject missing or inconsistent ingestion metadata for new runs.

    Legacy comparisons may explicitly accept missing metadata; a present
    invalid record is never accepted. This is not a log authenticity check.
    """
    if "log_input" not in report and allow_legacy:return
    m=report.get("log_input")
    if not isinstance(m,dict) or m.get("ingestion_no_observed_line_loss") is not True:
        raise ValueError("incomplete log ingestion; review private log")
    if (m.get("encoding") not in ("utf8_assumed","utf8_bom","utf16_le_bom","utf16_be_bom")
        or any(type(m.get(k)) is not int or m[k]<0 for k in ("lines_seen","lines_yielded","overlong_lines","invalid_text_lines"))
        or m["lines_seen"]!=m["lines_yielded"] or m["lines_seen"]==0
        or m["overlong_lines"]!=0 or m["invalid_text_lines"]!=0 or m.get("unterminated_final_line") is not False):
        raise ValueError("inconsistent or empty log ingestion evidence")
