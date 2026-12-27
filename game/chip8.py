"""A second CHIP-8, only for tests (cuts.py). CHIP-8 programs exist in dialects: shift, inc, vfreset and clip choose one.
The game has to behave the same in all of them. Copyright (c) 2026 haruka_apps. MIT License."""
import random
FONT=bytes.fromhex('F0909090F02060202070F010F080F0F010F010F09090F01010F080F010F0F080F090F0F010204040F090F090F0F090F010F0F090F09090E090E090E0F0808080F0E0909090E0F080F080F0F080F08080')
class C8:
    def __init__(s,rom,seed=1,shift=False,inc=False,vfreset=False,clip=True):
        s.m=bytearray(4096); s.m[0x50:0x50+80]=FONT; s.m[0x200:0x200+len(rom)]=rom; s.v=bytearray(16); s.i=0; s.pc=0x200; s.st=[]; s.d=s.s=0; s.g=[[0]*64 for _ in range(32)]; s.k=[0]*16; s.wait=None; s.r=random.Random(seed); s.q=(shift,inc,vfreset,clip); s.bad=None; s.n=0; s.out=0
    def step(s):
        m,v=s.m,s.v; pc=s.pc
        if pc<0x200 or pc>=0x2F0+16: s.bad='pc %x'%pc; return
        o=m[pc]<<8|m[pc+1]; s.pc=(pc+2)&4095; x=o>>8&15; y=o>>4&15; n=o&15; nn=o&255; a=o&4095; h=o>>12; s.n+=1
        if o==0x00E0: s.g=[[0]*64 for _ in range(32)]
        elif o==0x00EE:
            if not s.st: s.bad='ret'; return
            s.pc=s.st.pop()
        elif h==1: s.pc=a
        elif h==2:
            if len(s.st)>=12: s.bad='stack'; return
            s.st.append(s.pc); s.pc=a
        elif h==3: s.pc+=2*(v[x]==nn)
        elif h==4: s.pc+=2*(v[x]!=nn)
        elif h==5 and n==0: s.pc+=2*(v[x]==v[y])
        elif h==6: v[x]=nn
        elif h==7: v[x]=(v[x]+nn)&255
        elif h==8 and n in(0,1,2,3,4,5,6,7,14):
            p,q=v[x],v[y]; f=None
            if n==0: v[x]=q
            elif n<4:
                v[x]={1:p|q,2:p&q,3:p^q}[n]
                if s.q[2]: f=0
            elif n==4: v[x]=(p+q)&255; f=p+q>255
            elif n==5: v[x]=(p-q)&255; f=p>=q
            elif n==7: v[x]=(q-p)&255; f=q>=p
            else:
                z=p if s.q[0] else q; v[x]=(z>>1 if n==6 else z<<1&255); f=z&1 if n==6 else z>>7
            if f is not None: v[15]=int(f)
        elif h==9 and n==0: s.pc+=2*(v[x]!=v[y])
        elif h==10: s.i=a
        elif h==11: s.pc=a+v[0]
        elif h==12: v[x]=s.r.randrange(256)&nn
        elif h==13:
            X,Y=v[x]&63,v[y]&31; f=0
            for r in range(n):
                b=m[(s.i+r)&4095]
                for c in range(8):
                    if b>>(7-c)&1:
                        xx,yy=X+c,Y+r
                        if xx>63 or yy>31:
                            if s.q[3]: continue
                            xx&=63; yy&=31
                        if xx>15 or yy>15: s.out+=1
                        f|=s.g[yy][xx]; s.g[yy][xx]^=1
            v[15]=f
        elif h==14 and nn==0x9E: s.pc+=2*(s.k[v[x]&15]!=0)
        elif h==14 and nn==0xA1: s.pc+=2*(s.k[v[x]&15]==0)
        elif h==15 and nn==7: v[x]=s.d
        elif h==15 and nn==10:
            s.pc=pc; w=s.wait
            if w is None: s.wait=-1
            elif w>=0 and not s.k[w]: v[x]=w; s.pc=pc+2; s.wait=None
            elif w<0:
                for k in range(16):
                    if s.k[k]: s.wait=k
            return 'wait'
        elif h==15 and nn==0x15: s.d=v[x]
        elif h==15 and nn==0x18: s.s=v[x]
        elif h==15 and nn==0x1E: s.i=(s.i+v[x])&4095
        elif h==15 and nn==0x29: s.i=0x50+5*(v[x]&15)
        elif h==15 and nn==0x33:
            for k,z in enumerate((v[x]//100,v[x]//10%10,v[x]%10)): m[(s.i+k)&4095]=z
        elif h==15 and nn==0x55:
            for k in range(x+1): m[(s.i+k)&4095]=v[k]
            if s.q[1]: s.i+=x+1
        elif h==15 and nn==0x65:
            for k in range(x+1): v[k]=m[(s.i+k)&4095]
            if s.q[1]: s.i+=x+1
        else: s.bad='op %04x at %x'%(o,pc)
    def frame(s,per=15):
        if s.d: s.d-=1
        if s.s: s.s-=1
        for _ in range(per):
            if s.bad or s.step()=='wait': break
    def show(s,w=16,h=16): return '\n'.join(''.join('#' if p else '.' for p in r[:w]) for r in s.g[:h])
def bot(c,skill=1.0,rng=random.Random(3)):
    # looks only at the picture: follows the ball with the paddle
    g=c.g; p=[x for x in range(16) if g[15][x]]; 
    c.k=[0]*16
    if c.wait is not None:
        c.n0=getattr(c,'n0',0)+1; c.k[5]=int(c.n0%6<3); return
    b=[(x,y) for y in range(9,15) for x in range(16) if g[y][x]]
    if p and b and rng.random()<skill:
        m=(p[0]+p[-1])/2; x=b[-1][0]
        if x<m-.6: c.k[4]=1
        elif x>m+.6: c.k[6]=1
