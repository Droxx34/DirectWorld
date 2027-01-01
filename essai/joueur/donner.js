// Après 6_nouveau.py : un joueur robot reçoit un meuble créé dans Blender, le pose à la main, puis essaie sans droit. SERVEUR=<dossier> node donner.js
const m=require('mineflayer'),{Vec3}=require('vec3'),fs=require('fs');const w=t=>new Promise(r=>setTimeout(r,t));
const srv=c=>fs.appendFileSync(process.env.SERVEUR+'/cmd',c+'\n');
const b=m.createBot({host:'127.0.0.1',username:'Testeur',version:'1.21.11',auth:'offline'});
b.on('message',x=>{const t=x.toString();if(!/Oraxen/.test(t))console.log('chat:',t)});b.on('kicked',r=>console.log('KICK',JSON.stringify(r)));b.on('error',e=>console.log('ERR',e.message));
const sac=()=>console.log('sac',b.inventory.items().map(i=>i.name+' x'+i.count+' case '+i.slot).join(', ')||'vide');
b.once('spawn',async()=>{try{await w(1500);for(const c of ['op Testeur','gamemode survival Testeur','clear Testeur','tp Testeur 41.5 -60 43.5'])srv(c);await w(1500);
for(const c of ['donner canape_d_essai','donner n_existe_pas','donner canape_d_essai Personne','donner canape_d_essai Testeur 0','donner chair Testeur 3']){b.chat('/directworld '+c);await w(700)}
sac();console.log('Tab',(await b.tabComplete('/directworld donner c')).map(x=>x.match||x).slice(0,8).join(' '));
const it=b.inventory.items()[0];await b.equip(it,'hand');const sol=new Vec3(41,-61,40);await b.lookAt(sol.offset(.5,1,.5),true);
await b.activateBlock(b.blockAt(sol),new Vec3(0,1,0),new Vec3(.5,1,.5));await w(1500);
console.log('pose',b.blockAt(sol.offset(0,1,0)).name,Object.values(b.entities).filter(e=>/item_display/.test(e.name)&&e.position.distanceTo(sol)<3).length,'affichage');sac();
srv('clear Testeur');srv('give Testeur dirt 2304');await w(800);b.chat('/directworld donner canape_d_essai');await w(900);
console.log('plein, au sol',Object.values(b.entities).filter(e=>e.name=='item').length);
srv('deop Testeur');await w(600);b.chat('/directworld donner canape_d_essai');await w(600);b.chat('/directworld liste');await w(600);
srv('clear Testeur');srv('kill @e[type=item]');srv('execute as @e[type=item_display,x=41,y=-60,z=40,distance=..2] run kill @s');srv('fill 39 -60 38 44 -58 42 air');await w(500);
}catch(e){console.log('ERREUR',e)}b.quit();setTimeout(()=>process.exit(),300)});
