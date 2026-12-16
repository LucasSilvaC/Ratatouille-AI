const { chromium } = require(process.argv[2]); const out=process.argv[4]; const fs=require('fs'); fs.mkdirSync(out,{recursive:true});
const FPS=30, so=process.argv[5]?process.argv[5].split(',').map(Number):null;
(async()=>{ const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required']});
 const p=await (await b.newContext({viewport:{width:1920,height:1080}})).newPage(); p.on('pageerror',e=>console.log('erro:',e.message));
 await p.goto(process.argv[3]+'?gravar&quadro'); await p.waitForFunction(()=>window.carregado===true,null,{timeout:60000});
 const DUR=await p.evaluate(()=>DURACAO); // duração vem do pitch.html
 const quadros = so ? so.map(t=>Math.round(t*FPS)) : [...Array(DUR*FPS).keys()];
 const t0=Date.now();
 // aquece: avança os quadros anteriores ao primeiro pedido para os ratinhos chegarem
 let ult=-1;
 for (const q of quadros){ for(let k=ult+1;k<q;k++){ if(so) await p.evaluate(t=>window.passo(t),k/FPS);} await p.evaluate(t=>window.passo(t),q/FPS); ult=q;
   const arq=`${out}/q${String(q).padStart(4,'0')}.png`; if(!so && fs.existsSync(arq) && fs.statSync(arq).size>1000) continue;
   for(let k=0;;k++){ try{ await p.screenshot({path:arq,timeout:90000}); break; }catch(e){ console.log('retry',q,e.message.split('\n')[0]); if(k>=3) throw e; await p.waitForTimeout(2000);} } if(q%90===0) console.log('quadro',q,((Date.now()-t0)/1000).toFixed(0)+'s'); }
 await b.close(); })();
