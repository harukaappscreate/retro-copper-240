# 決まりで引く配線：裏の段の線と首、内側 2 の読み取り線、16 x 16 の光、段の抵抗から右端の穴まで。残りは route.cpp
import math, design as d, place as q
SEG=[]; VIA=[]   # (ネット, 層 0 表 1 内 1（GND の面の中） 2 内 2（読み取り線） 3 裏, x0, y0, x1, y1, 幅) / (ネット, x, y)
VR=.25; CL=.15                                             # 穴のまわりの銅の半径と、すき間
def path(n,l,w,*p):
    for a,b in zip(p,p[1:]):
        if math.hypot(a[0]-b[0],a[1]-b[1])<.005: continue      # 長さ 0 の線は置かない（KiCad 10 が交差と見まちがえる）
        SEG.append((n,l,round(a[0],4),round(a[1],4),round(b[0],4),round(b[1],4),w))
def via(n,x,y): VIA.append((n,round(x,4),round(y,4)))
SPINES=[d.spiney(r) for r in range(24)]+[d.ONESP,d.ZEROSP]
GAPX=[d.P0+d.PC*(j+.5) for j in range(79)]                 # 四角と読み取り線のすき間（穴を通せる x）
okx=lambda x:x<d.P0-d.PADW/2-CL-VR+1e-6 or x>d.BW-d.P0+d.PADW/2-(-CL-VR)-1e-6 or min(abs(x-g) for g in GAPX)<(d.PC-d.PADW)/2-CL-VR+1e-6
oky=lambda y:min(abs(y-s) for s in SPINES)>=d.SPW/2+CL+VR-1e-6
def okvia(x,y): return y<d.SY0-CL-VR+1e-6 or y>d.SVY+.9 or okx(x) and (oky(y) or x>d.BW-3.4 or x<3.4)
# ---- 裏と内側 2：銅のゲーム
XR=183.4
for r in range(24):
    y=d.spiney(r); path(d.row(r),3,d.SPW,(d.colx(max(c for c in range(80) if d.bit(r,c))),y),(XR,y)); path(d.row(r),0,.25,(XR,y),(179.825,y))
    for c in range(80):
        if d.bit(r,c): path(d.row(r),3,.3,(d.colx(c),d.celly(r)+d.PADH-.1),(d.colx(c),y))
path('ROW_ONE',3,d.SPW,(d.ONEPAD[0],d.ONESP),(d.colx(0),d.ONESP)); path('ROW_ZERO',3,d.SPW,(d.ZEROPAD[0],d.ZEROSP),(XR,d.ZEROSP))
for c in range(80):
    x=d.colx(c); path('ROW_ONE',3,.3,(x,d.ONEY+d.PADH-.1),(x,d.ONESP)); path(d.col(c),2,d.STRIP,(x,d.SY0+d.STRIP/2),(x,d.SVY+.25-d.STRIP/2))
path('ROW_ONE',0,.25,(3.0,74.225),(3.0,75.2),d.ONEPAD); path('ROW_ZERO',0,.25,(4.7,74.225),(4.7,75.0),(5.05,75.35),d.ZEROPAD)
# ---- 光：段（プラス側）は表を横に、列（マイナス側）は内側 1 を縦に
VY=[]
for r in range(16):
    y=d.ledy(r); v=[y+.95+.01*k for k in range(107) if oky(y+.95+.01*k)]; assert v,('穴を打てる所がない',r); VY.append(min(v,key=lambda t:abs(t-y-1.25)))
for k,h in enumerate('AB'):
    for r in range(16):
        y=d.ledy(r); n=d.csn(h,r); ax=[d.ledx(8*k+j)-d.side(8*k+j)*.7875 for j in range(8)]
        path(n,0,.2,*([(d.ledx(0)-1.7,y-.75),(max(ax),y-.75)] if k==0 else [(min(ax),y-.75),(d.ledx(15)+1.7,y-.75)]))
        for a in ax: path(n,0,.2,(a,y),(a,y-.75))
        for j in range(8):
            i=8*k+j; cx=d.ledx(i)+d.side(i)*.7875; vx=d.viax(i); m=d.swn(h,j); t=abs(cx-vx); path(m,0,.25,(cx,y),(cx,VY[r]-t),(vx,VY[r])); via(m,vx,VY[r])
    for j in range(8): i=8*k+j; path(d.swn(h,j),1,.3,(d.viax(i),VY[0]),(d.viax(i),VY[15]))
