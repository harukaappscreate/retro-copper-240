# 3D の絵のためだけの写し：遊んでいる途中の光。作る基板はもとのファイルの方
import pcbnew, re, shutil, design as d
P='../'; N=d.NAME; PIC='''................ ###.###.###.###. ................ ###.###.###.###. ................ ###.....###.###. ................ ....###.....###. ................ ................ ......#......... ................ ................ ................ ................ .....####.......'''.split()
s=open(P+N+'.kicad_pcb').read(); want={f'D{r*16+i+1}':'LED_0603_lit_red' for r in range(16) for i in range(16) if PIC[r][i]=='#'}; want['D902']='LED_0603_lit_green'; n=0
def one(m):
    global n
    t=m[0]; r=re.search(r'\(fp_text reference "([^"]+)"',t)
    if r and r[1] in want: t,k=re.subn(r'(CopperParts\.3dshapes/)(LED_0603_red|LED_0603_green)\.',r'\1'+want[r[1]]+'.',t); n+=k
    return t
s=re.sub(r'\n  \(footprint ".*?(?=\n  \(footprint "|\n  \(gr_|\n  \(segment )',one,s,flags=re.S); open(P+N+'_lit.kicad_pcb','w').write(s); shutil.copy(P+N+'.kicad_pro',P+N+'_lit.kicad_pro'); print('光る LED',n,'/',len(want))
