// /directworld verifier vu par un joueur, selon ce que son jeu répond au pack : SERVEUR=<dossier> [PORT, VERSION] node verifier.js
const m=require('mineflayer'),fs=require('fs');const w=t=>new Promise(r=>setTimeout(r,t));const S=process.env.SERVEUR;
const cas=[['reçu',[3,4,0],/✔ Pack bien reçu : Testeur/],['refusé',[1],/! Pack refusé : Testeur|KICK/],['raté',[3,2],/✖ Pack pas arrivé : Testeur/]];
(async()=>{for(const [nom,rep,attendu] of cas){let dit='';const b=m.createBot({host:'127.0.0.1',port:+(process.env.PORT||25565),username:'Testeur',version:process.env.VERSION||'1.21.11',auth:'offline'});
b._client.on('add_resource_pack',p=>{for(const r of rep)b._client.write('resource_pack_receive',{uuid:p.uuid,result:r})});
b.on('message',x=>{dit+=x.toString()+'\n'});b.on('kicked',()=>{dit+='KICK\n'});b.on('error',()=>{});
await w(6000);fs.appendFileSync(S+'/cmd','op Testeur\n');await w(800);dit=dit.includes('KICK')?dit:'';if(!dit)b.chat('/directworld verifier');await w(1500);
console.log((attendu.test(dit)?'OK   ':'RATÉ ')+nom+'\n'+dit);b.quit();await w(1500)}process.exit()})();