# ---- 光の駆動 IC のまわり。B は A を 180 度回した形（x,y は、IC のまん中から。A の向き）
BX1,BX2,BX3=d.PC/2,d.PC*1.5,d.PC*2.5                      # 穴を通せる x（IC のまん中から）
for h in 'AB':
    CX,CY=d.DRVP[h]; sg=1 if h=='A' else -1; k0=0 if h=='A' else 8
    T=lambda p:(CX+sg*p[0],CY+sg*p[1]); P=lambda n,l,w,*pts:path(n,l,w,*[T(p) for p in pts])
    bus=lambda r_:sg*(d.ledy(r_ if h=='A' else 15-r_)-.75-CY); rowof=lambda r_:r_ if h=='A' else 15-r_      # r_ = この向きで上から
    end=sg*(d.ledx(0)-1.7-CX) if h=='A' else -(d.ledx(15)+1.7-CX)
    net=lambda r_:d.csn(h,rowof(r_)); X=lambda r_:5.6+.4*r_
    for r_,pn in zip(range(8),(33,32,31,30,28,27,26,25)):          # 右の端子：上の 8 段へ
        y=2.2-.4*(pn-25); y2=y+(.1 if pn<29 else -.1); P(net(r_),0,.2,(2.95,y),(3.5,y),(4.6,y2),(X(r_)-.3,y2),(X(r_),y2-.3),(X(r_),bus(r_)+.3),(X(r_)+.3,bus(r_)),(end,bus(r_)))
    LV={8:5.05,9:5.45,10:5.85,11:6.25,12:6.65,13:7.05,14:7.45,15:7.85}; XV={8:9.0,9:9.4,10:9.0,11:8.6,12:8.2,13:7.8,14:7.4,15:7.0}
    for r_,pn in zip(range(8,16),(24,23,22,21,19,18,17,16)):       # 下の端子：下の 8 段へ
        x=-2.2+.4*(pn-13); x2=x+(.65 if pn>20 else 0); y3=3.4+.25*max(0,24-pn); y=LV[r_]; v=XV[r_]; b=bus(r_); t=.3 if abs(b-y)>.65 else abs(b-y)/2; e=1 if b>y else -1
        P(net(r_),0,.2,(x,2.95),(x,y3),(x2,y3+(x2-x)),(x2,y-.3),(x2+.3,y),(v-t,y),(v,y+e*t),(v,b-e*t),(v+t,b),(end,b))
    P('5V0',0,.2,(2.95,.6),(BX3,.6)); via('5V0',*T((BX3,.6))); P('5V0',0,.2,(.6,2.95),(.6,4.595),(BX1,5.1)); via('5V0',*T((BX1,5.1)))      # PVCC（29 番と 20 番）
    P('5V0',1,.4,(BX3,.6),(BX3,3.95),(BX3-1.15,5.1),(BX1,5.1))
    P('5V0',0,.2,(2.2,-2.95),(2.2,-3.53),(1.8,-3.53),(1.8,-2.95))      # AVCC と DVCC は、となりどうしをつなぐ
    # 列（マイナス側）：光の下の端から内側 1 を回って、左の端子へ
    ys=[]; y=8.4
    while len(ys)<8:
        if okvia(*T((-BX2,y))) and (not ys or y-ys[-1]>=.8): ys.append(y)
        y+=.02
    ve=sg*((VY[15] if h=='A' else VY[0])-CY)
    for c,pn in zip(range(8),(10,9,8,7,6,4,3,2)):
        j=c if h=='A' else 7-c; n=d.swn(h,j); i=k0+j; y=-2.2+.4*(pn-1); xf=-3.75-.4*c; vx=sg*(d.viax(i)-CX); lv=ve+(0 if c==0 else .12+.42*c); xi=-2.4+.42*(7-c)
        P(n,0,.2,(-2.95,y),(xf+.3,y),(xf,y+.3),(xf,ys[c]-(-BX2-xf)),(-BX2,ys[c])) if -BX2-xf<.8 else P(n,0,.2,(-2.95,y),(xf+.3,y),(xf,y+.3),(xf,ys[c]-.5),(xf+.5,ys[c]),(-BX2,ys[c]))
        via(n,*T((-BX2,ys[c]))); P(n,1,.25,(-BX2,ys[c]),(xi-.3,ys[c]),(xi,ys[c]+.3),(xi,lv-.3),(xi+.3,lv),(vx,lv),(vx,ve)) if c else P(n,1,.25,(-BX2,ys[c]),(xi-.3,ys[c]),(xi,ys[c]+.3),(xi,lv-.3),(xi+.3,lv),(vx,lv))
    G=next(p for p in d.PARTS if p['ref']==('U4' if h=='A' else 'U5'))['pins']
    for pn in range(1,49):                                         # GND の端子は、腹の GND へまっすぐ
        if G[str(pn)]!='GND': continue
        u=(pn-1)%12*.4-2.2; m=max(-1.9,min(1.9,u)); P('GND',0,.2,*{0:((-2.95,u),(-2.35,u),(-1.9,m)),1:((u,2.95),(u,2.35),(m,1.9)),2:((2.95,-u),(2.35,-u),(1.9,-m)),3:((-u,-2.95),(-u,-2.35),(-m,-1.9))}[(pn-1)//12])
# ---- 保護の IC（U1）の GND：信号に囲まれるので、足のすぐ下で GND の面へ
_u=next(p for p in d.PARTS if p['ref']=='U1')['pos']; path('GND',0,.4,(_u[0],_u[1]-1.1),(_u[0],_u[1]+.02)); via('GND',_u[0],_u[1]+.02)
# ---- 腹に GND のある部品：下の GND の面へ
for p in q.PARTS:
    for a in p['g']['pads']:
        if (p['ref'],a['n']) in(('U4','49'),('U5','49'),('U3','41')):
            for x in GAPX:
                if abs(x-a['x'])>a['w']/2-.3: continue
                y=a['y']-a['h']/2+.35; last=-9
                while y<=a['y']+a['h']/2-.35:
                    if oky(y) and y-last>=.9: via('GND',x,y); last=y
                    y+=.05
if __name__=='__main__': print('線',len(SEG),'穴',len(VIA),'光の穴の y',[round(v-d.ledy(r),2) for r,v in enumerate(VY)])
