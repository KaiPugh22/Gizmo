import re,sys,uuid
LIVE=sys.argv[2]
NET='/Users/kai/Documents/SideProjects/Gizmo/hardware/crown.net'
OUT=sys.argv[1] if len(sys.argv)>1 else None
net=open(NET,encoding='utf8').read()
want={}
for m in re.finditer(r'\(comp \(ref "([^"]+)"\) \(value "([^"]*)"\)(.*)',net):
    f=dict(re.findall(r'\(field \(name "([^"]+)"\) "([^"]*)"\)',m[3]))
    want[m[1]]=(m[2],f.get('LCSC',''),f.get('Fit',''))
t=open(LIVE,encoding='utf8').read()
starts=[m.start() for m in re.finditer(r'(?m)^\t\(footprint ',t)]
ends=starts[1:]+[None]
out=[];last=0;changes=[]
for s,e in zip(starts,ends):
    e=e if e else t.find('\n\t(', s+10) if False else (e or len(t))
    b=t[s:e]
    ref=re.search(r'\(property\s+"Reference"\s+"([^"]*)"',b)[1]
    if ref not in want: changes.append((ref,'not in netlist',None)); continue
    v,l,fit=want[ref]
    nb=b
    def setp(name,val,nb):
        m=re.search(r'\(property\s+"%s"\s+"([^"]*)"'%name,nb)
        return m
    for name,val in (('Value',v),('LCSC',l),('Fit',fit)):
        m=re.search(r'\(property\s+"%s"\s+"([^"]*)"'%name,nb)
        if m is None:
            if not val: continue
            k=re.search(r'\t\t\(attr ',nb)
            block=('\t\t(property "%s" "%s"\n\t\t\t(at 0 0 0)\n\t\t\t(layer "F.Fab")\n\t\t\t(hide yes)\n\t\t\t(uuid "%s")\n\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t\t(thickness 0.15)\n\t\t\t\t)\n\t\t\t)\n\t\t)\n'%(name,val,uuid.uuid4()))
            nb=nb[:k.start()]+block+nb[k.start():]
            changes.append((ref,name,'(none)->'+val))
        elif m[1]!=val and val:
            nb=nb[:m.start(1)]+val+nb[m.end(1):]
            changes.append((ref,name,m[1]+'->'+val))
    out.append(t[last:s]);out.append(nb);last=e
out.append(t[last:])
r=''.join(out)
for c in changes: print(c)
print(len(changes),'changes', 'footprints',len(starts),'netlist',len(want), 'bytes',len(r.encode()))
if OUT: open(OUT,'w',encoding='utf8').write(r)
