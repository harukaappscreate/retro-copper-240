# 製造用ファイル：ガーバー・穴・部品の位置・部品表
import subprocess,os,csv,shutil,glob,zipfile,re,pcbnew
from collections import OrderedDict
import design as d
P='../'; N=d.NAME; O=P+'manufacturing/'; shutil.rmtree(O,ignore_errors=True); os.makedirs(O+'gerber')
r=lambda *a:subprocess.run(['kicad-cli',*a],capture_output=True,text=True)
print(r('pcb','export','gerbers',P+N+'.kicad_pcb','-o',O+'gerber/','-l','F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts').stdout[-60:])
r('pcb','export','drill',P+N+'.kicad_pcb','-o',O+'gerber/','--format','excellon','--excellon-separate-th','--generate-map','--map-format','gerberx2')
r('pcb','export','pos',P+N+'.kicad_pcb','-o',O+N+'_positions.csv','--format','csv','--units','mm','--side','both','--exclude-dnp') if 0 else r('pcb','export','pos',P+N+'.kicad_pcb','-o',O+N+'_positions.csv','--format','csv','--units','mm','--side','both')
NOTES={'QFN-48_6x6mm_P0.4mm_EP4.2mm':'U4 and U5 lie in different directions: pin 1 of U4 is at the upper left, of U5 at the lower right'}
SRC={r['MPN']:r['Shop']+' '+r['Link'] for r in csv.DictReader(open('sources.csv'))}      # PCBWay は、店の名前かリンクを部品表に書くと、店を指定できる
MAKER={'USB4105':'GCT','RC0603':'YAGEO','CC0805':'YAGEO','USBLC6':'STMicroelectronics','MF-MSMF':'Bourns','SMF5':'Littelfuse','CL':'Samsung Electro-Mechanics','AP2112':'Diodes Incorporated','74AHCT':'Diodes Incorporated','LTST':'Lite-On','ESP32':'Espressif','C0603C':'KEMET','TL3342':'E-Switch','PTS645':'C&K (Littelfuse)','IS31FL':'Lumissil','CD74HC':'Texas Instruments','SN74HC':'Texas Instruments','TLV':'Texas Instruments','CPT-':'Same Sky'}
g=OrderedDict()
for p in d.PARTS:
    if p['nobom']: continue
    v='button' if p['kind'] in('KEY','TACT') else p['value']
    g.setdefault((v,p['fp'].split(':')[-1],p['mpn'],p['side']),[]).append(p['ref'])
with open(O+N+'_bom.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['Refs','Qty','Value','Package','Manufacturer','MPN','Side','Source','Notes'])
    for (v,fp,m,s),x in g.items(): w.writerow([' '.join(x),len(x),v,fp,next(q for k,q in MAKER.items() if m.startswith(k)),m,'bottom' if s=='B' else 'top',SRC[m],NOTES.get(fp,'')])
z=zipfile.ZipFile(O+N+'_gerbers.zip','w',zipfile.ZIP_DEFLATED); [z.write(x,os.path.basename(x)) for x in sorted(glob.glob(O+'gerber/*'))]; z.close()
for x in sorted(glob.glob(O+'**',recursive=True)): 
    if os.path.isfile(x): print(os.path.getsize(x),x[len(O):])
