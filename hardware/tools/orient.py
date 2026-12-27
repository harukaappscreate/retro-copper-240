# 向きやつなぎを間違えると動かない部品を、できあがった基板のファイルから確かめる（座標は表から見た mm）
import pcbnew, design as d; b=pcbnew.LoadBoard('../'+d.NAME+'.kicad_pcb'); T=pcbnew.ToMM; F={f.GetReference():f for f in b.GetFootprints()}
def P(r,n): return [(round(T(a.GetPosition().x)-50,2),round(T(a.GetPosition().y)-40,2),a.GetNetname()) for a in F[r].Pads() if a.GetNumber()==str(n)]
ng=0
def ok(s,c):
    global ng; ng+=not c; print('OK ' if c else 'NG ',s)
n=lambda r,k:P(r,k)[0]; nets=lambda r,*k:[n(r,x)[2] for x in k]
ok('部品は全部、表にある',not any(f.IsFlipped() for f in F.values()))
v=[a for k in('A5','B5','A6','A7') for a in P('J1',k)]; sh=P('J1','S1'); ok('USB-C：差し込み口が上の縁（y=0）を向く。端子が内側',min(a[1] for a in v)>max(s[1] for s in sh)-.7 and min(s[1] for s in sh)<4)
ok('USB-C の D+ は A6 と B6、D- は A7 と B7',set(nets('J1','A6','B6'))=={'USB_DP'} and set(nets('J1','A7','B7'))=={'USB_DM'})
ok('CC1 と CC2 は、別々の 5.1k で GND へ',{n('R101',1)[2],n('R102',1)[2]}=={'CC1','CC2'} and n('R101',2)[2]==n('R102',2)[2]=='GND')
ok('保護のダイオード D901：1（カソード）が 5V0',nets('D901',1,2)==['5V0','GND']); ok('電源のランプ D902：1（カソード）が GND',n('D902',1)[2]=='GND')
ok('3.3 V：AP2112K の 1・3 が 5V0、2 が GND、5 が 3V3',nets('U2',1,2,3,5)==['5V0','GND','5V0','3V3'])
ok('増幅器 TLV9062：1 READ、2 SENSE、3 VMID、4 GND、5 VHALF、6 と 7 VMID、8 3V3',nets('U6',1,2,3,4,5,6,7,8)==['READ','SENSE','VMID','GND','VHALF','VMID','VMID','3V3'])
for j in range(3):
    r=f'U1{j+1}'; q=nets(r,15,1,2,3,4,5,6,7); ok(f'{r}（74HC595）：QA から QH が、段 {8*j+8} から {8*j+1}。10 と 16 が 3V3、8 と 13 が GND、SER と QH\' の順',q==[f'DRV{8*j+8-k}' for k in range(8)] and nets(r,10,16,8,13)==['3V3','3V3','GND','GND'] and nets(r,14)==['SR_DATA' if j==0 else f'SR_Q{j}'] and (j==2 or nets(r,9)==[f'SR_Q{j+1}']))
CH=[9,8,7,6,5,4,3,2,23,22,21,20,19,18,17,16]; bad=0      # CD74HC4067 の I0 から I15（TI の資料の番号）
for c,(k,a) in d.MUXMAP.items(): bad+=n(f'U2{k+1}',CH[a])[2]!=d.col(c)
ok('列 80 本：スイッチの番号と番地が、ファームウェアの表と同じ',bad==0 and all(nets(f'U2{k+1}',1,10,11,14,13,15,12,24)==['SENSE','SEL0','SEL1','SEL2','SEL3',f'NEN{k+1}','GND','3V3'] for k in range(5)))
S=[2,3,4,6,7,8,9,10,11,13,14,15]; C=[16,17,18,19,21,22,23,24,25,26,27,28,30,31,32,33]; bad=0
for r in range(16):
    for i in range(16):
        k,x=i//8,i%8; reg=(7-x)*16+15-r if k==0 else x*16+r; u=('U4','U5')[k]; t=f'D{r*16+i+1}'      # ファームウェアの register()
        bad+=n(t,1)[2]!=n(u,S[reg//16])[2] or n(t,2)[2]!=n(u,C[reg%16])[2] or abs((P(t,1)[0][0]+P(t,2)[0][0])/2-d.ledx(i))>.02 or abs(P(t,1)[0][1]-d.ledy(r))>.02
ok('光 256 個：場所と、駆動 IC の番号（ファームウェアの計算）が合う。1（カソード）が SW、2（アノード）が CS',bad==0)
ok('IS31FL3733：5・12・34・48・49 が GND、20・29・37・38 が 5V0、39 が 3V3。番地は 0x50 と 0x51',all(nets(u,5,12,34,48,49,20,29,37,38,39)==['GND']*5+['5V0']*4+['3V3'] for u in('U4','U5')) and nets('U4',43,44)==['GND','GND'] and nets('U5',43,44)==['I2C_SCL','GND'])
bad=0
for r in range(24): bad+=nets(f'R{r+1}',1,2)!=[f'DRV{r+1}',f'ROW{r+1}'] or P('X1',f'R{r+1}')[0][2]!=f'ROW{r+1}'
ok('段 24 本：抵抗をとおって、上から順に銅の段へ。見本の 2 段も',bad==0 and nets('R25',1,2)==['DRV_ONE','ROW_ONE'] and nets('R26',1,2)==['DRV_ZERO','ROW_ZERO'])
ok('3.3 V へ引く抵抗が GPIO 3・45・46 の線にない（つないでいない）',all(d.GPIO[g] is None for g in(3,45,46)))
print('NG',ng)
