// Láminas de cada zona, sacadas del propio visor 3D: la zona encendida en su sitio exacto.
// node laminas.cjs <carpeta del visor> <salida> <ancho> <alto> <vista|propia> [zona…]   → <zona>.png y toques.json (dónde queda cada una en la imagen)
const http = require('http'), fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const [,, dir, sal, W, H, vista, ...solo] = process.argv, T = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.woff2': 'font/woff2' };
const Z = {   // zona: [modo, qué se enciende, vista propia para los vídeos]
  frontal: ['capas', { p: ['Lóbulo frontal'] }, [.8, .22, .62]], parietal: ['capas', { p: ['Lóbulo parietal'] }, [.86, .55, -.25]], temporal: ['capas', { p: ['Lóbulo temporal'] }, [1, -.05, .25]], occipital: ['capas', { p: ['Lóbulo occipital'] }, [.62, .2, -.8]],
  cerebelo: ['capas', { p: ['Cerebelo'] }, [.7, -.12, -.75]], tronco: ['dentro', { p: ['Tronco del encéfalo'] }, [.86, -.02, .5]], broca: ['capas', { a: [44, 45] }, [.86, .1, .55]], wernicke: ['capas', { a: [22], z: -.05 }, [1, .12, -.25]],
  talamo: ['dentro', { p: ['Tálamo'] }], hipotalamo: ['dentro', { p: ['Hipotálamo'] }], amigdala: ['dentro', { p: ['Amígdala'] }], hipocampo: ['dentro', { p: ['Hipocampo'] }], insula: ['dentro', { p: ['Ínsula'] }], cingulo: ['dentro', { p: ['Lóbulo límbico (cíngulo)'] }],
  ganglios: ['dentro', { p: ['Núcleo caudado', 'Putamen', 'Globo pálido'] }], accumbens: ['dentro', { p: ['Núcleo accumbens'] }], calloso: ['dentro', { p: ['Cuerpo calloso'] }], hipofisis: ['dentro', { p: ['Hipófisis'] }], pineal: ['dentro', { p: ['Glándula pineal'] }],
  sustancia: ['dentro', { p: [], nuevo: [[10, -18, -12, 6, 7, 3.2], [-10, -18, -12, 6, 7, 3.2], [3.5, -16, -13, 2.6, 3.4, 2.4], [-3.5, -16, -13, 2.6, 3.4, 2.4]] }],     // sustancia negra y área tegmental (coordenadas MNI)
};
const s = http.createServer((r, a) => { const u = decodeURIComponent(r.url.split('?')[0]), f = path.join(dir, u === '/' ? 'index.html' : u); fs.readFile(f, (e, b) => { a.writeHead(e ? 404 : 200, { 'content-type': T[path.extname(f)] ?? 'application/octet-stream' }); a.end(b); }); }).listen(0, async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), toques = {}; fs.mkdirSync(sal, { recursive: true });
  for (const [id, [modo, sel, propia]] of Object.entries(Z)) {
    if (solo.length && !solo.includes(id)) continue;
    const p = await b.newPage({ viewport: { width: +W, height: +H } }); p.on('pageerror', (e) => console.log(id, 'ERROR', e.message));
    await p.goto(`http://127.0.0.1:${s.address().port}/?modo=${modo}&d=${modo === 'dentro' ? .12 : 0}&foto&quieto`); await p.waitForFunction('globalThis.visor', { timeout: 90000 });
    toques[id] = await p.evaluate(([sel, dirv, modo, zoom]) => {
      const { ponSel, THREE, raiz, corteza, mallas, U, S, camara, ctl, vista, fotograma, para, H } = visor; para(); ponSel({ a: sel.a, p: sel.p }); U.uSelC.value.set('#ff9526');
      if (sel.z !== undefined) for (const m of corteza) { const q = m.geometry.attributes.aSel, o = m.geometry.attributes.position; for (let i = 0; i < q.count; i++) q.array[i] *= Math.min(1, Math.max(0, (sel.z - o.getZ(i)) / .05 + .5)); q.needsUpdate = true; }
      const E = .005714285714, luces = [];
      for (const [x, y, z, a, b2, c] of sel.nuevo ?? []) { const m = new THREE.Mesh(new THREE.SphereGeometry(1, 40, 28), new THREE.MeshStandardMaterial({ color: '#ffb64d', emissive: '#ff9a2e', emissiveIntensity: 1.5, roughness: .5 })); m.position.set(-x * E, (z - 8) * E, (y + 18) * E); m.scale.set(a * E, c * E, b2 * E); m.rotation.x = .35; raiz.add(m); luces.push(m); }
      vista(null, dirv); ctl.autoRotate = false; const pinta = visor.render.render; visor.render.render = () => {}; for (let i = 0; i < 90; i++) fotograma(.05); visor.render.render = pinta; raiz.scale.setScalar(1); raiz.updateMatrixWorld(true);
      // La zona, encendida y por delante; lo demás, en cristal, para que se vea dónde está sin que nada la tape
      const { render, escena, cristal } = visor, dentro = modo === 'dentro', luce = (m) => sel.p?.includes(m.userData.nombre) || (sel.p?.includes('Tronco del encéfalo') && m.userData.capa === 'tronco');
      if (dentro) { const tenue = cristal.clone(); Object.assign(tenue.uniforms, cristal.uniforms, { uAl: { value: .55 }, uSel: { value: 0 } }); escena.traverse((o) => { if (o.isLine || o.isLineSegments || (o.isMesh && !mallas.includes(o) && !luces.includes(o) && o.material.uniforms?.uA)) o.visible = false; });
        const oro = new THREE.MeshPhysicalMaterial({ color: '#ff9d3a', emissive: '#ff6a00', emissiveIntensity: .34, roughness: .42, clearcoat: .35, clearcoatRoughness: .3 });
        for (const m of mallas) { if (luce(m)) { m.material = corteza.includes(m) ? oro.clone() : oro; if (corteza.includes(m)) { m.material.side = 2; m.geometry.setDrawRange(0, m.userData.fuera); } m.renderOrder = 50; m.visible = m.userData.lado !== -1 || !corteza.includes(m); } else if (!corteza.includes(m)) { m.material = tenue; if (m.userData.nombre === 'Sustancia blanca' || m.userData.capa === 'ventriculos') m.visible = false; } }
        for (const m of luces) { m.material = oro; m.renderOrder = 50; }
        // halo suave alrededor de la zona
        const caja = new THREE.Box3(); for (const m of [...mallas.filter((x) => luce(x) && x.visible), ...luces]) caja.expandByObject(m); const c = caja.getCenter(new THREE.Vector3()), t = Math.max(.16, caja.getSize(new THREE.Vector3()).length() * .85), cv = document.createElement('canvas'); cv.width = cv.height = 256; const g = cv.getContext('2d'), gr = g.createRadialGradient(128, 128, 0, 128, 128, 128); gr.addColorStop(0, 'rgba(255,160,70,.60)'); gr.addColorStop(.35, 'rgba(255,150,60,.25)'); gr.addColorStop(1, 'rgba(255,140,60,0)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 256);
        const h = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(cv), depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor })); h.position.copy(c); h.scale.setScalar(Math.min(t * 1.9, .62 + t * .35)); h.renderOrder = 40; escena.add(h); }
      camara.zoom = zoom; camara.updateProjectionMatrix(); camara.updateMatrixWorld(); render.render(escena, camara);
      const P = [], v = new THREE.Vector3(), cam = camara.position.clone().normalize(), pon = (o) => { v.project(camara); P.push([(v.x + 1) / 2 * innerWidth, (1 - v.y) / 2 * innerHeight]); };
      for (const m of corteza) { if (m.position.x + (m.userData.lado ?? 1) * 0 < -9 || m.userData.lado < 0) continue; const q = m.geometry.attributes.aSel, o = m.geometry.attributes.position, n = m.geometry.attributes.normal; for (let i = 0; i < q.count; i += 3) if (q.array[i] > .5) { v.fromBufferAttribute(n, i); if (v.dot(cam) < .1) continue; v.fromBufferAttribute(o, i); m.localToWorld(v); pon(); } }
      for (const m of mallas) if (!corteza.includes(m) && m.userData.luce && m.userData.lado !== -1) { const o = m.geometry.attributes.position; for (let i = 0; i < o.count; i += 5) { v.fromBufferAttribute(o, i); m.localToWorld(v); pon(); } }
      for (const m of luces) { const o = m.geometry.attributes.position; for (let i = 0; i < o.count; i += 9) { v.fromBufferAttribute(o, i); m.localToWorld(v); pon(); } }
      const r = (k, f) => { const a = P.map((q) => q[k]).sort((x, y) => x - y); return a[Math.floor(f * (a.length - 1))]; }; if (!P.length) return null; const x0 = r(0, .06), x1 = r(0, .94), y0 = r(1, .06), y1 = r(1, .94); return [(x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2].map(Math.round);
    }, [sel, vista === 'propia' ? propia ?? [.86, .12, .5] : [1, .1, .04], modo, vista === 'propia' ? 1.1 : 1.14]);
    await p.screenshot({ path: `${sal}/${id}.png`, timeout: 90000 }); console.log(id, JSON.stringify(toques[id])); await p.close();
  }
  const f = `${sal}/toques.json`, antes = fs.existsSync(f) ? JSON.parse(fs.readFileSync(f)) : {}; fs.writeFileSync(f, JSON.stringify({ ...antes, ...toques })); await b.close(); s.close();
});
