// Après 6_nouveau.py : un joueur robot s'assoit, ouvre le coffre et clique le lustre créés dans Blender. SERVEUR=<dossier> node nouveaux.js
const m=require('mineflayer'),{Vec3}=require('vec3'),fs=require('fs');const w=t=>new Promise(r=>setTimeout(r,t));
const srv=c=>fs.appendFileSync(process.env.SERVEUR+'/cmd',c+'\n');
const F=(id,x,y,p)=>({id,x,y,z:40,yaw:0,...p});
fs.writeFileSync(process.env.SERVEUR+'/plugins/DirectWorld/plans/clic2.json',JSON.stringify({format:1,monde:'world',
 blocs:{palette:['minecraft:stone'],cases:[45,-59,39,0,48,-57,40,0]},
 meubles:[F('canape_d_essai',40,-60),F('coffre_mural',45,-59,{face:'south'}),F('lustre_penche',48,-58,{face:'down'})]}));
const b=m.createBot({host:'127.0.0.1',username:'Testeur',version:'1.21.11',auth:'offline'});
b.on('message',x=>{const t=x.toString();if(!/Oraxen/.test(t))console.log('chat:',t)});b.on('kicked',r=>console.log('KICK',JSON.stringify(r)));b.on('error',e=>console.log('ERR',e.message));
b.once('spawn',async()=>{try{await w(1500);srv('op Testeur');srv('gamemode creative Testeur');srv('tp Testeur 41 -60 42');await w(1500);
b.chat('/directworld poser clic2');await w(2500);
const bloc=async(x,y)=>{const p=new Vec3(x,y,40),bl=b.blockAt(p);console.log('bloc',x,bl&&bl.name);await b.lookAt(p.offset(.5,.5,.9),true);await b.activateBlock(bl,new Vec3(0,0,1),new Vec3(.5,.5,1));await w(900);};
await bloc(41,-60);console.log('assis :',b.vehicle&&b.vehicle.name);srv('data get entity Testeur Pos');srv('data get entity Testeur Rotation');await w(500);srv('ride Testeur dismount');await w(600);
srv('tp Testeur 45.5 -60 42.5');await w(700);b.once('windowOpen',x=>console.log('FENETRE',x.slots.length-36,'cases',JSON.stringify(x.title)));await bloc(45,-59);if(b.currentWindow)b.closeWindow(b.currentWindow);
srv('tp Testeur 48.5 -60 42.5');await w(900);
const e=Object.values(b.entities).filter(e=>e.name=='interaction'&&e.position.distanceTo(new Vec3(48.5,-58,40.5))<1)[0];console.log('zone de clic',e&&e.position.toString());
if(e){await b.lookAt(e.position.offset(0,.5,0),true);b.activateEntityAt(e,e.position.offset(0,.5,0));b.activateEntity(e);await w(900);}
b.chat('/directworld annuler clic2');await w(2000);
for(const i of ['borne_d_arcade','canape_d_essai','table']){b.chat('/directworld retirer '+i);await w(2500);}
b.chat('/directworld liste');await w(800);
}catch(e){console.log('ERREUR',e)}b.quit();setTimeout(()=>process.exit(),300)});
