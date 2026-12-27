# 記号と足形。標準のものも全部写しを持つ（KiCad の版が変わっても同じに見えるように）。ボタンと LED は立体を自作
import os, shutil, copy
from sexp import *
import libinfo, design as d
OUT='../lib/'; PT=OUT+'CopperParts.pretty/'; shutil.rmtree(PT,ignore_errors=True); os.makedirs(PT); S=Sym; N='from_my_earlier_boards/'
own=[]
# 自分の記号：左右に端子の並んだ箱
def boxsym(name,ref,left,right,w,descr):
    G_=2.54; H=max(len(left),len(right)); st=[S('stroke'),[S('width'),.254],[S('type'),S('default')]]; F_=lambda h=False:[S('effects'),[S('font'),[S('size'),1.27,1.27]]]+([S('hide')] if h else [])
    top=round(H/2)*G_; pr=lambda k,v,y,h=False:[S('property'),k,v,[S('at'),0,y,0],F_(h)]; body=[S('symbol'),name+'_1_1']
    for q,x,a in((left,-w-G_,0),(right,w+G_,180)):
        for i,e in enumerate(q):
            if e: body.append([S('pin'),S(e[2]),S('line'),[S('at'),x,round(top-G_*(i+1),2),a],[S('length'),G_],[S('name'),e[1],F_()],[S('number'),e[0],F_()]])
    return [S('symbol'),name,[S('pin_names'),[S('offset'),1.016]],[S('in_bom'),S('yes')],[S('on_board'),S('yes')],pr('Reference',ref,top+1.27),pr('Value',name,round(top-G_*(H+1)-1.27,2)),pr('Footprint','',0,True),pr('Datasheet','',0,True),pr('ki_description',descr,0,True),
        [S('symbol'),name+'_0_1',[S('rectangle'),[S('start'),-w,top],[S('end'),w,round(top-G_*(H+1),2)],st,[S('fill'),[S('type'),S('background')]]]],body]
P_=lambda n,t='passive',nm=None:(str(n),nm or str(n),t)
own.append(boxsym('TLV9062','U',[P_(3,'input','+IN1'),P_(2,'input','-IN1'),None,P_(5,'input','+IN2'),P_(6,'input','-IN2')],[P_(8,'power_in','V+'),P_(1,'output','OUT1'),None,P_(7,'output','OUT2'),P_(4,'power_in','V-')],10.16,'Two CMOS amplifiers, 10 MHz, rail to rail'))
own.append(boxsym('CopperCard','X',[P_(f'R{r+1}') for r in range(24)]+[P_('ONE'),P_('ZERO')],[P_(f'C{c+1}') for c in range(80)],12.7,'240 bytes in copper: 24 rows, 80 columns'))
for l,n in d.SRC_SYM:
    q=copy.deepcopy(libinfo.resolve(l,n))
    for p in find(q,'property'):
        if p[1]=='Footprint' and p[2]: p[2]='CopperParts:'+p[2].split(':')[-1]
    own.append(q)
open(OUT+'CopperParts.kicad_sym','w').write(dump([S('kicad_symbol_lib'),[S('version'),S('20220914')],[S('generator'),S('kicad_symbol_editor')],*own])+'\n')
M=lambda n,z=0:[S('model'),'${KIPRJMOD}/lib/CopperParts.3dshapes/'+n+'.wrl',[S('offset'),[S('xyz'),0,0,z]],[S('scale'),[S('xyz'),1,1,1]],[S('rotate'),[S('xyz'),0,0,0]]]
ismodel=lambda x:isinstance(x,list) and x and x[0]=='model'
def take(l,n,new=None,models=None,nosilk=False,src=None,descr=None):
    q=parse(open(src or f'/usr/share/kicad/footprints/{l}.pretty/{n}.kicad_mod').read())[0]; q[1]=new or n
    if nosilk: q=[x for x in q if not(isinstance(x,list) and x and str(x[0]).startswith('fp_') and x[0]!='fp_text' and find1(x,'layer')[1]=='F.SilkS')]
    if models is not None: q=[x for x in q if not ismodel(x)]+models
    if descr: find1(q,'descr')[1]=descr
    for x in q:               # PCBWay の印刷の線は 0.15 mm 以上。KiCad の標準は 0.12 mm なので太くする
        if isinstance(x,list) and x and str(x[0]).startswith('fp_') and x[0]!='fp_text' and find1(x,'layer')[1]=='F.SilkS':
            w=find1(find1(x,'stroke'),'width') if find1(x,'stroke') else find1(x,'width')
            if w and 0<float(w[1])<.15: w[1]=.15
    open(PT+(new or n)+'.kicad_mod','w').write(dump(q)+'\n')
