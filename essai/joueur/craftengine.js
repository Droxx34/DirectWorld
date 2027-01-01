// CraftEngine, après « 7_craftengine.py -g » (meubles laissés en place) et 6_nouveau.py : ce que le jeu reçoit est-il ce que montre
// Blender ? Puis donner, s'asseoir, coffre, commande au clic. SERVEUR=<dossier> node craftengine.js
const m=require('mineflayer'),{Vec3}=require('vec3'),fs=require('fs'),z=require('zlib');const w=t=>new Promise(r=>setTimeout(r,t));
const S=process.env.SERVEUR,srv=c=>fs.appendFileSync(S+'/cmd',c+'\n'),V=(process.env.VERSION||'1.21.11');
const verif=(t,ok)=>console.log((ok?'OK   ':'RATÉ ')+t);
const F=(id,x,y,p)=>({id,x,y,z:40,yaw:0,...p});const D=S+'/plugins/DirectWorld/';
fs.writeFileSync(D+'plans/clic2.json',JSON.stringify({format:1,monde:'world',blocs:{palette:['minecraft:stone'],cases:[45,-59,39,0,48,-57,40,0]},
 meubles:[F('canape_d_essai',40,-60),F('coffre_mural',45,-59,{face:'south'}),F('lustre_penche',48,-58,{face:'down'})]}));
const b=m.createBot({host:'127.0.0.1',port:+(process.env.PORT||25565),username:'Testeur',version:V,auth:'offline'});let dit='';
b._client.on('add_resource_pack',p=>{for(const r of [3,4,0])b._client.write('resource_pack_receive',{uuid:p.uuid,result:r})});
b.on('message',x=>{const t=x.toString();dit+=t+'\n';console.log('chat:',t)});b.on('kicked',r=>console.log('KICK',JSON.stringify(r)));b.on('error',e=>console.log('ERR',e.message));
const virt={};b._client.on('spawn_entity',p=>{virt[p.entityId]={x:p.x,y:p.y,z:p.z,yaw:p.yaw*360/256,pitch:p.pitch*360/256,type:p.type,m:{}}});
b._client.on('entity_metadata',p=>{for(const k of p.metadata)if(virt[p.entityId])virt[p.entityId].m[k.key]=k.value});
const chez=(p,r=1.2)=>Object.values(b.entities).filter(e=>e.name=='interaction'&&e.position.distanceTo(p)<r);
const clic=async p=>{const e=chez(p).sort((a,c)=>a.position.distanceTo(p)-c.position.distanceTo(p))[0];if(!e){console.log('RATÉ rien à cliquer en '+p);return}
 await b.lookAt(e.position.offset(0,.4,0),true);await w(150);b.activateEntityAt(e,e.position.offset(0,.4,0));await w(900)};
b.once('spawn',async()=>{try{await w(2500);for(const c of ['op Testeur','gamemode survival Testeur','clear Testeur','tp Testeur 204.5 -60 204.5'])srv(c);await w(2500);
if(fs.existsSync(D+'zones/retour.json.gz')&&!process.env.SANS){const d=JSON.parse(z.gunzipSync(fs.readFileSync(D+'zones/retour.json.gz')));let n=0,ec=0;
 for(const f of d.meubles)for(const v of [f.vue,...(f.vue.plus||[])]){const c=[0,1,2].map(i=>f.position[i]+v.matrice[12+i]);let mieux=9;
  for(const e of Object.values(virt)){if(!e.m[23])continue;const a=-e.yaw*Math.PI/180,i=e.pitch*Math.PI/180,u=e.m[11]||{x:0,y:0,z:0},t={x:u.x,y:u.y*Math.cos(i)-u.z*Math.sin(i),z:u.y*Math.sin(i)+u.z*Math.cos(i)},p=[e.x+Math.cos(a)*t.x+Math.sin(a)*t.z,e.y+t.y,e.z-Math.sin(a)*t.x+Math.cos(a)*t.z];
   mieux=Math.min(mieux,Math.max(...p.map((q,i)=>Math.abs(q-c[i]))))}
  n++;ec=Math.max(ec,mieux);if(mieux>.02)console.log('loin',f.id,v.modele,c,mieux)}
 verif(`ce que reçoit le jeu = Blender : ${n} objets, écart ${ec.toFixed(4)}`,ec<.02)}
srv('tp Testeur 40.5 -60 42.0');await w(1500);b.chat('/directworld poser clic2');await w(2000);
await clic(new Vec3(40.5,-60,40.5));verif('assis',!!b.vehicle);srv('data get entity Testeur Pos');await w(500);srv('ride Testeur dismount');await w(700);
srv('tp Testeur 45.5 -60 42.5');srv('give Testeur diamond 5');await w(1200);
await clic(new Vec3(45.5,-59,40.5));const f=b.currentWindow;verif('coffre ouvert : '+(f&&f.inventoryStart)+' cases',!!f&&f.inventoryStart==18);
if(f){await b.clickWindow(f.slots.findIndex((i,k)=>i&&k>=f.inventoryStart&&i.name=='diamond'),0,1);await w(500);b.closeWindow(f);await w(500)}
srv('tp Testeur 48.5 -60 42.5');await w(900);dit='';await clic(new Vec3(48.5,-58,40.5));verif('commande au clic',/CLIC_Testeur/.test(dit));
srv('tp Testeur 41.5 -60 52');await w(600);b.chat('/directworld annuler clic2');await w(1500);
verif('le contenu du coffre tombe au sol',Object.values(b.entities).some(e=>{const i=e.name=='item'&&e.getDroppedItem&&e.getDroppedItem();return i&&i.name=='diamond'&&i.count==5}));
srv('kill @e[type=item]');srv('clear Testeur');srv('tp Testeur 41.5 -60 43.5');await w(900);
for(const c of ['donner canape_d_essai','donner n_existe_pas','donner default:bench Testeur 3']){b.chat('/directworld '+c);await w(700)}
verif('reçus : '+b.inventory.items().map(i=>i.name+' x'+i.count),b.inventory.items().length==2);
console.log('Tab',(await b.tabComplete('/directworld donner ')).map(x=>x.match||x).slice(0,12).join(' '));
await b.equip(b.inventory.items()[0],'hand');const sol=new Vec3(41,-61,40);await b.lookAt(sol.offset(.5,1,.5),true);
await b.activateBlock(b.blockAt(sol),new Vec3(0,1,0),new Vec3(.5,1,.5));await w(1200);verif('posé à la main',chez(new Vec3(41.5,-60,40.5)).length>0);
b.chat('/directworld retirer canape_d_essai');await w(900);verif('retrait refusé : il est posé en jeu',/encore posé en 41 -60 40/.test(dit));
const e=chez(new Vec3(41.5,-60,40.5))[0];if(e){await b.lookAt(e.position.offset(0,.4,0),true);for(let i=0;i<4;i++){b.attack(e);await w(400)}}
await w(600);verif('cassé en trois coups, il revient',!chez(new Vec3(41.5,-60,40.5)).length&&(b.inventory.items().length==2||Object.values(b.entities).some(e=>e.name=='item')));
srv('deop Testeur');srv('clear Testeur');srv('kill @e[type=item]');await w(400);
}catch(e){console.log('ERREUR',e)}b.quit();setTimeout(()=>process.exit(),300)});
