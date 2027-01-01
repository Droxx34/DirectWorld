from outils import *
cmd('forceload add -8 -8 24 24','.arked|orce')
time.sleep(1)
cmd('fill 0 -60 20 2 -60 20 minecraft:grass_block','filled|Success|.uccess|No blocks')
cmd('setblock 1 -59 20 minecraft:chest','Changed|not')
a,_=zone('avant'); json.dump([[*k,v] for k,v in a.items()],open(S+'avant.json','w'))
murs={(x,y,-4):'minecraft:white_concrete' for x in range(0,8) for y in range(-60,-57)}
murs.update({(3,y,-4):'minecraft:air' for y in (-60,-59)})
murs.update({(x,-60,0):'minecraft:glass_pane' for x in range(8,12)})
murs[(1,-60,20)]='minecraft:air'
meubles=[M('coach',0,-60,5,0),M('coach',10,-60,10,90),M('coach',18,-60,10,180),M('coach',10,-60,17,270),
 M('table',4,-60,8),M('chair',5,-60,14,45),M('chair',4,-60,14,30,dx=.25,dy=.1,dz=-.2),
 M('shelf',6,-59,-3,0,face='south'),M('shelf',7,-59,-5,180,face='north'),
 M('chair',1,-60,5),M('chair',2,-55,2),M('chair',0,-60,-2,face='south')]
plan('p1',meubles,murs)
s=cmd('directworld poser p1','pos.s'); time.sleep(.5)
b,d=zone('apres')
att=set()
cat={c['id']:c for c in d['catalogue']}
for m in d['meubles']:
    for o in cat[m['id']]['barrieres']:
        r=tourner(o,m['yaw']%360); att.add(tuple(m['case'][i]+r[i] for i in range(3)))
bar={c for c,v in b.items() if v=='minecraft:barrier' or v.startswith('minecraft:barrier[')}
verif(f'barrières au bon endroit ({len(bar)} vues, {len(att)} attendues)',bar==att)
print(sorted(bar^att))
verif('9 meubles en place : %d'%len(d['meubles']),len(d['meubles'])==9)
verif('tous marqués',all(m.get('plan')=='p1' for m in d['meubles']))
for m in d['meubles']: print('  ',m['id'],m['case'],m['position'],m['yaw'],m['pitch'],m.get('modele'),m.get('affichage'),m.get('t'))
print({c:b[c] for c in [(8,-60,0),(9,-60,0),(11,-60,0),(3,-60,-4),(1,-60,20)]})
s=cmd('directworld poser p1','pos.s')
