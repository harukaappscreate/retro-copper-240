# 決まりで引いた分の残りを自動で配線するための入力を作る。使えるのは表と内側 1。穴は、裏の四角と読み取り線の間だけ
import json, math
import place as q, fixed as fx, design as d
from collections import defaultdict
from shapely.geometry import LineString, Point, box
PARTS=q.PARTS; BW,BH=d.BW,d.BH; PLANE={'GND'}
CL={'VBUS':3,'5V0':2,'3V3':2,'GND':2}
names=sorted({n for p in PARTS for n in p['pins'].values() if n}); nid={n:i for i,n in enumerate(names)}
K=[]   # 物：kind a b c d r mask tr vi clr net
def obj(kind,a,b,c,e,r,mask,tr,vi,clr,net=-1): K.append((kind,a,b,c,e,r,mask,int(tr),int(vi),clr,net))
for b in((-10,-10,BW+10,0),(-10,-10,0,BH+10),(BW,-10,BW+10,BH+10),(-10,BH,BW+10,BH+10)): obj(0,*b,0,3,1,1,.4)
for x,y in((0,0),(0,BH),(BW,BH)): obj(0,x-1.5,y-1.5,x+1.5,y+1.5,0,3,1,1,0)
for k in range(13): t=k/12; obj(1,BW-d.CUT[0]*(1-t),d.CUT[1]*t,0,0,.05,3,1,1,.55)      # 切り角
for x,y in d.HOLES: obj(1,x,y,0,0,2.5,1,1,0,.1); obj(1,x,y,0,0,1.35,3,1,1,.35)
for x,y in d.FID: obj(1,x,y,0,0,1.0,1,1,1,.2)
# 裏の四角・線、内側 2 の読み取り線：穴だけの障害物
E=.0
for c in range(80): x=d.colx(c); obj(0,x-d.STRIP/2,d.SY0,x+d.STRIP/2,d.SVY+.25,0,1,0,1,.15)
for r in range(25):
    y=d.celly(r) if r<24 else d.ONEY
    for c in range(80):
        if r==24 or d.bit(r,c): x=d.colx(c); obj(0,x-d.PADW/2,y,x+d.PADW/2,y+d.PADH,0,1,0,1,.15)
for n,l,x0,y0,x1,y1,w in fx.SEG:
    if l==3 and abs(x1-x0)>5: obj(2,x0,y0,x1,y1,w/2,1,0,1,.15)
PRE=[]; pads=[]; units=[]; bynet=defaultdict(list); grp=defaultdict(list)
def pad(n,mask,s,cx,cy,md,smd,cl): pads.append((nid[n] if n else -1,mask,*s,cx,cy,md,smd,cl)); return len(pads)-1
for n,l,x0,y0,x1,y1,w in fx.SEG:
    if l>1: continue
    grp[n].append(pad(n,1<<l,(2,x0,y0,x1,y1,w/2),(x0+x1)/2,(y0+y1)/2,w,0,1 if w<.35 else 2))
for n,x,y in fx.VIA: PRE.append((x,y,n)); grp[n].append(pad(n,3,(1,x,y,0,0,.25),x,y,.5,0,2)); obj(1,x,y,0,0,0,3,0,1,.3)
for p in PARTS:
    if p['kind']=='HOLE': continue
    for a in p['g']['pads']:
        if p['kind']=='CARD' and a['t']=='smd': continue
        mask=1; w,h=a['w'],a['h']; md=min(w,h)
        if a['t']=='np_thru_hole': obj(1,a['x'],a['y'],0,0,w/2,3,1,1,.27); continue
        if a['t']!='smd': mask=3
        n=p['pins'].get(a['n'])
        if a['s']=='circle': s=(1,a['x'],a['y'],0,0,w/2)
        elif a['s']=='oval': r=md/2; s=(2,a['x']-(w/2-r),a['y']-(h/2-r),a['x']+(w/2-r),a['y']+(h/2-r),r)
        else: s=(0,a['x']-w/2,a['y']-h/2,a['x']+w/2,a['y']+h/2,0)
        cl=3 if md>=.95 else 2 if md>=.45 else 1 if md>=.29 else 0
        i=pad(n,mask,s,a['x'],a['y'],md,int(a['t']=='smd'),cl)
        if p['kind']=='CARD': obj(1,a['x'],a['y'],0,0,0,3,0,1,.3)
        if not n: continue
        if n in PLANE:
            if a['t']!='smd' or p['ref'] in('U4','U5') or (p['ref'],a['n'])==('U1','2') or (p['ref'],a['n'])==('U3','41'): continue
            units.append((nid[n],1,CL[n],0 if p['kind'] in('IC','USB','S3') else 5,[i],[]))
        else: bynet[n].append(i)
crit={'USB_DP':-5,'USB_DM':-5,'VBUS':-6,'CC1':-3,'CC2':-3}
def comps(ids):
    G=[]; par=list(range(len(ids)))
    for i in ids: _,m,k,a,b,c,e,rr=pads[i][:8]; G.append((m,box(a,b,c,e) if k==0 else Point(a,b).buffer(rr) if k==1 else LineString([(a,b),(c,e)]).buffer(rr)))
    def f(i):
        while par[i]!=i: i=par[i]
        return i
    for i in range(len(ids)):
        for j in range(i):
            if f(i)!=f(j) and G[i][0]&G[j][0] and G[i][1].distance(G[j][1])<1e-3: par[f(i)]=f(j)
    o=defaultdict(list); [o[f(k)].append(ids[k]) for k in range(len(ids))]; return sorted(o.values(),key=len,reverse=True)
one=[]
for n in sorted(set(bynet)|{g for g in grp if g not in PLANE}):
    v=bynet[n]; g=grp.get(n,[])
    if g and not v: continue
    if g:
        cc=comps(g+v); g=max(cc,key=lambda c:sum(pads[i][1]!=1 for i in c)); w=[]
        for c in cc:
            k=[i for i in c if i in v]
            if c is not g and k: w.append(max([i for i in c if pads[i][1]==3 and pads[i][2]==1] or k,key=lambda i:pads[i][12]))      # 穴があれば、そこへつなぐ
        v=w
        if not v: continue
    if not v or len(v)+(1 if g else 0)<2: one.append(n); continue
    pts=[pads[i][8:10] for i in v]; L=max(a[0] for a in pts)-min(a[0] for a in pts)+max(a[1] for a in pts)-min(a[1] for a in pts)
    units.append((nid[n],0,CL.get(n,0),crit.get(n,10+L/10),v,g))
with open('/tmp/route.in','w') as f:
    f.write(f'{BW} {BH} {len(names)}\n{len(K)}\n'); [f.write(' '.join(f'{x:g}' for x in k)+'\n') for k in K]
    f.write(f'{len(pads)}\n'); [f.write(' '.join(f'{x:.6g}' for x in k)+'\n') for k in pads]
    f.write(f'{len(units)}\n'); [f.write(f'{a} {b} {c} {e:g} {len(v)} '+' '.join(map(str,v))+f' {len(g)} '+' '.join(map(str,g))+'\n') for a,b,c,e,v,g in units]
    f.write(f"0\n{nid['5V0']} {nid['3V3']}\n0\n")
json.dump(dict(names=names,pre=PRE),open('/tmp/route.json','w'))
if __name__=='__main__': print('物',len(K),'端子',len(pads),'まとまり',len(units),'1 点だけ',one)
