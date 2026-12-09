import tempfile,unittest
from pathlib import Path
import numpy as np
from calibrate import quantize,unpack4
from make_activation_fixtures import prepare,write_activation,ACT_HEADER,ACT_MAGIC
from make_scaled_fixtures import write_case,HEADER

class DynamicFixtureTests(unittest.TestCase):
    def test_exact_raw_to_packed_reference(self):
        m,n,k,g=32,16,64,16;ng=k//g
        p,a,c,s=prepare(m,n,k,g,1605)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            info=write_activation(root/"a.bin",n,k,g,p[2],a,c,s)
            raw=(root/"a.bin").read_bytes()
            self.assertEqual(ACT_HEADER.unpack_from(raw),(ACT_MAGIC,n,k,g,ng,p[2]))
            off=ACT_HEADER.size
            ar=np.frombuffer(raw,"<f4",n*k,off).reshape(n,k);off+=4*n*k
            clips=np.frombuffer(raw,"<f4",ng,off);off+=4*ng
            scales=np.frombuffer(raw,"<f2",k,off);off+=2*k
            self.assertEqual(off,len(raw));self.assertEqual(info["bytes"],len(raw))
            self.assertTrue(np.all(ar[0]==0));self.assertTrue(np.all(ar[1,:g]==np.float32(1e-8)))
            for protected in (0,1,ng):
                name=root/f"{protected}.bin"
                write_case(name,m,n,k,g,p,protected)
                data=name.read_bytes();_,_,_,_,_,_,n4,n8,_=HEADER.unpack_from(data)
                mapping=np.frombuffer(data,"<i4",ng,HEADER.size);off=HEADER.size+4*ng+m*n4*g//2
                a4=np.frombuffer(data,np.uint8,n*n4*g//2,off).reshape(n,n4,g//2);off+=a4.nbytes+m*n8*g
                a8=np.frombuffer(data,np.int8,n*n8*g,off).reshape(n,n8,g);off+=a8.nbytes+2*m*ng
                sa=np.frombuffer(data,"<f2",n*ng,off).reshape(n,ng);off+=sa.nbytes
                self.assertEqual(off,len(data))
                for j,i in enumerate(mapping):
                    sl=slice(j*g,(j+1)*g)
                    if i>=0:
                        q,sq=quantize(ar[:,sl]/scales[sl].astype(np.float32),4,float(clips[j]))
                        np.testing.assert_array_equal(unpack4(a4[:,i]),q)
                    else:
                        q,sq=quantize(ar[:,sl],8)
                        np.testing.assert_array_equal(a8[:,-1-i],q)
                    np.testing.assert_array_equal(sa[:,j],sq[:,0])
                    self.assertEqual(float(sa[0,j]),0.)
