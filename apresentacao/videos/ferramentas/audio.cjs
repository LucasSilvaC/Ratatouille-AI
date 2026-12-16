const { chromium } = require(process.argv[2]); const fs=require('fs');
(async()=>{ const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']}); const p=await b.newPage();
 p.on('pageerror',e=>console.log('erro',e.message));
 await p.goto(process.argv[3]+'?quadro'); await p.waitForFunction(()=>window.Musica);
 const b64=await p.evaluate(async()=>{ const buf=await Musica.renderizar();
   // pico para checar volume
   let pk=0; for(const ch of [0,1]){const d=buf.getChannelData(ch); for(let i=0;i<d.length;i+=7) pk=Math.max(pk,Math.abs(d[i]));} console.log('pico',pk.toFixed(3));
   const ac=new AudioContext({sampleRate:48000}); const dest=ac.createMediaStreamDestination(); const s=ac.createBufferSource(); s.buffer=buf; s.connect(dest);
   const rec=new MediaRecorder(dest.stream,{mimeType:'audio/webm;codecs=opus',audioBitsPerSecond:192000}); const partes=[]; rec.ondataavailable=e=>partes.push(e.data);
   const fim=new Promise(r=>rec.onstop=r); rec.start(); s.start(); await new Promise(r=>s.onended=r); await new Promise(r=>setTimeout(r,300)); rec.stop(); await fim;
   const ab=await new Blob(partes).arrayBuffer(); let str=''; const u=new Uint8Array(ab); for(let i=0;i<u.length;i+=32768) str+=String.fromCharCode(...u.subarray(i,i+32768)); return btoa(str); });
 fs.writeFileSync(process.argv[4],Buffer.from(b64,'base64')); await b.close(); })();
