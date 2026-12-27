# ベタを塗り、GND の面が 1 つながりになるまで、表と内側 1 をつなぐ穴を足し、ルール検査（KiCad 7 の Python から）をかける
import pcbnew,sys,re,collections,design as d,fixed as fx
from shapely.geometry import Polygon,Point
from shapely.strtree import STRtree
T=pcbnew.ToMM; MM=pcbnew.FromMM; p='../'+d.NAME+'.kicad_pcb'; F,I=pcbnew.F_Cu,pcbnew.In1_Cu
def polys(b,ly):
    o=[]
    for z in b.Zones():
        if z.GetLayer()!=ly or z.GetNetname()!='GND': continue
        ps=z.GetFilledPolysList(ly)
        for i in range(ps.OutlineCount()): c=ps.Outline(i); o.append(Polygon([(T(c.CPoint(k).x)-50,T(c.CPoint(k).y)-40) for k in range(c.PointCount())]).buffer(0))
    return o
for turn in range(8):
    b=pcbnew.LoadBoard(p); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); PF,PI=polys(b,F),polys(b,I); A=PF+PI; par=list(range(len(A)))
    def f(i):
        while par[i]!=i: i=par[i]
        return i
    gone=0; V=[]
    for t in list(b.GetTracks()):
        if t.Type()==pcbnew.PCB_VIA_T: x,y=T(t.GetPosition().x)-50,T(t.GetPosition().y)-40; V.append((x,y,t.GetNetname(),t))
    H=[Point(x,y).buffer(.25) for x,y,n,t in V]+[Point(T(a.GetPosition().x)-50,T(a.GetPosition().y)-40).buffer(max(T(a.GetSize().x),T(a.GetSize().y))/2) for q in b.GetFootprints() for a in q.Pads() if a.GetDrillSize().x>0]
    for x,y,n,t in V:
        if n!='GND': continue
        q=Point(x,y).buffer(.2); a=[i for i,g in enumerate(A) if g.intersects(q)]
        for i in a[1:]: par[f(i)]=f(a[0])
        if not any(i<len(PF) for i in a) or not any(i>=len(PF) for i in a): b.Remove(t); gone+=1
    for fpt in b.GetFootprints():
        for a in fpt.Pads():
            if a.GetNetname()=='GND' and a.GetDrillSize().x>0: q=Point(T(a.GetPosition().x)-50,T(a.GetPosition().y)-40).buffer(max(T(a.GetSize().x),T(a.GetSize().y))/2+.05); i=[k for k,g in enumerate(A) if g.intersects(q)]; [par.__setitem__(f(k),f(i[0])) for k in i[1:]]
    root=collections.Counter(); [root.update({f(i):g.area}) for i,g in enumerate(A)]; main=root.most_common(1)[0][0]; new=0; tr=STRtree(H); E=[g.buffer(-.26) for g in A]
    for i,g in enumerate(A):
        if f(i)==f(main): continue
        x0,y0,x1,y1=g.bounds; best=None
        for x in [v for v in fx.GAPX if x0<v<x1]+[x0+.3*k for k in range(int((x1-x0)/.3)+1)]:
            y=y0
            while y<y1:
                q=Point(x,y); y+=.1
                if not fx.okvia(x,y-.1) or not E[i].contains(q): continue
                j=[k for k in(range(len(PF),len(A)) if i<len(PF) else range(len(PF))) if E[k].contains(q)]
                if not j or any(H[k].distance(q)<.45 for k in tr.query(q.buffer(.5))): continue
                s=(f(j[0])==f(main),E[i].boundary.distance(q))
                if best is None or s>best[0]: best=(s,x,y-.1,j[0])
        if best: v=pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(50+round(best[1],3)),MM(40+round(best[2],3)))); v.SetDrill(MM(.2)); v.SetWidth(MM(.5)); v.SetNet(b.FindNet('GND')); b.Add(v); par[f(i)]=f(best[3]); new+=1
        else: print('つなげない GND の島',ly_ if 0 else ('表' if i<len(PF) else '内側 1'),'%.2f mm2'%g.area,[round(q,1) for q in g.bounds])
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(p); print('GND：足した穴',new,'取った穴',gone)
    if not new and not gone: break
for turn in range(6):          # 自動配線が残した、行き止まりの短い線を取る
    b=pcbnew.LoadBoard(p); pcbnew.WriteDRCReport(b,'/tmp/drc.txt',pcbnew.EDA_UNITS_MILLIMETRES,True); n=0
    for m in re.finditer(r'\[track_dangling\].*?\n.*?\n\s+@\((\S+) mm, (\S+) mm\): Track \[(\S+)\] on (\S+), length (\S+) mm',open('/tmp/drc.txt').read()):
        for t in list(b.GetTracks()):
            if t.Type()!=pcbnew.PCB_VIA_T and t.GetNetname()==m[3] and abs(T(t.GetLength())-float(m[5]))<.002 and float(m[5])<1 and any(abs(T(e.x)-float(m[1]))<.002 and abs(T(e.y)-float(m[2]))<.002 for e in(t.GetStart(),t.GetEnd())): b.Remove(t); n+=1; break
    if not n: break
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(p); print('行き止まりの線を取った',n)
b=pcbnew.LoadBoard(p); pcbnew.WriteDRCReport(b,'/tmp/drc.txt',pcbnew.EDA_UNITS_MILLIMETRES,True)
s=open('/tmp/drc.txt').read(); c=collections.Counter(re.findall(r'^\[(\w+)\]',s,re.M)); print(dict(c)); print(re.findall(r'\*\* Found.*',s))
