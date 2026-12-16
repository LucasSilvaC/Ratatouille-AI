const { chromium } = require(process.argv[2]); const c=require(process.argv[3]); const out=process.argv[4]; const fs=require('fs'),path=require('path'); fs.mkdirSync(out,{recursive:true});
const B='http://127.0.0.1:3000';
const extra = () => { const f=()=>{ const s=document.createElement('style'); s.textContent=`nextjs-portal{display:none!important} html{scroll-behavior:auto!important}
 #cur{position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none;width:34px;height:34px;transform:translate(-100px,-100px);transition:none}
 #cur svg{width:100%;height:100%;filter:drop-shadow(0 3px 4px rgba(0,0,0,.35));transition:transform .12s}
 #cur.down svg{transform:scale(.8)}
 .onda-clique{position:fixed;z-index:2147483646;pointer-events:none;width:16px;height:16px;margin:-8px 0 0 -8px;border-radius:50%;border:4px solid #B9472B;animation:oc .55s ease-out forwards}
 @keyframes oc{to{transform:scale(4.5);opacity:0}}`; document.head.appendChild(s);
 const d=document.createElement('div'); d.id='cur'; d.innerHTML='<svg viewBox="0 0 24 24"><path d="M4 2l16 9.5-7 1.6-3.6 6.9z" fill="#242A26" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>'; document.body.appendChild(d);
 addEventListener('mousemove',e=>d.style.transform=`translate(${e.clientX-6}px,${e.clientY-4}px)`,true);
 addEventListener('mousedown',e=>{d.classList.add('down'); const o=document.createElement('i'); o.className='onda-clique'; o.style.left=e.clientX+'px'; o.style.top=e.clientY+'px'; document.body.appendChild(o); setTimeout(()=>o.remove(),600);},true);
 addEventListener('mouseup',()=>d.classList.remove('down'),true); };
 document.readyState==='loading'?addEventListener('DOMContentLoaded',f):f(); };
