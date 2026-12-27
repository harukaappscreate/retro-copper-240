# 白い印刷。表は盤の枠と文字、裏は 1 列ごとの 16 進数と説明
INK=[]; INKB=[]
def T(s,x,y,h,anchor='c'): INK.append(dots(s,x,y,h,anchor))
def TB(s,x,y,h,anchor='c'): INKB.append(dots(s,x,y,h,anchor,True))
D=design
fx0,fx1,fy0,fy1=D.ledx(0)-2.3,D.ledx(15)+2.3,D.ledy(0)-1.75,D.ledy(15)+1.75      # 光の枠
for a in((fx0,fy0,fx1,fy0),(fx1,fy0,fx1,fy1),(fx1,fy1,fx0,fy1),(fx0,fy1,fx0,fy0)): line(*a,FS,.3)
T(D.TITLE,BW/2,79.55,2.3); T('THE GAME IS IN THE COPPER ON THE BACK',BW/2+2,8.3,1.3)
R_={p['ref']:p for p in place.PARTS}
for ref,s in(('SW1','LEFT'),('SW2','RIGHT'),('SW3','START')): T(s,R_[ref]['pos'][0],R_[ref]['pos'][1]-6.0,1.7)
T('BOOT',39.0,24.7,1.1); T('EN',39.0,32.7,1.1); T('5V OK',39.7,12.3,1.1); T('5V',58.4,26.0,1.1); T('READ',33.6,60.9,1.1)
for ref,s in(('TP2','3V3'),('TP3','GND'),('TP4','TX'),('TP5','RX')): T(s,R_[ref]['pos'][0]+1.5,R_[ref]['pos'][1]-.55,1.1,'l')
for g in INK: geo(g,FS)
# 裏：1 バイトの 16 進数（3 x 5 の小さな字）
G5={'0':'75557','1':'26227','2':'71747','3':'71717','4':'55711','5':'74717','6':'74757','7':'71122','8':'75757','9':'75717','A':'75755','B':'65656','C':'74447','D':'65556','E':'74647','F':'74644'}
def small(s,x,y,u):                        # 裏から読む向き。x はまん中
    w=(len(s)*4-1)*u; o=[]
    for k,ch in enumerate(s):
        for r_,q in enumerate(G5[ch]):
            for c in range(3):
                if int(q)>>(2-c)&1: a=-w/2+(k*4+c)*u; o.append(sbox(x-a-u-.002,y+r_*u-.002,x-a+.002,y+(r_+1)*u+.002))
    return unary_union(o)
for g_ in range(3):
    for c in range(80): INKB.append(small('%02X'%D.GAME[g_*80+c],D.colx(c),D.GY0-1.28+D.GH*g_,.21))
# 切ってもよいマス：枠と、となりの空いたマスに字
def spot(c,r_):                            # 四角の無いとなり
    for dc,dr in((1,0),(-1,0),(1,1),(-1,1),(1,-1),(-1,-1),(2,0),(-2,0)):
        a,q=c+dc,r_+dr
        if 0<=a<80 and r_//8*8<=q<r_//8*8+8 and not D.bit(q,a): return a,q
for k,(name,by,q) in enumerate(D.CUTS):
    c,r_=by%80,by//80*8+q; assert D.bit(r_,c); x,y=D.colx(c),D.celly(r_); w,t,u=.93,-.28,2.27
    for a in((x-w,y+t,x+w,y+t),(x+w,y+t,x+w,y+u),(x+w,y+u,x-w,y+u),(x-w,y+u,x-w,y+t)): line(*a,BS,.15)
    a,q=spot(c,r_); TB('ABCD'[k],D.colx(a),D.celly(q)+.35,1.2)
TB(D.TITLE,112,1.0,2.2)
TB('THIS COPPER IS THE GAME. 1 SQUARE = 1 BIT, 1 COLUMN = 1 BYTE, HIGHEST BIT ON TOP, IN HEX ABOVE.',112,4.4,1.1)
TB('NO CHIP ON THE BOARD HOLDS IT. IN THE 1960S, SOME COMPUTERS KEPT MICROCODE IN COPPER CARDS.',112,6.35,1.1)
TB('CUT THE NECK UNDER A MARKED SQUARE:  '+'   '.join('ABCD'[k]+' '+n for k,(n,_,_) in enumerate(D.CUTS)),BW/2,79.3,1.1)
TB(f'REV {D.REV}  2026  MIT  GITHUB.COM/HARUKAAPPSCREATE   DO NOT LAY IT ON METAL',BW/2+10,81.0,1.1)
t=pcbnew.PCB_TEXT(b); t.SetText('WayWayWay'); t.SetLayer(BS); t.SetMirrored(True); t.SetTextSize(VECTOR2I(MM(1.1),MM(1.1))); t.SetTextThickness(MM(.16)); t.SetPosition(V(40,81.6)); b.Add(t)      # PCBWay が製造番号をここへ入れる
for g in INKB: geo(g,BS)
