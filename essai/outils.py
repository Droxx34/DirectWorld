import gzip,json,math,os,re,subprocess,sys,time
S=os.environ['SERVEUR'].rstrip('/')+'/'; D=S+'plugins/DirectWorld/'; LOG=S+'sortie.log'
def cmd(c,attend=r'exportée|export.e|pos.s|annul. |refus|Rien|pas pu|marché',t=12):
    n=os.path.getsize(LOG); open(S+'cmd','w').write(c+'\n'); fin=time.time()+t
    while time.time()<fin:
        time.sleep(.15); s=re.sub(r'\x1b\[[0-9;]*m','',open(LOG,'rb').read()[n:].decode('utf8','replace'))
        if re.search(attend,s): time.sleep(.3); break
    s=re.sub(r'\x1b\[[0-9;]*m','',open(LOG,'rb').read()[n:].decode('utf8','replace')).strip()
    print('>',c,'\n ',s.replace('\n','\n  ')); return s
def zone(n):
    cmd(f'directworld exporter {n} world -8 -62 -8 24 -50 24')
    d=json.load(gzip.open(D+f'zones/{n}.json.gz')); b=d['boite']; l=[]
    for a,k in zip(d['blocs'][::2],d['blocs'][1::2]): l+=[a]*k
    tx,tz=b[3]-b[0]+1,b[5]-b[2]+1
    return {(b[0]+i%tx,b[1]+i//(tx*tz),b[2]+i//tx%tz):d['palette'][v] for i,v in enumerate(l)},d
def tourner(o,yaw):
    g=360-yaw;a=math.radians(g);r=lambda v:math.floor(v+.5)
    x=r(math.cos(a)*o[0]-math.sin(a)*o[2]);z=r(math.sin(a)*o[0]-math.cos(a)*o[2]);return x,o[1],-z if g%180>1 else z
def plan(n,m,blocs=None):
    os.makedirs(D+'plans',exist_ok=True); p={'format':1,'monde':'world','meubles':m}
    if blocs:
        pal=list(dict.fromkeys(blocs.values())); p['blocs']={'palette':pal,'cases':[v for c,b in blocs.items() for v in (*c,pal.index(b))]}
    json.dump(p,open(D+f'plans/{n}.json','w'))
def M(id,x,y,z,yaw=0,**k): return dict(id=id,x=x,y=y,z=z,yaw=yaw,**k)
def verif(t,ok): print(('OK   ' if ok else 'RATÉ ')+t)