(async()=>{ const b=await chromium.launch();
 const login=await b.newContext({baseURL:B}); const lp=await login.newPage(); await lp.goto('/login'); await lp.getByLabel('Nome de usuário').fill(c.user); await lp.getByLabel('Senha',{exact:true}).fill(c.pass); await lp.getByRole('button',{name:'Entrar',exact:true}).click(); await lp.waitForURL(/\/$/); const st=await login.storageState(); await login.close();
 const marcas={};
 async function clipe(nome, url, vp, acao, mobile=false, prep=null){ if(process.argv[5] && !process.argv[5].split(',').includes(nome)) return;
   const ctx=await b.newContext({storageState:st,baseURL:B,viewport:vp,deviceScaleFactor:1,recordVideo:{dir:out,size:vp},...(mobile?{isMobile:true,hasTouch:true}:{})});
   await ctx.addInitScript(extra); const t0=Date.now(); const p=await ctx.newPage(); await p.goto(url); await p.waitForLoadState('networkidle'); await p.waitForTimeout(700);
   if(prep){ await prep(p); await p.waitForTimeout(600); }
   await p.mouse.move(vp.width*0.62, vp.height*0.55); await p.waitForTimeout(150);
   const ini=(Date.now()-t0)/1000;
   let pos=[0,0]; const mover=async(loc,dx=0.5,dy=0.5)=>{ await loc.waitFor(); let b0=await loc.boundingBox(); const H=p.viewportSize().height; if(b0.y<110||b0.y>H-300){ const d=b0.y-H*0.45; const n=Math.max(8,Math.round(Math.abs(d)/35)); for(let i=0;i<n;i++){ await p.mouse.wheel(0,d/n); await p.waitForTimeout(16);} } await p.waitForTimeout(250); let r=await loc.boundingBox(); pos=[r.x+r.width*dx, r.y+r.height*dy]; await p.mouse.move(pos[0],pos[1],{steps:22}); await p.waitForTimeout(120); const r2=await loc.boundingBox(); if(Math.abs(r2.y-r.y)>2){ r=r2; pos=[r.x+r.width*dx, r.y+r.height*dy]; await p.mouse.move(pos[0],pos[1],{steps:6}); } };
   const clicar=async(loc,dx=0.5,dy=0.5)=>{ await mover(loc,dx,dy); console.log('  em', p.url().slice(-12), await p.evaluate(([x,y])=>{const e=document.elementFromPoint(x,y); return e? e.tagName+':'+(e.textContent||'').trim().slice(0,30):'-'}, pos)); await p.mouse.click(pos[0],pos[1],{delay:90}); await p.waitForTimeout(250); const cb=await loc.locator('input[type=checkbox]').count().catch(()=>0); if(cb) console.log('  marcado', await loc.locator('input[type=checkbox]').first().isChecked()); };
   const rolar=async(px,passos=30)=>{ for(let i=0;i<passos;i++){ await p.mouse.wheel(0,px/passos); await p.waitForTimeout(16);} await p.waitForTimeout(200); };
   await acao({p,mover,clicar,rolar}); await p.waitForTimeout(800);
   const fim=(Date.now()-t0)/1000; const v=p.video(); await ctx.close(); fs.renameSync(await v.path(), path.join(out,`bruto-${nome}.webm`)); marcas[nome]={ini,fim}; console.log(nome,ini.toFixed(2),fim.toFixed(2));
 }
 const D={width:1440,height:900};
 await clipe('perfil','/formulario',D, async({p,clicar,rolar})=>{
   await clicar(p.getByRole('textbox',{name:'Nome'}),0.3); await p.keyboard.type('Ana',{delay:110});
   await rolar(1500,45);
   await clicar(p.locator('label').filter({hasText:/^Lactose/}).first(),0.12);
   await rolar(330,18);
   await clicar(p.locator('label').filter({hasText:/^Hipertensão/}).first(),0.12);
   await clicar(p.locator('label').filter({hasText:/^Doença renal crônica/}).first(),0.12);
   await p.waitForTimeout(500); await rolar(220,12); await p.mouse.move(640,820,{steps:20}); await p.waitForTimeout(700); });
 await clipe('catalogo','/ingredientes',D, async({p,clicar,rolar})=>{
   await clicar(p.getByPlaceholder('Descrição, código ou classe'),0.25); await p.keyboard.type('feijão',{delay:90});
   await clicar(p.getByRole('button',{name:'Buscar'})); await p.waitForLoadState('networkidle'); await p.waitForTimeout(600);
   await clicar(p.getByRole('button',{name:'Cartões'})); await p.waitForTimeout(400); await rolar(700,40); });
 // Semana real (conta com planejamento): do topo até a grade, filtros e troca de semana.
 await clipe('semana','/',D, async({p,clicar,rolar})=>{
   await p.waitForTimeout(500); await rolar(1380,50);
   await clicar(p.getByRole('button',{name:'Almoço',exact:true})); await p.waitForTimeout(350);
   await clicar(p.getByRole('button',{name:'Jantar',exact:true})); await p.waitForTimeout(350);
   await clicar(p.getByRole('button',{name:'Todas',exact:true})); await p.waitForTimeout(300);
   await clicar(p.getByRole('button',{name:'Próxima semana'})); await p.waitForTimeout(700);
   await clicar(p.getByRole('button',{name:'Hoje',exact:true})); await p.waitForTimeout(500); });
 // Abrir uma refeição da grade e ver os alimentos do dia.
 const grade=async(p)=>{ await p.getByRole('button',{name:/^Jantar, quinta-feira, 17 de dezembro/}).evaluate(e=>e.scrollIntoView({block:'center'})); };
 await clipe('refeicao','/',D, async({p,mover,clicar,rolar})=>{
   await clicar(p.getByRole('button',{name:/^Jantar, quinta-feira, 17 de dezembro/})); await p.waitForTimeout(900);
   const itens=p.getByRole('button',{name:/^Trocar /}); await itens.first().waitFor();
   const n=await itens.count(); for(let k=0;k<n;k++){ await mover(itens.nth(k),-6,0.5); await p.waitForTimeout(200); } }, false, grade);
 // Troca por rede neural (SOM): abre, cancela, abre outro e aplica; mostra o antes e o depois.
 const detalhe=async(p)=>{ await grade(p); await p.getByRole('button',{name:/^Jantar, quinta-feira, 17 de dezembro/}).click(); const t=p.getByRole('button',{name:/^Trocar /}); await t.first().waitFor(); await t.first().evaluate(e=>e.scrollIntoView({block:'center'})); };
 await clipe('troca','/',D, async({p,mover,clicar})=>{
   const itens=p.getByRole('button',{name:/^Trocar /}); const nomes=await itens.evaluateAll(es=>es.map(e=>e.getAttribute('aria-label'))); console.log('  antes',JSON.stringify(nomes));
   const dlg=p.getByRole('dialog');
   await clicar(itens.nth(nomes.length-1)); await dlg.getByRole('button',{name:'Aplicar troca'}).first().waitFor({timeout:30000}); await p.waitForTimeout(700);
   await clicar(dlg.getByRole('button',{name:'Cancelar'})); await dlg.waitFor({state:'hidden'}); await p.waitForTimeout(500);
   await clicar(itens.nth(0)); await dlg.getByRole('button',{name:'Aplicar troca'}).first().waitFor({timeout:30000}); await p.waitForTimeout(500);
   const ops=dlg.getByRole('button',{name:'Aplicar troca'}); const no=await ops.count();
   for(let k=Math.min(no,3)-1;k>=0;k--){ await mover(ops.nth(k)); await p.waitForTimeout(250); }
   await clicar(ops.first()); await dlg.waitFor({state:'hidden',timeout:30000}); await p.waitForTimeout(600);
   console.log('  depois',JSON.stringify(await itens.evaluateAll(es=>es.map(e=>e.getAttribute('aria-label')))));
   await mover(itens.first(),-6,0.5); await p.waitForTimeout(900); }, false, detalhe);
 // Celular: rola até a semana, abre um dia e os detalhes.
 await clipe('celular','/',{width:390,height:844}, async({p,clicar,rolar})=>{
   await rolar(1650,50); await p.waitForTimeout(250);
   await clicar(p.locator('summary').filter({hasText:/quinta-feira, 17/i})); await p.waitForTimeout(500);
   await rolar(420,30); await p.waitForTimeout(300); await rolar(380,30); await p.waitForTimeout(400); }, true);
 const mf=path.join(out,'marcas.json'); fs.writeFileSync(mf,JSON.stringify({...(fs.existsSync(mf)?JSON.parse(fs.readFileSync(mf)):{}),...marcas}));
 await b.close(); })();
