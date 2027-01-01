const m=require('mineflayer'),{Vec3}=require('vec3'),fs=require('fs');const w=t=>new Promise(r=>setTimeout(r,t));
const srv=c=>fs.appendFileSync(process.env.SERVEUR+'/cmd',c+'\n');
const D=process.env.SERVEUR+'/plugins/DirectWorld/plans/';fs.mkdirSync(D,{recursive:true});
const F=(id,x)=>({id,x,y:-60,z:40,yaw:0});
fs.writeFileSync(D+'clic.json',JSON.stringify({format:1,monde:'world',meubles:[F('pc',40),F('coffre',43),F('chair',46)]}));
const b=m.createBot({host:'127.0.0.1',username:'Testeur',version:'1.21.11',auth:'offline'});
b.on('message',x=>console.log('chat:',x.toString()));b.on('kicked',r=>console.log('KICK',JSON.stringify(r)));b.on('error',e=>console.log('ERR',e.message));
b.on('resourcePack',()=>b.acceptResourcePack&&b.acceptResourcePack());
b.once('spawn',async()=>{try{await w(1500);srv('op Testeur');srv('gamemode creative Testeur');srv('tp Testeur 41.5 -60 42.5');await w(1500);
for(const c of ['//pos1 38,-61,36','//pos2 48,-56,44','/directworld exporter parjoueur','/directworld poser clic']){b.chat(c);await w(1800);}
const click=async x=>{const p=new Vec3(x,-60,40);const bl=b.blockAt(p);console.log('bloc',x,bl&&bl.name);
 if(bl&&bl.name!='air'){await b.lookAt(p.offset(.5,.5,.9),true);await b.activateBlock(bl,new Vec3(0,0,1),new Vec3(.5,.5,1));await w(800);}};
await click(40);
b.once('windowOpen',async win=>{console.log('FENETRE',win.slots.length);});
await b.creative.setInventorySlot(36,new (require('prismarine-item')(b.registry))(b.registry.itemsByName.diamond.id,5));
await w(300);await click(43);
if(b.currentWindow){const n=b.currentWindow.inventoryStart;const s=b.currentWindow.slots.findIndex((i,k)=>i&&k>=n&&i.name=='diamond');console.log('diamants en case',s);await b.clickWindow(s,0,1);await w(500);console.log('dans coffre',b.currentWindow.slots.slice(0,n).filter(Boolean).map(i=>i.name+i.count));b.closeWindow(b.currentWindow);await w(500);}
srv('tp Testeur 41.5 -60 52');await w(500);
b.chat('/directworld annuler clic');await w(2000);
console.log('au sol',Object.values(b.entities).filter(e=>e.name=='item').map(e=>{const i=e.getDroppedItem&&e.getDroppedItem();return i?i.name+i.count:'?'}));
console.log('apres',[40,43,46].map(x=>b.blockAt(new Vec3(x,-60,40)).name));
}catch(e){console.log('ERREUR',e)}b.quit();setTimeout(()=>process.exit(),300)});
