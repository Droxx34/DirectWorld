// Chaque joueur lit sa langue : SERVEUR=<dossier> [PORT, VERSION] node langues.js
const m=require('mineflayer'),fs=require('fs');const w=t=>new Promise(r=>setTimeout(r,t));const S=process.env.SERVEUR;
const cas=[['fr_fr',['verifier','poser rien','nimporte'],[/Vérification de DirectWorld/,/Aucun plan « rien » : envoie-le depuis Blender/,/\/directworld poser appart_12/],['exporter','poser','annuler']],
['en_us',['check','place rien','whatever'],[/DirectWorld check/,/No plan called "rien": send it from Blender/,/\/directworld place flat_12/],['export','place','undo']],
['de_de',['list','verifier','undo'],[/No areas|Exported areas|no /i,/DirectWorld check/,/undo/i],['export','give']]];
(async()=>{for(const [langue,cmds,voulu,tab] of cas){let dit='';const b=m.createBot({host:'127.0.0.1',port:+(process.env.PORT||25565),username:'Testeur',version:process.env.VERSION||'1.21.11',auth:'offline',locale:langue});
b._client.on('add_resource_pack',p=>{for(const r of [3,4,0])b._client.write('resource_pack_receive',{uuid:p.uuid,result:r})});
b.on('message',x=>{dit+=x.toString()+'\n'});b.on('error',()=>{});b.on('kicked',r=>console.log('KICK',JSON.stringify(r)));
await w(5000);b.setSettings({locale:langue});fs.appendFileSync(S+'/cmd','op Testeur\n');await w(1000);dit='';
for(const c of cmds){b.chat('/directworld '+c);await w(900)}
console.log('— '+langue+'\n'+dit);voulu.forEach(r=>console.log((r.test(dit)?'OK   ':'RATÉ ')+langue+' '+r));
if(langue!='fr_fr')console.log((/[éèêàç«]/.test(dit.replace(/Testeur.*opérateur.*/g,''))?'RATÉ ':'OK   ')+langue+' sans français');
const t=(await b.tabComplete('/directworld ')).map(x=>x.match||x);console.log((tab.every(x=>t.includes(x))?'OK   ':'RATÉ ')+'Tab : '+t);b.quit();await w(1200)}process.exit()})();
