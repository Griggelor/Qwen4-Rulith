"""Run a synthetic server test once. Retry only removal of its temp directory."""
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
import time


class FixtureDirectory(tempfile.TemporaryDirectory):
    def cleanup(self):
        try:
            super().cleanup()
            return
        except PermissionError as exc:
            if getattr(exc,"winerror",None) not in (5,32,33):
                raise
        # The server has exited but Windows can still hold a mapping briefly.
        # TemporaryDirectory already detached its finalizer before removing.
        root=Path(self.name)
        for delay in (.05,.1,.25,.5,1,2):
            time.sleep(delay)
            if not root.exists(): return
            try:
                shutil.rmtree(root)
                return
            except PermissionError as exc:
                if getattr(exc,"winerror",None) not in (5,32,33) or delay==2:
                    raise


if __name__=="__main__":
    script=Path(sys.argv[1]).resolve()
    sys.argv=sys.argv[1:]
    sys.path[0]=str(script.parent)
    tempfile.TemporaryDirectory=FixtureDirectory
    runpy.run_path(str(script),run_name="__main__")
