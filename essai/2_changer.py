from outils import *
avant={tuple(l[:3]):l[3] for l in json.load(open(S+'avant.json'))}
# plan changé : une chaise bouge, un mur s'en va
p=json.load(open(D+'plans/p1.json')); p['meubles']=[m for m in p['meubles'] if m['id']!='coach']+[M('coach',14,-60,2,90)]; p['blocs']['cases']=[v for i in range(0,len(p['blocs']['cases']),4) if p['blocs']['cases'][i]!=0 for v in p['blocs']['cases'][i:i+4]]
json.dump(p,open(D+'plans/p1.json','w'))
cmd('directworld poser p1','pos.s'); time.sleep(.4)
b,d=zone('change')
verif('mur changé remis',b[(0,-60,-4)]=='minecraft:air' and b[(1,-60,-4)]=='minecraft:white_concrete')
verif('7 meubles',len(d['meubles'])==7)
cmd('gamerule random_tick_speed 2000','now set|ncorrect|nknown'); time.sleep(4); cmd('gamerule random_tick_speed 0','now set|ncorrect|nknown')
b,d=zone('terre'); print('terre sous le mur :',b[(1,-61,-4)])
