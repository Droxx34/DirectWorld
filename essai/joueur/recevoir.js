// Après 10_direct.py : un opérateur voit arriver le meuble, clique « Le recevoir », le pose. SERVEUR=<dossier> [VERSION, LANGUE=en_us] node recevoir.js
// Écrit PRET quand il attend ; lance l'envoi (10_direct.py, ou recopie le fichier) à ce moment-là. Serveur à deux places au moins. Un second joueur, sans droit, ne doit rien voir.
const m=require('mineflayer'),{Vec3}=require('vec3'),fs=require('fs');const w=t=>new Promise(r=>setTimeout(r,t));const S=process.env.SERVEUR,en=process.env.LANGUE=='en_us';
const srv=c=>fs.appendFileSync(S+'/cmd',c+'\n'),f=S+'/plugins/DirectWorld/nouveaux/tabouret_direct.json';let rate=0;const verif=(t,ok)=>{if(!ok)rate++;console.log((ok?'OK   ':'RATÉ ')+t)};
const robot=n=>{const b=m.createBot({host:'127.0.0.1',port:+(process.env.PORT||25565),username:n,version:process.env.VERSION||'1.21.11',auth:'offline'});b.dit='';b.json=[];b.packs=0;
b._client.on('add_resource_pack',p=>{b.packs++;for(const r of [3,4,0])b._client.write('resource_pack_receive',{uuid:p.uuid,result:r})});
b.on('message',x=>{b.dit+=x.toString()+'\n';b.json.push(JSON.stringify(x.json))});b.on('kicked',r=>console.log('KICK',JSON.stringify(r)));b.on('error',e=>console.log('ERR',e.message));return b};
(async()=>{srv('op Testeur');srv('deop Passant');const a=robot('Testeur');await w(2500);const p=robot('Passant');await w(5000);if(en)a.setSettings({locale:'en_us'});else a.setSettings({locale:'fr_fr'});
for(const c of ['difficulty peaceful','gamemode survival Testeur','clear Testeur','tp Testeur 41.5 -60 43.5'])srv(c);await w(1500);a.dit='';p.dit='';a.json=[];
const t=fs.readFileSync(f);fs.writeFileSync(f,t.subarray(0,t.length/2));await w(4000);verif('à moitié arrivé : rien annoncé',!/Blender/.test(a.dit));
fs.writeFileSync(f,t);await w(8000);console.log(a.dit.trim());
verif('annoncé',(en?/"Tabouret direct" has arrived from Blender\. \[Get it\] \[Later\]/:/« Tabouret direct » arrive de Blender\. \[Le recevoir\] \[Plus tard\]/).test(a.dit));verif('pas au joueur sans droit',!/Blender/.test(p.dit));
const clics=[...new Set(a.json.join().match(/\/directworld (recevoir|get) [a-z_]+( -)?/g))];console.log('clics',clics);verif('deux boutons',clics.length==2);
verif('rien ajouté sans clic',!fs.readdirSync(S+'/plugins',{recursive:true}).some(x=>/(Oraxen|CraftEngine).*tabouret_direct/.test(x)&&!x.includes(".migrated")));
a.dit='';a.chat(clics.find(c=>c.endsWith('-')));await w(800);console.log(a.dit.trim());verif('plus tard',/tabouret_direct/.test(a.dit));
a.dit='';a.chat(clics.find(c=>!c.endsWith('-')));await w(9000);console.log(a.dit.trim());verif('en main',!!a.heldItem);console.log('main',a.heldItem&&a.heldItem.name,'packs',a.packs);
const sol=new Vec3(41,-61,40);await a.lookAt(sol.offset(.5,1,.5),true);await a.activateBlock(a.blockAt(sol),new Vec3(0,1,0),new Vec3(.5,1,.5));await w(1500);
verif('posé',Object.values(a.entities).some(e=>/display/.test(e.name)&&e.position.distanceTo(sol)<3));
a.dit='';const avant=a.packs;a.chat(clics.find(c=>!c.endsWith('-')));await w(5000);console.log(a.dit.trim());verif('second clic : donné sans refaire le pack',a.packs==avant&&!/refait|rebuilt/.test(a.dit));
p.dit='';p.chat('/directworld recevoir tabouret_direct');await w(900);console.log('sans droit :',p.dit.trim());verif('refusé sans droit',!/main|hand/.test(p.dit)&&!p.heldItem);
a.dit='';await w(5000);verif('annoncé une seule fois',!/arrive de|arrived/.test(a.dit));
a.dit='';fs.writeFileSync(f,String(t).replace('Tabouret direct','Tabouret refait'));await w(8000);verif('renvoyé : annoncé de nouveau',/Tabouret refait/.test(a.dit));fs.writeFileSync(f,t);
srv('fill 39 -60 38 44 -58 42 air');srv('kill @e[type=item_display,x=41,y=-60,z=40,distance=..3]');srv('kill @e[type=interaction,x=41,y=-60,z=40,distance=..3]');srv('clear Testeur');await w(600);console.log(rate?rate+' ratés':'TOUT OK');process.exit(rate)})().catch(e=>{console.log('ERREUR',e);process.exit(1)});
