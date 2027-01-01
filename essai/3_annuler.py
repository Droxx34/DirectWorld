from outils import *
avant={tuple(l[:3]):l[3] for l in json.load(open(S+'avant.json'))}
b,d=zone('redemarre'); verif('7 meubles après redémarrage (%d)'%len(d['meubles']),len(d['meubles'])==7)
cmd('setblock 5 -58 -4 minecraft:gold_block','Changed')   # à la main : doit rester
cmd('directworld annuler p1','annul'); time.sleep(.4)
b,d=zone('fin')
diff={c:(avant[c],b[c]) for c in b if b[c]!=avant[c]}
print(diff); verif('tout comme avant, sauf le bloc mis à la main',set(diff)=={(5,-58,-4)}); verif('0 meuble',len(d['meubles'])==0)
print(os.listdir(D+'poses'),os.listdir(D+'blocs'))
cmd('directworld annuler p1','Rien'); cmd('directworld liste','Pos.s')
cmd('execute if entity @e','count|failed|passed|echou')
