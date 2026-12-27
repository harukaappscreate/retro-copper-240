# ゲームが裏の銅に入っているカード：部品とつながりの「正」。回路図・配置・点検はすべてここから作る
# 寸法は表から見た mm、左上が 0,0。電源・USB-C・ESP32-S3・LED の駆動 IC は RETRO GIANT 68K / RETRO FLIPSIDE 64（自作）の回路から
import json, os
HERE=os.path.dirname(os.path.abspath(__file__)); GAME=open(HERE+'/../../game/bricks.bin','rb').read(); GAME+=bytes(240-len(GAME)); assert len(GAME)==240
NAME='retro-copper-240'; TITLE='RETRO COPPER 240'; DATE='2026-12-28'; REV='0.1'; L='CopperParts'
R3='Resistor_SMD:R_0603_1608Metric'; C3='Capacitor_SMD:C_0603_1608Metric'; C8='Capacitor_SMD:C_0805_2012Metric'
S5='Package_TO_SOT_SMD:SOT-23-5'; S6='Package_TO_SOT_SMD:SOT-23-6'
PARTS=[]; _n={}; _g=['']
def G(t): _g[0]=t
def add(pre,lib,sym,val,fp,pins,block,pos=None,rot=0,side='F',kind=None,mpn='',ref=None,note='',nobom=False,cell=None):
    if not ref: _n[pre]=_n.get(pre,100 if pre in 'RC' else 0)+1; ref=f'{pre}{_n[pre]}'
    PARTS.append(dict(ref=ref,lib=lib,sym=sym,value=val,fp=fp,pins={str(k):v for k,v in pins.items()},block=block,pos=pos,rot=rot,near=None,side=side,kind=kind or pre,mpn=mpn,note=note,nobom=nobom,grp=_g[0],cell=cell)); return ref
RM={'1k':'RC0603FR-071KL','10k':'RC0603FR-0710KL','5.1k':'RC0603FR-075K1L','330R':'RC0603FR-07330RL','220R':'RC0603FR-07220RL','2.2k':'RC0603FR-072K2L','100k':'RC0603FR-07100KL','68k':'RC0603FR-0768KL','2.2M':'RC0603FR-072M2L'}
CM={'100n':('C0603C104K4RACTU',C3),'1u':('CL10B105KA8NNNC',C3),'10u 10V':('CC0805KRX5R6BB106',C8),'10p C0G':('C0603C100J5GACTU',C3)}
def R(v,a,b,bl,pos,rot=0,ref=None): return add('R','Device','R',v,R3,{1:a,2:b},bl,pos,rot,mpn=RM[v],ref=ref)
def C(v,a,bl,pos,rot=0,b='GND',ref=None): return add('C','Device','C',v,CM[v][1],{1:a,2:b},bl,pos,rot,mpn=CM[v][0],ref=ref)