OWN={'SW_PTS645Sx43SMTR92':lambda:take('Button_Switch_SMD','SW_SPST_PTS645',new='SW_PTS645Sx43SMTR92',models=[M('Button_PTS645_4.3mm')],nosilk=True,descr='C&K PTS645SL43SMTR92 LFS (1.3 N, black), 6 x 6 x 4.3 mm. Pads 9.5 x 5.8 outside, 6.4 x 3.2 inside. The two pads on one line are joined inside the button'),
 'LED_0603_green':lambda:take('LED_SMD','LED_0603_1608Metric',new='LED_0603_green',models=[M('LED_0603_green')]),
 'LED_0603_red':lambda:take('LED_SMD','LED_0603_1608Metric',new='LED_0603_red',models=[M('LED_0603_red')],nosilk=True),
 'QFN-48_6x6mm_P0.4mm_EP4.2mm':lambda:take('Package_DFN_QFN','QFN-48-1EP_6x6mm_P0.4mm_EP4.2x4.2mm',new='QFN-48_6x6mm_P0.4mm_EP4.2mm',models=[M('QFN-48_6x6mm')]),
 'ESP32-S3-WROOM-1_no_radio':lambda:take('','ESP32-S3-WROOM-1_no_radio',src=N+'ESP32-S3-WROOM-1_no_radio.kicad_mod'),
 'CopperCard_240':lambda:card()}
# ゲームの入った銅：四角は裏の金のパッド、列は内側へ下りる穴、段は右端の穴。線は基板のほうに引く
def card():
    import uuid,random; q=random.Random(240); U=lambda:str(uuid.UUID(int=q.getrandbits(128),version=4))
    def pad(n,t,sh,x,y,w,h,ly,dr=None): return [S('pad'),n,S(t),S(sh),[S('at'),round(x,4),round(y,4)],[S('size'),w,h]]+([[S('drill'),dr]] if dr else [])+[[S('layers')]+ly,[S('tstamp'),S(U())]]
    txt=lambda k,v,y:[S('fp_text'),S(k),v,[S('at'),20,y],[S('layer'),'F.Fab'],S('hide'),[S('effects'),[S('font'),[S('size'),1,1],[S('thickness'),.15]]],[S('tstamp'),S(U())]]
    m=[S('footprint'),'CopperCard_240',[S('version'),S('20221018')],[S('generator'),S('pcbnew')],[S('layer'),'F.Cu'],[S('descr'),'240 bytes in copper: 24 rows and 80 columns of squares on the back. Made from game/bricks.bin'],[S('attr'),S('exclude_from_pos_files'),S('exclude_from_bom')],txt('reference','REF**',85),txt('value','CopperCard_240',87)]
    for r in range(24):
        for c in range(80):
            if d.bit(r,c): m.append(pad(f'R{r+1}','smd','rect',d.colx(c),d.celly(r)+d.PADH/2,d.PADW,d.PADH,['B.Cu','B.Mask']))
    for c in range(80): m.append(pad('ONE','smd','rect',d.colx(c),d.ONEY+d.PADH/2,d.PADW,d.PADH,['B.Cu','B.Mask'])); m.append(pad(f'C{c+1}','thru_hole','circle',d.colx(c),d.SVY,.5,.5,['*.Cu'],.2))
    for n,x,y in [(f'R{r+1}',183.4,d.spiney(r)) for r in range(24)]+[('ONE',*d.ONEPAD),('ZERO',*d.ZEROPAD),('ZERO',183.4,d.ZEROSP)]: m.append(pad(n,'thru_hole','circle',x,y,.5,.5,['*.Cu'],.2))
    open(PT+'CopperCard_240.kicad_mod','w').write(dump(m)+'\n')
for f in d.SRC_FP:
    l,n=f.split(':')
    if l=='CopperParts' or n in OWN: OWN[n]()
    else: take(l,n,models={'Buzzer_CUI_CPT-9019S-SMT':[M('Buzzer_CPT-9019S')],'Fuse_1812_4532Metric':[M('Fuse_1812')]}.get(n))
_t=PT+'TestPoint_Pad_D1.5mm.kicad_mod'; _e=parse(open(_t).read())[0]
for x in _e:
    if isinstance(x,list) and x and x[0]=='fp_circle' and find1(x,'layer')[1]=='F.SilkS': find1(x,'end')[1:]=[0,1.1]      # レジストの窓から 0.15 mm 以上はなす
open(_t,'w').write(dump(_e)+'\n')
_p=PT+'ESP32-S3-WROOM-1_no_radio.kicad_mod'; _e=[x for x in parse(open(_p).read())[0] if not(isinstance(x,list) and x and (x[0]=='zone' or x[0]=='pad' and str(x[2])=='thru_hole'))]; open(_p,'w').write(dump(_e)+'\n')      # 腹の下の穴は、裏の四角とぶつからない所へ自分で打つ
open('../sym-lib-table','w').write('(sym_lib_table\n  (version 7)\n  (lib (name "CopperParts")(type "KiCad")(uri "${KIPRJMOD}/lib/CopperParts.kicad_sym")(options "")(descr "%s"))\n)\n'%d.TITLE)
open('../fp-lib-table','w').write('(fp_lib_table\n  (version 7)\n  (lib (name "CopperParts")(type "KiCad")(uri "${KIPRJMOD}/lib/CopperParts.pretty")(options "")(descr "%s"))\n)\n'%d.TITLE)
print(len(os.listdir(PT)),'足形',len(own),'記号')
