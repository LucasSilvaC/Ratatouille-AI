const { chromium } = require(process.argv[2]);
(async()=>{ const b=await chromium.launch(); const p=await b.newPage(); p.on('pageerror',e=>console.log('erro',e.message));
 await p.goto(process.argv[3]+'?quadro'); await p.waitForFunction(()=>window.Musica);
 console.log(await p.evaluate(async()=>{ const buf=await Musica.renderizar(); const d=buf.getChannelData(0); const out=[];
  for(let s=0;s<Musica.DUR;s+=2.5){ let pk=0,sq=0,n=0; for(let i=s*48000;i<(s+2.5)*48000;i++){pk=Math.max(pk,Math.abs(d[i]));sq+=d[i]*d[i];n++;} out.push(`${s}s pico ${pk.toFixed(2)} rms ${Math.sqrt(sq/n).toFixed(3)}`);} return out.join('\n'); }));
 await b.close(); })();
