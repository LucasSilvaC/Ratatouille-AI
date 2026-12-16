const { chromium } = require(process.argv[2]); const fs=require('fs'); const dir=process.argv[3], out=process.argv[4]; fs.mkdirSync(out,{recursive:true});
(async()=>{ const b=await chromium.launch(); const p=await b.newPage();
 const fs2=fs.readdirSync(dir).filter(f=>/^q\d+\.png$/i.test(f)).sort((a,b)=>+a.slice(1,-4)-+b.slice(1,-4));
 for(const f of fs2){ const b64=fs.readFileSync(dir+'/'+f).toString('base64');
   const j=await p.evaluate(async s=>{ const i=new Image(); i.src='data:image/png;base64,'+s; await i.decode(); const c=document.createElement('canvas'); c.width=i.width;c.height=i.height; c.getContext('2d').drawImage(i,0,0); return c.toDataURL('image/jpeg',0.95).split(',')[1]; }, b64);
   fs.writeFileSync(out+'/'+f.replace(/png$/i,'jpg').toLowerCase(), Buffer.from(j,'base64')); }
 console.log(fs2.length); await b.close(); })();
