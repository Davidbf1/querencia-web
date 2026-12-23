// Vista previa animada de cada modo (para la app): node previa.cjs <carpeta del visor> <salida> <lado> [modo…]  → <modo>/000.png…
const http=require('http'),fs=require('fs'),path=require('path'),{chromium}=require('playwright');const [,,dir,sal,L,...solo]=process.argv,T={'.html':'text/html','.js':'text/javascript','.json':'application/json'};
const N=72,EXTRA=10,M={capas:['modo=capas',0],zonas:['modo=zonas',.62],dentro:['modo=dentro',.0],areas:['modo=areas',1],accion:['modo=accion&accion=musica:1',0],avanzado:['modo=avanzado',.55]};
const s=http.createServer((r,a)=>{const u=r.url.split('?')[0],f=path.join(dir,u==='/'?'index.html':u);fs.readFile(f,(e,b)=>{a.writeHead(e?404:200,{'content-type':T[path.extname(f)]??'application/octet-stream'});a.end(b)})}).listen(0,async()=>{
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 for(const [m,[q,tope]] of Object.entries(M)){if(solo.length&&!solo.includes(m))continue;fs.mkdirSync(`${sal}/${m}`,{recursive:true});const p=await b.newPage({viewport:{width:+L,height:+L}});p.on('pageerror',e=>console.log(m,e.message));await p.goto(`http://127.0.0.1:${s.address().port}/?${q}&foto&quieto`);await p.waitForFunction('globalThis.visor',{timeout:90000});
  await p.evaluate(()=>{visor.para();const R=visor.render,o=R.render;R.render=()=>{};for(let i=0;i<70;i++)visor.fotograma(.05);R.render=o;visor.radio=visor.camara.position.length();});
  for(let i=0;i<N+EXTRA;i++){await p.evaluate(([i,N,m,tope])=>{const f=2*Math.PI*i/N,w=.5-.5*Math.cos(f),sl=document.querySelector('input[type=range]');const d=m==='capas'?w*.72:tope*w;if(m!=='accion')visor.pon(d);
    const a0={capas:.95,zonas:1.35,dentro:1.0,areas:1.35,accion:1.1,avanzado:1.0}[m],a=a0+Math.sin(f)*.42,r=visor.camara.position.length();visor.camara.position.set(Math.sin(a)*r,r*.16,Math.cos(a)*r);const o=visor.render.render;visor.render.render=()=>{};visor.fotograma(1/14.4);visor.render.render=o;visor.fotograma(0);},[i,N,m,tope]);
   fs.writeFileSync(`${sal}/${m}/${String(i).padStart(3,'0')}.png`,await p.screenshot({timeout:60000}));}
  console.log(m,'hecho');await p.close();}
 await b.close();s.close()});
