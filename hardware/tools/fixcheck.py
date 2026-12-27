# 決まりで引いた銅どうし、端子・穴とのすき間（0.15 mm 以上か）
import math, place as q, fixed as fx, design as d
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree
O=[]
for n,l,a,b,c,e,w in fx.SEG: O.append((n,1<<l,LineString([(a,b),(c,e)]).buffer(w/2),'線'))
for n,x,y in fx.VIA: O.append((n,15,Point(x,y).buffer(fx.VR),'ビア'))
for p in q.PARTS:
    for a in p['g']['pads']:
        s=Point(a['x'],a['y']).buffer(a['w']/2) if a['s']=='circle' else box(a['x']-a['w']/2,a['y']-a['h']/2,a['x']+a['w']/2,a['y']+a['h']/2)
        O.append((p['pins'].get(a['n']) if a['n'] else 'NPTH',15 if a['t']!='smd' else 8 if p['kind']=='CARD' else 1,s,p['ref']+'.'+a['n']))
T=STRtree([o[2] for o in O]); bad=[]; mn=9
for i,o in enumerate(O):
    for j in T.query(o[2].buffer(.2)):
        if j<=i: continue
        p=O[j]
        if o[0]==p[0] and o[0] is not None or not(o[1]&p[1]): continue
        if o[3][0].isupper() and p[3][0].isupper() and o[3].split('.')[0]==p[3].split('.')[0]!='X1': continue
        e=o[2].distance(p[2]); mn=min(mn,e)
        if e<.1495: c=o[2].intersection(p[2].buffer(.17)).centroid; bad.append((round(e,3),o[0],o[3],p[0],p[3],round(c.x,2),round(c.y,2)))
if __name__=='__main__': print('すき間の最小 %.3f mm、足りない所'%mn,len(bad)); [print(' ',b) for b in sorted(bad,key=str)[:40]]
