"""Fetch the single pinned MIT C ABI header. The engine never downloads a runtime."""
from pathlib import Path
from hashlib import sha256
from urllib.request import urlopen
HEADER='7783e9664bdb0b1b36145b5c8587dd1bc9a399aa000edf2e3dd03003cafc6882'
LICENSE='2f07c72751aed99790b8a4869cf2311df85a860b22ded05fa22803587a48922c'
def verify(work):
    data=(work/'ort52/onnxruntime_c_api.h').read_bytes()
    if sha256(data).hexdigest()!=HEADER or sha256(Path(__file__).with_name('LICENSE-onnxruntime').read_bytes().replace(b'\r\n',b'\n')).hexdigest()!=LICENSE:
        raise ValueError('ORT header or notice mismatch')
if __name__=='__main__':
    dst=Path('work/ort52')
    dst.mkdir(exist_ok=True)
    with urlopen('https://raw.githubusercontent.com/microsoft/onnxruntime/v1.21.0/include/onnxruntime/core/session/onnxruntime_c_api.h',timeout=60) as response:
        data=response.read(250000)
    if sha256(data).hexdigest()!=HEADER: raise ValueError('header pin')
    (dst/'onnxruntime_c_api.h').write_bytes(data)
    verify(dst.parent)
