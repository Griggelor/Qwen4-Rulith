"""Fixed single-tile DMA ABI for a synthetic, isolated XDNA2 proof.
No model data, XRT access or hardware execution on import.
"""
import struct
K_BLOCKS=64
RECORD_BYTES=896
RECORD_WORDS=RECORD_BYTES//4
OUTPUT_WORDS=80  # aligned 320-byte DMA record; first 66 meaningful

def pack_record(a,b,w,scale,profile):
    if (len(a),len(b),len(w),len(scale))!=(256,256,8,8):
        raise ValueError("tile shape")
    if type(profile) is not int or profile not in (0,1,2):
        raise ValueError("rounding profile")
    if any(type(x) is not int or not -128<=x<=127 for x in (*a,*b)):
        raise ValueError("signed int8 codes")
    if any(type(x) is not int or not 0<=x<=65535 or (x&0x7c00)==0x7c00 for x in w):
        raise ValueError("finite half scales")
    if any(type(x) is not int or not 0<=x<=0xffffffff or (x&0x7f800000)==0x7f800000 for x in scale):
        raise ValueError("finite float scales")
    out=bytearray(RECORD_BYTES)
    struct.pack_into("<256h",out,0,*a)
    struct.pack_into("<256b",out,512,*b)
    struct.pack_into("<8H",out,768,*w)
    struct.pack_into("<8I",out,800,*scale)
    struct.pack_into("<i",out,832,profile)
    return bytes(out)

def check_output(data,expected):
    if len(data)!=OUTPUT_WORDS*4 or len(expected)!=64*4:
        raise ValueError("output shape")
    failed,blocks=struct.unpack_from("<II",data,256)
    if failed or blocks!=K_BLOCKS:
        raise ValueError("core failure or incomplete K")
    if data[:256]!=expected:
        raise ValueError("bitwise tile parity")
    if any(data[264:]):
        raise ValueError("nonzero output padding")
    return True
