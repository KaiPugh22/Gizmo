# Install the integrated board with KiCad closed.
#   install_closed.py NEW.kicad_pcb NEW.kicad_dru NEW.kicad_pro PRE.kicad_pcb EXPECTED_FOOTPRINTS [--check]
import hashlib,os,re,shutil,subprocess,sys,time
args=[a for a in sys.argv[1:] if a!='--check']; CHECK='--check' in sys.argv
NEW,DRU,PRO,PRE,N=args[0],args[1],args[2],args[3],int(args[4])
P='/Users/kai/Documents/SideProjects/Gizmo/PCB/EEG 1'; B=P+'/EEG 1.kicad_pcb'; D=P+'/EEG 1.kicad_dru'; J=P+'/EEG 1.kicad_pro'
BK='/Users/kai/Documents/SideProjects/Gizmo/hardware/layout'
h=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
if h(B)!=h(PRE): print('STOP: board file changed since the snapshot'); sys.exit(4)
if os.path.exists(P+'/~EEG 1.kicad_pcb.lck') or os.path.exists(P+'/~EEG 1.kicad_pro.lck'): print('STOP: a KiCad lock file exists'); sys.exit(5)
ps=[x for n in ('kicad','pcbnew') for x in subprocess.run(['pgrep','-x',n],capture_output=True,text=True).stdout.split()]
if ps: print('STOP: KiCad is running',ps); sys.exit(6)
fps=len(re.findall(r'(?m)^\s*\(footprint ',open(NEW,encoding='utf-8').read()))
if fps!=N: print('STOP: new board has',fps,'footprints, expected',N); sys.exit(7)
print('gates ok, new board',fps,'footprints')
if CHECK: print('check only, nothing written'); sys.exit(0)
s=time.strftime('%H%M%S')
for src,ext in ((B,'kicad_pcb'),(D,'kicad_dru'),(J,'kicad_pro')): shutil.copyfile(src,BK+'/before-integrate-'+s+'.'+ext)
for new,dst in ((DRU,D),(PRO,J),(NEW,B)):
    shutil.copyfile(new,dst+'.int'); os.replace(dst+'.int',dst)
print('installed',h(B)[:12],'backups before-integrate-'+s)
