import tempfile,unittest,struct
from pathlib import Path
import numpy as np
from make_scaled_fixtures import prepare,write_case,HEADER,MAGIC
from calibrate import unpack4,dot

class ScaledFixtures(unittest.TestCase):
    def test_exact_compact_format_and_calibration_identity(self):
        m,n,k,g=32,16,128,32;ng=k//g
        p=prepare(m,n,k,g,1510)
        rows,ref,ident,ranked=p
        with tempfile.TemporaryDirectory() as d:
            cases=[]
            for protected in (0,1,ng):
                name=Path(d)/f"{protected}.bin"
                evidence=write_case(name,m,n,k,g,p,protected)
                raw=name.read_bytes()
                magic,mm,nn,kk,gg,groups,n4,n8,source=HEADER.unpack_from(raw)
                self.assertEqual((magic,mm,nn,kk,gg,groups,n4,n8,source),(MAGIC,m,n,k,g,ng,ng-protected,protected,ident))
                mapping=np.frombuffer(raw,"<i4",ng,HEADER.size);off=HEADER.size+4*ng
                self.assertEqual(sorted(mapping.tolist()),list(range(-n8,n4)))
                decoded=[]
                for size,count,width in ((m,n4,g//2),(n,n4,g//2),(m,n8,g),(n,n8,g)):
                    amount=size*count*width
                    a=np.frombuffer(raw,np.uint8 if width==g//2 else np.int8,amount,off).reshape(size,count,width)
                    decoded.append(unpack4(a) if width==g//2 else a);off+=amount
                sw=np.frombuffer(raw,"<f2",m*ng,off).reshape(m,ng);off+=2*m*ng
                sa=np.frombuffer(raw,"<f2",n*ng,off).reshape(n,ng);off+=2*n*ng
                self.assertEqual(off,len(raw))
                for j,index in enumerate(mapping):
                    wi,ai,si,ti=(4,6,5,7) if index<0 else (0,2,1,3)
                    w,a=decoded[2:4] if index<0 else decoded[:2];index=-1-index if index<0 else index
                    np.testing.assert_array_equal(w[:,index],rows[j][wi])
                    np.testing.assert_array_equal(a[:,index],rows[j][ai])
                    np.testing.assert_array_equal(sw[:,j],rows[j][si][:,0])
                    np.testing.assert_array_equal(sa[:,j],rows[j][ti][:,0])
                self.assertEqual(evidence["fixture_bytes"],len(raw))
                cases.append(evidence)
            self.assertEqual(len({x["source_sha256"] for x in cases}),1)
            self.assertLess(cases[0]["fixture_bytes"],cases[1]["fixture_bytes"])
            self.assertLess(cases[1]["fixture_bytes"],cases[2]["fixture_bytes"])

if __name__=="__main__":unittest.main()
