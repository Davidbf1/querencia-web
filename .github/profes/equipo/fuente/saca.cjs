const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
(async()=>{const s=http.createServer((q,r)=>{const f=path.join(__dirname,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{r.writeHead(e?404:200,{'content-type':f.endsWith('.js')?'text/javascript':'text/html'});r.end(d)})}).listen(8123);
const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']}),p=await b.newPage();p.on('pageerror',e=>console.log('ERR',e.message));p.on('console',m=>m.type()=='error'&&console.log(m.text()));
await p.goto('http://localhost:8123/escena.html');await p.waitForFunction('window.listo',null,{timeout:60000});const N=process.argv.length>2?process.argv.slice(2):await p.evaluate('nombres'),M=fs.existsSync('sal/equipo.json')?JSON.parse(fs.readFileSync('sal/equipo.json')):{};
for(const n of N){const r=await p.evaluate(n=>pinta(n),n);fs.writeFileSync(`sal/${n}.png`,Buffer.from(r.png.split(',')[1],'base64'));delete r.png;M[n]=r}
for(const [n,g] of Object.entries(await p.evaluate('GIROS')))for(let i=0;i<g.length;i++){const r=await p.evaluate(([n,g])=>pinta(n,g),[n,g[i]]);fs.writeFileSync(`sal/${n}-${i}.png`,Buffer.from(r.png.split(',')[1],'base64'));delete r.png;M[`${n}-${i}`]=r}
fs.writeFileSync('sal/equipo.json',JSON.stringify(M));await b.close();s.close()})()
