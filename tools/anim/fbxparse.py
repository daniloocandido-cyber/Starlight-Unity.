import struct, zlib, numpy as np
def parse(path):
    d=open(path,'rb').read()
    ver=struct.unpack_from('<I',d,23)[0]; big=ver>=7500
    def node(o):
        if big: end,np_,pl=struct.unpack_from('<QQQ',d,o); o+=24
        else: end,np_,pl=struct.unpack_from('<III',d,o); o+=12
        nl=d[o]; o+=1
        if end==0: return None,o
        name=d[o:o+nl].decode('latin1'); o+=nl
        props=[]
        for _ in range(np_):
            t=chr(d[o]); o+=1
            if t=='Y': props.append(struct.unpack_from('<h',d,o)[0]); o+=2
            elif t=='C': props.append(d[o]!=0); o+=1
            elif t=='I': props.append(struct.unpack_from('<i',d,o)[0]); o+=4
            elif t=='F': props.append(struct.unpack_from('<f',d,o)[0]); o+=4
            elif t=='D': props.append(struct.unpack_from('<d',d,o)[0]); o+=8
            elif t=='L': props.append(struct.unpack_from('<q',d,o)[0]); o+=8
            elif t in 'fdlib':
                n,enc,cl=struct.unpack_from('<III',d,o); o+=12
                raw=d[o:o+cl]; o+=cl
                if enc==1: raw=zlib.decompress(raw)
                dt={'f':'<f4','d':'<f8','l':'<i8','i':'<i4','b':'u1'}[t]
                props.append(np.frombuffer(raw,dtype=dt,count=n))
            elif t in 'SR':
                n=struct.unpack_from('<I',d,o)[0]; o+=4
                v=d[o:o+n]; o+=n
                props.append(v.decode('latin1') if t=='S' else v)
            else: raise ValueError(t)
        kids=[]
        while o<end:
            k,o2=node(o)
            if k is None: o=o2; break
            kids.append(k); o=o2
        o=end
        return (name,props,kids),o
    o=27; top=[]
    while o<len(d)-200:
        k,o=node(o)
        if k is None: break
        top.append(k)
    return top
def find(nodes,name): return [n for n in nodes if n[0]==name]
