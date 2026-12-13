"""Native process transport / lifetime fixtures. No engine or GPU dependency."""
import ctypes,os,queue,shutil,subprocess,sys,tempfile,threading,unittest
from pathlib import Path
from ctypes import wintypes

ROOT=Path(sys.argv[1]).resolve()
sys.argv=sys.argv[:1]
K=ctypes.WinDLL("kernel32",use_last_error=True)
K.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];K.OpenProcess.restype=wintypes.HANDLE
K.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD];K.WaitForSingleObject.restype=wintypes.DWORD
K.CloseHandle.argtypes=[wintypes.HANDLE];K.CloseHandle.restype=wintypes.BOOL
def hexarg(s):return s.encode("utf-16-be").hex()
class Launch(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="q4r space ü ")
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.exe=self.root/"llama-server.exe"
        shutil.copyfile(ROOT/"q4r-profile-launcher.exe",self.exe)
        shutil.copyfile(ROOT/"q4r-pathfix.exe",self.root/"q4r-pathfix.exe")
        self.env={k:v for k,v in os.environ.items() if not k.startswith(("Q4R_RANK_CACHE_CHECK","Q4R_EXPERIMENTAL_","Q4R_Q8_DIRECT_SCAN_","Q4R_Q8_EXPERT_REUSE_CHECK","Q4R_QSA_WAVE32_DECODE_CHECK","GGML_CUDA_DISABLE_GRAPHS","STRIX_IDX_SCORE_DEC"))}
    def profile(self,name):
        (self.root/"q4r-profile.txt").write_bytes((name+"\n").encode())
    def run_child(self,*args,env=None):
        return subprocess.run([str(self.exe),*args],cwd=ROOT,env=self.env if env is None else env,capture_output=True,text=True,timeout=20)
    def test_selected_profiles_and_arguments(self):
        cases=[("reference",[],0),("fresh-score",[23],0),("rank-cache-check",[23,24,25],1),
               ("rank-cache",[23,24],0),("mtp-presence",[23,26],0),("combined",[23,24,26],0)]
        args=["--model","C:\\a b\\ü.gguf",'a"b',"",r"C:\\trailing\\"]
        for name,ids,graphs in cases:
            with self.subTest(name=name):
                self.profile(name);r=self.run_child(*args)
                self.assertEqual(r.returncode,17,r.stderr)
                self.assertIn("selected="+name,r.stderr)
                self.assertEqual([x for x in r.stdout.splitlines() if x.startswith("FLAG=")],["FLAG="+str(i) for i in ids])
                self.assertIn("FRESH="+str(int(bool(ids))),r.stdout)
                self.assertIn("MODE="+str(2 if name=="rank-cache-check" else 0),r.stdout)
                self.assertIn("GRAPHS="+str(graphs),r.stdout)
                self.assertEqual([x for x in r.stdout.splitlines() if x.startswith("ARG=")],["ARG="+hexarg(x) for x in args])
    def test_reject_unknown_and_inherited_conflict(self):
        r=self.run_child("--version");self.assertEqual(r.returncode,125);self.assertNotIn("FIXTURE_PID",r.stdout)
        for name in ("all","reference ","reference\nmore"):
            self.profile(name);r=self.run_child("--version");self.assertEqual(r.returncode,125);self.assertNotIn("FIXTURE_PID",r.stdout)
        self.profile("fresh-score")
        for key,value in (("Q4R_RANK_CACHE_CHECK","1"),("Q4R_EXPERIMENTAL_RANK_CACHE","1"),("Q4R_EXPERIMENTAL_MTP_PRESENCE","1"),("Q4R_Q8_EXPERT_REUSE_CHECK","1"),("Q4R_Q8_DIRECT_SCAN_CHECK","1"),("Q4R_EXPERIMENTAL_QSA_RANK","1"),("Q4R_EXPERIMENTAL_FRESH_SCORE","0"),("GGML_CUDA_DISABLE_GRAPHS","1"),("GGML_CUDA_DISABLE_GRAPHS","0")):
            r=self.run_child("--version",env=dict(self.env,**{key:value}))
            self.assertEqual(r.returncode,125);self.assertNotIn("FIXTURE_PID",r.stdout)
        r=self.run_child("--version",env=dict(self.env,Q4R_EXPERIMENTAL_FRESH_SCORE="1"))
        self.assertEqual(r.returncode,17)
        for name,mode in [("reference","2"),("fresh-score","2"),("rank-cache-check","1"),("rank-cache-check","0")]:
            self.profile(name)
            r=self.run_child("--version",env=dict(self.env,STRIX_IDX_SCORE_DEC=mode))
            self.assertEqual(r.returncode,125)
            self.assertNotIn("FIXTURE_PID",r.stdout)
        self.profile("rank-cache-check")
        r=self.run_child("--version",env=dict(self.env,GGML_CUDA_DISABLE_GRAPHS="1"))
        self.assertEqual(r.returncode,17)
        r=self.run_child("--version",env=dict(self.env,GGML_CUDA_DISABLE_GRAPHS="0"))
        self.assertEqual(r.returncode,125)
    def test_wrapper_termination_kills_child(self):
        self.profile("reference")
        p=subprocess.Popen([str(self.exe),"--sleep"],cwd=ROOT,env=self.env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        q=queue.Queue()
        threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
        h=None
        try:
            line=q.get(timeout=15)
            self.assertTrue(line.startswith("FIXTURE_PID="),line)
            h=K.OpenProcess(0x00100000,False,int(line.split("=")[1]))
            self.assertTrue(h,ctypes.get_last_error())
            p.kill();p.wait(timeout=10)
            self.assertEqual(K.WaitForSingleObject(h,10000),0,"child survived wrapper termination")
        finally:
            if p.poll() is None:p.kill();p.wait(timeout=10)
            if h:K.CloseHandle(h)
            p.stdout.close();p.stderr.close()
if __name__=="__main__":unittest.main()
