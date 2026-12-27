# できた基板を design.py と突き合わせる＋電源の線の太さを見る
import pcbnew,math,collections,design as d
b=pcbnew.LoadBoard('../'+d.NAME+'.kicad_pcb'); T=pcbnew.ToMM
want={(p['ref'],k):n for p in d.PARTS for k,n in p['pins'].items()}; bad=0; cnt=0
fps={f.GetReference():f for f in b.GetFootprints()}
for p in d.PARTS:
    for a in fps[p['ref']].Pads():
        if a.GetNumber()=='' : continue
        cnt+=1; n=a.GetNetname(); 
        if (want.get((p['ref'],a.GetNumber())) or '')!=n: bad+=1; print('違い',p['ref'],a.GetNumber(),n)
print('基板のパッド',cnt,'設計との違い',bad,'部品',len(fps))

L=collections.defaultdict(lambda:collections.Counter()); v=collections.Counter(); vn=collections.Counter()
for t in b.GetTracks():
    if t.Type()==pcbnew.PCB_VIA_T: v['via']+=1; vn[t.GetNetname()]+=1
    else: L[t.GetNetname()][round(T(t.GetWidth()),2)]+=T(t.GetLength())
for n in('VBUS','5V0','3V3','USB_DP','USB_DM','GND','SENSE','READ','SEL0','I2C_SCL'): print(n,{k:round(x,1) for k,x in sorted(L[n].items())},'via',vn[n])
print('ビア',v['via'],'線の合計 %.0f mm'%sum(sum(c.values()) for c in L.values()))

# 銅のゲーム：できた基板の裏のパッドを読んで、240 バイトに戻す
P0=[a for a in fps['X1'].Pads() if a.IsOnLayer(pcbnew.B_Cu) and a.GetAttribute()==pcbnew.PAD_ATTRIB_SMD]; got=bytearray(240)
for a in P0:
    x,y=T(a.GetPosition().x)-50,T(a.GetPosition().y)-40; c=round((d.BW-d.P0-x)/d.PC)
    for r in range(24):
        if abs(y-d.celly(r)-d.PADH/2)<.01: got[(r//8)*80+c]|=128>>r%8
print('裏の銅から読んだ 240 バイトがゲームと同じ',bytes(got)==d.GAME,'四角',len(P0),'（うち見本の段 80）')
