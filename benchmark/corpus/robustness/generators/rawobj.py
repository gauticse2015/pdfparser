import re,zlib,sys
def objs(path):
    b=open(path,'rb').read()
    out={}
    for m in re.finditer(rb'(?<![0-9])(\d+) (\d+) obj\b',b):
        n=int(m.group(1)); e=b.find(b'endobj',m.end())
        out[n]=b[m.end():e]
    # objstm
    for n,body in list(out.items()):
        if b'/ObjStm' in body[:300]:
            s=body.find(b'stream'); d=body[s+6:].lstrip(b'\r\n'); 
            try: raw=zlib.decompressobj().decompress(d)
            except Exception: continue
            N=int(re.search(rb'/N (\d+)',body).group(1)); F=int(re.search(rb'/First (\d+)',body).group(1))
            nums=list(map(int,raw[:F].split()))
            for i in range(N):
                num,off=nums[2*i],nums[2*i+1]
                end=nums[2*i+3] if i+1<N else len(raw)-F
                out.setdefault(num,raw[F+off:F+end])
    return out
def stream(body):
    s=body.find(b'stream')
    if s<0: return None
    d=body[s+6:].lstrip(b'\r\n')
    e=d.rfind(b'endstream')
    d=d[:e] if e>=0 else d
    if b'Flate' in body[:s]:
        try: return zlib.decompressobj().decompress(d)
        except Exception as ex: return b'<<err %s>>'%str(ex).encode()
    return d