# ---- カードの寸法：80 列のパンチカードと同じ大きさ、同じ列の間隔（0.087 インチ）、同じ切り角
BW,BH=187.325,82.55; RAD=3.0; CUT=(6.35,11.0)
P0,PC=6.3754,2.2098                                        # 1 列目のまん中と、列の間隔
colx=lambda c:BW-(P0+PC*c)                                 # c=0..79 は裏から見て左から。表から見ると右から
GY0,GH,RP=9.65,22.0,2.6                                    # 8 段の組のいちばん上、組の間隔、段の間隔
celly=lambda r:GY0+GH*(r//8)+RP*(r%8)                      # r=0..23、四角の上の端
PADW,PADH,NECK,SPW=1.40,1.85,.2,.25                        # 四角の幅・高さ、首の長さ、横の線の太さ
spiney=lambda r:celly(r)+PADH+NECK+SPW/2
ONEPAD=(4.4,76.625); ZEROPAD=(5.05,77.18)
ONEY=74.45; ONESP=ONEY+PADH+NECK+SPW/2; ZEROSP=77.18       # 見本：全部 1 の段と、全部 0 の段（線だけ）
STRIP=1.36; SY0,SY1,SVY=9.4,78.4,78.4                      # 読み取り線（内側 2）の幅、上下、表へ上がる穴
bit=lambda r,c:GAME[(r//8)*80+c]>>(7-r%8)&1                # 80 バイトずつ 3 組。1 列が 1 バイト、上が 7 ビット目
HOLES=((3.6,3.6),(3.6,78.95),(BW-3.6,78.95),(BW-10.2,3.9))
row=lambda r:f'ROW{r+1}'; col=lambda c:f'COL{c+1}'

# ==== 電源 ====
K='PWR'
G('USB-C input (5 V): ESD, PTC and surge protection. The board has no battery')
add('J','Connector','USB_C_Receptacle_USB2.0_16P','USB-C','Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',
    {**{a:'GND' for a in('A1','A12','B1','B12','S1')},**{a:'VBUS' for a in('A4','A9','B4','B9')},'A5':'CC1','B5':'CC2','A6':'USB_DP','B6':'USB_DP','A7':'USB_DM','B7':'USB_DM','A8':None,'B8':None},K,pos=(47.257,3.6),rot=180,kind='USB',mpn='USB4105-GF-A')
R('5.1k','CC1','GND',K,(51.657,10.3)); R('5.1k','CC2','GND',K,(42.857,10.3),180)
add('U','Power_Protection','USBLC6-2SC6','USBLC6-2SC6',S6,{1:'USB_DP',6:'USB_DP',3:'USB_DM',4:'USB_DM',2:'GND',5:'VBUS'},K,pos=(47.257,12.4),rot=270,kind='IC',mpn='USBLC6-2SC6')
add('F','Device','Polyfuse','PTC 1.1A 16V','Fuse:Fuse_1812_4532Metric',{1:'VBUS',2:'5V0'},K,pos=(53.657,13.9),kind='F',mpn='MF-MSMF110/16X-2')
add('D','Diode','SMF5V0A','SMF5.0A','Diode_SMD:D_SMF',{1:'5V0',2:'GND'},K,pos=(57.657,18.6),rot=270,kind='DP',mpn='SMF5.0A',ref='D901')
C('10u 10V','5V0',K,(54.457,18.2),270)
G('3.3 V')
add('U','Regulator_Linear','AP2112K-3.3','AP2112K-3.3',S5,{1:'5V0',2:'GND',3:'5V0',4:None,5:'3V3'},K,pos=(47.257,18.6),rot=180,kind='IC',mpn='AP2112K-3.3TRG1')
C('1u','5V0',K,(51.057,18.6),270); C('10u 10V','3V3',K,(43.457,18.9),270)
G('Power lamp')
add('D','Device','LED','green 0603','CopperParts:LED_0603_green',{2:'PWR_A',1:'GND'},K,pos=(39.857,14.4),rot=180,kind='LAMP',mpn='LTST-C191TGKT',ref='D902'); R('1k','5V0','PWR_A',K,(43.257,14.4),180)

# ==== 頭脳 ====
K='MCU'; S3=(20.4,18.6)
GPIO={0:'BOOT',4:'READ',5:'BTN_LEFT',6:'SEL0',7:'SEL1',15:'SEL2',16:'SEL3',17:'NEN1',18:'NEN2',8:'NEN3',9:'NEN4',10:'NEN5',11:'I2C_SDA',12:'I2C_SCL',13:'LED_SDB',14:'SR_DATA',21:'SR_CLK',47:'SR_LATCH',48:'DRV_ONE',38:'DRV_ZERO',
 39:'BTN_START',40:'BTN_RIGHT',41:'BUZ_A',42:'BUZ_B',19:'USB_DM',20:'USB_DP',43:'UART_TX',44:'UART_RX',**{g:None for g in(1,2,3,35,36,37,45,46)}}
S3PIN={4:4,5:5,6:6,7:7,8:15,9:16,10:17,11:18,12:8,13:19,14:20,15:3,16:46,17:9,18:10,19:11,20:12,21:13,22:14,23:21,24:47,25:48,26:45,27:0,28:35,29:36,30:37,31:38,32:39,33:40,34:41,35:42,36:44,37:43,38:2,39:1}
G('ESP32-S3 (GPIO 35-37 are used inside the module by the PSRAM). No radio is used. It holds a CHIP-8 interpreter, not the game')
add('U','RF_Module','ESP32-S3-WROOM-1','ESP32-S3-WROOM-1-N16R8','CopperParts:ESP32-S3-WROOM-1_no_radio',{1:'GND',40:'GND',41:'GND',2:'3V3',3:'EN',**{p:GPIO[g] for p,g in S3PIN.items()}},K,pos=S3,rot=90,kind='S3',mpn='ESP32-S3-WROOM-1-N16R8')
C('10u 10V','3V3',K,(11.6,31.4),0); C('100n','3V3',K,(16.3,30.2),270)
R('10k','3V3','EN',K,(6.6,30.9),0); C('1u','EN',K,(12.0,33.8),0); R('10k','3V3','BOOT',K,(33.0,6.6),0)
G('BOOT and EN (only to write the first firmware). Test points')
for n,p in(('BOOT',(39.0,29.0)),('EN',(39.0,37.0))): add('SW','Switch','SW_Push',n,'Button_Switch_SMD:SW_SPST_TL3342',{1:n,2:'GND'},K,pos=p,kind='TACT',mpn='TL3342F160QG',ref={'BOOT':'SW901','EN':'SW902'}[n])
for n,p in(('5V0',(58.4,24.4)),('3V3',(4.6,38.0)),('GND',(4.6,41.6)),('UART_TX',(4.6,45.2)),('UART_RX',(4.6,48.8)),('READ',(33.6,59.4))): add('TP','Connector','TestPoint',n,'TestPoint:TestPoint_Pad_D1.5mm',{1:n},K,pos=p,kind='TP',nobom=True)
G('I2C pull-ups and the shutdown line of the LED drivers')
R('2.2k','3V3','I2C_SDA',K,(46.0,30.4),0); R('2.2k','3V3','I2C_SCL',K,(46.0,32.2),0); R('100k','LED_SDB','GND',K,(46.0,34.0),0)

# ==== 銅 ====
K='COPPER'
G('The copper itself: 24 rows and 80 columns of squares on the back, 240 bytes. A square makes 0.5 pF between its row and its column. Two more rows are samples of 1 and of 0')
add('X',L,'CopperCard','240 bytes','CopperParts:CopperCard_240',{**{f'R{r+1}':row(r) for r in range(24)},'ONE':'ROW_ONE','ZERO':'ROW_ZERO',**{f'C{c+1}':col(c) for c in range(80)}},K,pos=(0,0),kind='CARD',nobom=True)
G('Row drivers: one row at a time goes up and down. 330 ohm, because the squares on the back can be touched')
SRY=[celly(8*j+3)+2.2-(.8 if j==2 else 0) for j in range(3)]
for j in range(3):
    o={15:7,1:6,2:5,3:4,4:3,5:2,6:1,7:0}                   # 端子 -> 組の中の段（上から）。右の列が上から 7..1
    add('U','74xx','74HC595','74HC595','Package_SO:TSSOP-16_4.4x5mm_P0.65mm',{8:'GND',16:'3V3',10:'3V3',13:'GND',11:'SR_CLK',12:'SR_LATCH',14:'SR_DATA' if j==0 else f'SR_Q{j}',9:f'SR_Q{j+1}' if j<2 else None,**{p:f'DRV{8*j+k+1}' for p,k in o.items()}},K,pos=(171.0,SRY[j]),rot=180,kind='IC',mpn='SN74HC595PWR',ref=f'U1{j+1}')
    C('100n','3V3',K,(165.4,SRY[j]-(0 if j!=1 else 4.4)),90)
for r in range(24): R('330R',f'DRV{r+1}',row(r),K,(179.0,spiney(r)),0,ref=f'R{r+1}')
R('330R','DRV_ONE','ROW_ONE',K,(3.0,73.4),270,ref='R25'); R('330R','DRV_ZERO','ROW_ZERO',K,(4.7,73.4),270,ref='R26')      # 見本の 2 段だけは、左の端から
G('Column switches: 80 columns to one line')
MUXX=[P0+PC*(16*k+7.5) for k in range(5)]; MUXY=70.9
CHPIN={0:9,1:8,2:7,3:6,4:5,5:4,6:3,7:2,8:23,9:22,10:21,11:20,12:19,13:18,14:17,15:16}      # 番地 -> 端子
FPIN=[20,21,22,23,2,3,4,5,6,7,8,9,16,17,18,19]             # 表から見て左からの列 -> 端子（交わらない順）
MUXMAP={}                                                  # 裏の列 c -> (スイッチ, 番地)
for k in range(5):
    pins={1:'SENSE',24:'3V3',12:'GND',10:'SEL0',11:'SEL1',14:'SEL2',13:'SEL3',15:f'NEN{k+1}'}
    for i,p in enumerate(FPIN): c=79-(16*k+i); pins[p]=col(c); MUXMAP[c]=(k,next(a for a,q in CHPIN.items() if q==p))
    add('U','74xx','CD74HC4067SM','CD74HC4067','Package_SO:SSOP-24_5.3x8.2mm_P0.65mm',pins,K,pos=(MUXX[k],MUXY),rot=90,kind='IC',mpn='CD74HC4067SM96',ref=f'U2{k+1}')
    C('100n','3V3',K,(MUXX[k]-6.6,MUXY-1.0),90)
G('Charge amplifier: holds the line still and turns 0.5 pF into about 0.3 V. The other half makes 1.65 V')
AX,AY=41.0,59.6
add('U',L,'TLV9062','TLV9062','Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',{1:'READ',2:'SENSE',3:'VMID',4:'GND',5:'VHALF',6:'VMID',7:'VMID',8:'3V3'},K,pos=(AX,AY),rot=0,kind='IC',mpn='TLV9062IDR',ref='U6')
C('10p C0G','READ',K,(AX-5.2,AY+4.3),0,b='SENSE'); R('2.2M','READ','SENSE',K,(AX-5.2,AY+6.0),0)
R('10k','3V3','VHALF',K,(AX+5.6,AY+4.4),180); R('10k','VHALF','GND',K,(AX+5.6,AY+6.1),180); C('100n','VHALF',K,(AX+5.4,AY+1.6),270); C('100n','3V3',K,(AX+5.4,AY-2.3),90)

# ==== 16 x 16 の光 ====
MPX=1.5*PC; MX,MY=BW/2-7.5*MPX,13.4                        # 列の間隔はカードの列の 1.5 倍：下に穴を通せる所と、いつも同じ位置で合う
ledx=lambda i:MX+MPX*i; ledy=lambda r:MY+MPX*r
def side(i): u=(i-7.5)*1.5; f=u-round(u); return -1 if f>0 else 1      # カソードの側（穴を通せる所の側）
viax=lambda i:BW/2+PC*round((i-7.5)*1.5)
DRVP={'A':(P0+PC*22,37.7),'B':(BW-P0-PC*22,37.7)}       # 腹の下に、GND の穴が 2 列入る所
SWP=[2,3,4,6,7,8,9,10,11,13,14,15]; CSP=[16,17,18,19,21,22,23,24,25,26,27,28,30,31,32,33]
csn=lambda h,r:f'CS{h}{16-r if h=="A" else r+1}'; swn=lambda h,j:f'SW{h}{8-j if h=="A" else j+1}'       # 段 r（0-15）、半分の中の列 j（0-7）。線が交わらない順
for k,h in enumerate('AB'):
    K='LIGHT'+h; at=DRVP[h]; s=1 if h=='A' else -1
    G(f'LED driver {h}: the {"left" if h=="A" else "right"} half of the lights')
    add('U','Driver_LED','IS31FL3733-QF','IS31FL3733B-QFLS4','CopperParts:QFN-48_6x6mm_P0.4mm_EP4.2mm',{1:None,36:None,5:'GND',12:'GND',34:'GND',48:'GND',49:'GND',20:'5V0',29:'5V0',37:'5V0',38:'5V0',39:'3V3',40:None,45:None,
        35:'REXT_'+h,41:'I2C_SDA',42:'I2C_SCL',43:'I2C_SCL' if k else 'GND',44:'GND',46:'LED_SDB',47:'GND',**{SWP[q]:(f'SW{h}{q+1}' if q<8 else None) for q in range(12)},**{CSP[q]:f'CS{h}{q+1}' for q in range(16)}},K,pos=at,rot=0 if h=='A' else 180,kind='IC',mpn='IS31FL3733B-QFLS4-TR',note='I2C 0x51' if k else 'I2C 0x50',ref='U4' if h=='A' else 'U5')
    q=lambda x,y:(at[0]+s*x,at[1]+s*y)
    Q=lambda t:(t+(0 if h=='A' else 180))%360
    R('68k','REXT_'+h,'GND',K,q(3.97,-5.6),Q(90))
    C('100n','5V0',K,q(2.5,-5.6),Q(90)); C('100n','3V3',K,q(1.03,-5.6),Q(90)); C('10u 10V','5V0',K,q(2.0,-8.6),Q(0))
    C('100n','5V0',K,q(-9.0,6.6),Q(0)); C('10u 10V','5V0',K,q(-9.0,8.6),Q(0))
    G(f'The {"left" if h=="A" else "right"} half: 8 columns of 16 lights')
    for r in range(16):
        for j in range(8):
            i=8*k+j; add('D','Device','LED','red 0603','CopperParts:LED_0603_red',{2:csn(h,r),1:swn(h,j)},K,pos=(ledx(i),ledy(r)),rot=180 if side(i)>0 else 0,kind='DOT',mpn='LTST-C191KRKT',ref=f'D{r*16+i+1}',cell=(r,j))
# ==== 操作のボタンと音 ====
K='PANEL'
G('LEFT, RIGHT, START: pressed = low')
for n,p in(('LEFT',(21.6,51.5)),('RIGHT',(BW-22.6,54.5)),('START',(BW-41.6,54.5))):
    add('SW','Switch','SW_Push',n,'CopperParts:SW_PTS645Sx43SMTR92',{1:'BTN_'+n,2:'GND'},K,pos=p,kind='KEY',mpn='PTS645SL43SMTR92 LFS',ref={'LEFT':'SW1','RIGHT':'SW2','START':'SW3'}[n])
R('10k','3V3','BTN_LEFT',K,(33.4,46.6),0); R('10k','3V3','BTN_RIGHT',K,(155.6,43.6),0); R('10k','3V3','BTN_START',K,(155.6,45.4),0)
G('Piezo sounder, driven from both ends')
add('BZ','Device','Buzzer','CPT-9019S-SMT-TR','Buzzer_Beeper:Buzzer_CUI_CPT-9019S-SMT',{1:'BUZ_P',2:'BUZ_N'},K,pos=(152.0,18.0),kind='BZ',mpn='CPT-9019S-SMT-TR')
R('220R','BUZ_A','BUZ_P',K,(142.0,16.0),0); R('220R','BUZ_B','BUZ_N',K,(142.0,20.0),0)
G('Holes for M2.5 screws. The squares on the back must not lie on metal')
for i,p in enumerate(HOLES): add('H','Mechanical','MountingHole','M2.5','MountingHole:MountingHole_2.7mm_M2.5',{},K,pos=p,kind='HOLE',ref=f'H{i+1}',nobom=True)
FID=((14.0,5.0),(169.0,5.0),(8.4,61.0))                    # 組み立て機の目印（全部、表）
PWR_FLAGS=['GND','VBUS','5V0']
# 切ってもよいマス（game/cuts.py で全部ためして選んだ）。(名前, バイト, 左からのビット)
CUTS=(('NEVER LOSE',192,3),('FASTER',7,7),('SMALL PADDLE',236,3),('SMALL BRICKS',237,2))
SRC_SYM=sorted({(p['lib'],p['sym']) for p in PARTS if p['lib']!=L}); SRC_FP=sorted({p['fp'] for p in PARTS}|{'Fiducial:Fiducial_1mm_Mask2mm'})
for p in PARTS: p['lib']=L; p['fp']=L+':'+p['fp'].split(':')[1]
if __name__=='__main__': print(len(PARTS),'部品、1 のマス',sum(bit(r,c) for r in range(24) for c in range(80)),[ (n,GAME[b]>>(7-q)&1,b//80+1,b%80+1,q+1) for n,b,q in CUTS])
