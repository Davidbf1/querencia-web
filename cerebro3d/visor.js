// Cerebro 3D de Querencia. Corteza real (con sus surcos), sustancia blanca, fibras, piezas de dentro y corte de verdad.
// Modos: capas (se pela de fuera adentro) · zonas (lóbulos) · dentro (cristal y corte) · areas (Brodmann, se despliega) · accion · avanzado (todas las piezas)
import * as THREE from 'three';
import { OrbitControls } from './lib/OrbitControls.js';
import { DETALLE } from './detalle.js';
import { AREAS, REGION } from './brodmann.js';
import { ACCIONES } from './acciones.js';

const $ = (s) => document.querySelector(s), Q = new URLSearchParams(location.search), foto = Q.has('foto'), QUIETO = matchMedia('(prefers-reduced-motion: reduce)').matches;
const SUMA = { transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }; // luz que se suma sin tapar el fondo
const V3 = (...a) => new THREE.Vector3(...a), col = (h) => new THREE.Color(h), lim = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), tramo = (x, a, b) => { const t = lim((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const ICONO = {
  play: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 4.6v14.8c0 .9 1 1.5 1.8 1l11.6-7.4c.7-.5.7-1.5 0-2L8.8 3.6C8 3.100 7 3.700 7 4.600z"/></svg>', pausa: '<svg viewBox="0 0 24 24" fill="currentColor"><rect x="5.500" y="4" width="4.600" height="16" rx="1.600"/><rect x="13.900" y="4" width="4.600" height="16" rx="1.600"/></svg>',
  giro: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 12a8 8 0 1 1-2.600-5.900"/><path d="M20.500 3v4.500H16"/></svg>', x: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.600" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>',
};
const CARA = { lado: '<path d="M4 13c0-5 4-8 8.500-8S21 8 21 12c0 3-2 4-5 4h-3l-1 4H9l-.5-4C6 16 4 15.500 4 13z"/><path d="M8 11c2-2 4 1 6-1s3 0 4 .5"/>', frente: '<path d="M12 5c-4 0-8 2.500-8 7.500S8 19 12 19s8-1.500 8-6.500S16 5 12 5zM12 5v14"/>', arriba: '<ellipse cx="12" cy="12" rx="7.500" ry="9"/><path d="M12 3v18M8 8c1.500 1 1.500 3 0 4M16 8c-1.500 1-1.500 3 0 4"/>', abajo: '<path d="M12 3c-4 0-7 3-7 8 0 3 2 4 4 4.500M12 3c4 0 7 3 7 8 0 3-2 4-4 4.500"/><circle cx="12" cy="17" r="4"/>', detras: '<path d="M12 4c-4.500 0-8 3-8 7.500S7 17 12 17s8-1 8-5.500S16.500 4 12 4zM12 4v13M7 17c0 2.500 2 4 5 4s5-1.500 5-4"/>', medial: '<path d="M4 13c0-5 4-8 8.500-8S21 8 21 12s-3 4-5 4-3 4-4 4-1-4-3-4-5 .5-5-3z"/><path d="M8 13c0-3 2-4 4.500-4S17 10 17 12"/>' };
const VISTAS = { lado: [1, .1, .04], frente: [.0, .08, 1], arriba: [.001, 1, -.06], abajo: [.001, -1, .12], detras: [0, .12, -1], medial: [1, .08, .04], dentro: [.86, .16, .5] };
const NOMV = { lado: 'De lado', frente: 'De frente', arriba: 'Desde arriba', abajo: 'Desde abajo', detras: 'Desde detrás', medial: 'Por la mitad' };
const LOB = [null, 'Lóbulo frontal', 'Lóbulo parietal', 'Lóbulo temporal', 'Lóbulo occipital', 'Lóbulo límbico (cíngulo)', 'Ínsula'];
const CORTO = (n) => n.replace('Lóbulo límbico (cíngulo)', 'Cíngulo').replace('Polígono de Willis (arterias)', 'Arterias').replace('Protuberancia (puente)', 'Puente').replace('Diencéfalo ventral', 'Hipotálamo y vecinos').replace('Lóbulo ', '').replace(/^./, (c) => c.toUpperCase());
const COL = { 'Lóbulo frontal': '#f7a48c', 'Lóbulo parietal': '#b99cf0', 'Lóbulo temporal': '#7fd3a6', 'Lóbulo occipital': '#86b8f2', 'Lóbulo límbico (cíngulo)': '#f28fbd', 'Ínsula': '#f7b767', 'Cerebelo': '#8fdcc0', 'Mesencéfalo': '#c25a86', 'Protuberancia (puente)': '#ee9dbd', 'Bulbo raquídeo': '#f0917c', 'Tronco del encéfalo': '#ee9dbd',
  'Hipocampo': '#53d0c6', 'Amígdala': '#ff7d5e', 'Tálamo': '#a184ea', 'Hipotálamo': '#d6a6f2', 'Cuerpos mamilares': '#f4d4ee', 'Glándula pineal': '#ffc06a', 'Hipófisis': '#ff9d4d', 'Núcleo caudado': '#5b97ec', 'Putamen': '#35a9ad', 'Globo pálido': '#6fce93', 'Núcleo accumbens': '#ffd34f', 'Cuerpo calloso': '#fbf0e6', 'Comisura anterior': '#fbf0e6', 'Fórnix': '#ffdcc6', 'Cápsula interna': '#e8dcf4',
  'Ventrículo lateral': '#8fd0ff', 'Tercer ventrículo': '#8fd0ff', 'Cuarto ventrículo': '#8fd0ff', 'Acueducto cerebral': '#8fd0ff', 'Polígono de Willis (arterias)': '#d3372f', 'Sustancia blanca': '#f6e8da', 'Diencéfalo ventral': '#d6a6f2' };
const GRUPO = { corteza: ['Corteza', '#f0a296'], blanca: ['Sustancia blanca', '#f6e8da'], limbico: ['Emoción y memoria', '#53d0c6'], nucleos: ['Núcleos', '#a184ea'], ventriculos: ['Ventrículos', '#8fd0ff'], tronco: ['Tronco', '#ee9dbd'], cerebelo: ['Cerebelo', '#8fdcc0'], arterias: ['Arterias', '#d3372f'] };
DETALLE['Núcleo accumbens'] ??= { f: 'El centro del circuito de recompensa: une las ganas con la acción. Se activa al esperar algo bueno, incluso más que al recibirlo.', c: ['Mesencéfalo', 'Lóbulo frontal', 'Amígdala', 'Hipocampo', 'Globo pálido'], l: 'Recibe dopamina del mesencéfalo; sus neuronas usan GABA. También tiene receptores de opioides naturales y de oxitocina.', b: 'Las recompensas pequeñas, cercanas y reales (terminar una tarea, moverte, ver a alguien) lo mantienen sano. Las adicciones lo secuestran.', d: 'Su nombre completo, «nucleus accumbens septi», quiere decir «el núcleo recostado sobre el septo».' };
const AREA = Object.fromEntries(AREAS.map((a) => [a.n, a])), AREA_DE = (n) => AREA[n] ?? (n >= 13 && n <= 16 ? AREA['14-16'] ?? AREA['13'] : undefined);

// ———————————————————————————————————————————————— Escena
const escena = new THREE.Scene(), camara = new THREE.PerspectiveCamera(32, innerWidth / innerHeight, .05, 30), render = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: foto, powerPreference: 'high-performance' });
let dpr = Math.min(devicePixelRatio, 2); render.setPixelRatio(dpr); render.setSize(innerWidth, innerHeight); render.toneMapping = THREE.ACESFilmicToneMapping; render.toneMappingExposure = 1.02; render.localClippingEnabled = true; document.body.prepend(render.domElement);
render.domElement.setAttribute('role', 'img'); render.domElement.setAttribute('aria-label', 'Cerebro en tres dimensiones. Se gira con el dedo.');
{ // Luz de estudio de cine: una ventana cálida grande, un relleno lila y un contraluz melocotón
  const e = new THREE.Scene(); e.background = col('#241a3c'); const luz = (c, i, w, h, p) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: col(c).multiplyScalar(i), side: 2 })); m.position.set(...p); m.lookAt(0, 0, 0); e.add(m); };
  luz('#fff0e0', 7, 5, 5, [4, 6, 5]); luz('#b79cff', 3.2, 4, 7, [-7, 1, 2]); luz('#ffb99a', 5, 5, 3, [-3, 3, -7]); luz('#ffd9c9', 1.2, 9, 9, [0, -7, 1]); luz('#cfe2ff', 2, 2, 5, [7, 0, -3]);
  const p = new THREE.PMREMGenerator(render); escena.environment = p.fromScene(e, .03).texture; escena.environmentIntensity = .62;
}
const foco1 = new THREE.DirectionalLight('#fff1e2', 1.9), contra = new THREE.DirectionalLight('#ffab8c', 1.5), lila = new THREE.DirectionalLight('#a98bff', .8); escena.add(foco1, contra, lila);
const ctl = new OrbitControls(camara, render.domElement); Object.assign(ctl, { enableDamping: true, dampingFactor: .07, enablePan: false, autoRotate: !QUIETO, autoRotateSpeed: .9, minDistance: .7, maxDistance: 9, rotateSpeed: .75 });
camara.position.set(2.5, .5, 1.6);

// ———————————————————————————————————————————————— Datos
const barraC = $('#carga i'); let leido = 0;
async function baja(f, total) {
  const r = await fetch(f); if (!r.ok) throw Error(f); const L = r.body.getReader(), T = []; for (;;) { const { done, value } = await L.read(); if (done) break; T.push(value); if (total) { leido += value.length; barraC.style.width = `${lim(leido / total, .04) * 100}%`; } }
  const b = new Uint8Array(await new Blob(T).arrayBuffer()); if (b[0] !== 31 || b[1] !== 139) return b.buffer; // algunos servidores ya lo dan descomprimido
  if (globalThis.DecompressionStream) return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const { gunzipSync } = await import('./lib/fflate.module.js'); return gunzipSync(b).buffer;
}
const [D, B] = await Promise.all([fetch('cerebro.json').then((r) => r.json()), baja('cerebro.bin.gz', 4.77e6)]).catch((e) => { $('#carga span').textContent = 'No se ha podido cargar. Comprueba la conexión y vuelve a abrirlo.'; throw e; });
const TIPO = { int16: Int16Array, uint8: Uint8Array, uint16: Uint16Array, uint32: Uint32Array }, lee = ([o, n, t]) => new TIPO[t](B, o, n);
const pos = ([q, c, r]) => { const a = lee(q), v = new Float32Array(a.length); for (let i = 0; i < a.length; i++) v[i] = a[i] / 32767 * r + c[i % 3]; return v; };
function normales(p, f) {
  const n = new Float32Array(p.length); for (let i = 0; i < f.length; i += 3) {
    const a = f[i] * 3, b = f[i + 1] * 3, c = f[i + 2] * 3, x1 = p[b] - p[a], y1 = p[b + 1] - p[a + 1], z1 = p[b + 2] - p[a + 2], x2 = p[c] - p[a], y2 = p[c + 1] - p[a + 1], z2 = p[c + 2] - p[a + 2], x = y1 * z2 - z1 * y2, y = z1 * x2 - x1 * z2, z = x1 * y2 - y1 * x2;
    for (const k of [a, b, c]) { n[k] += x; n[k + 1] += y; n[k + 2] += z; }
  }
  for (let i = 0; i < n.length; i += 3) { const l = Math.hypot(n[i], n[i + 1], n[i + 2]) || 1; n[i] /= l; n[i + 1] /= l; n[i + 2] /= l; } return n;
}

// ———————————————————————————————————————————————— Materiales: una carne viva y suave, con pliegues profundos y destellos que viajan
const U = { uT: { value: 0 }, uInfla: { value: 0 }, uMezcla: { value: 0 }, uP: { value: Array.from({ length: 5 }, () => new THREE.Vector4(0, 0, 0, 9)) }, uPc: { value: col('#ffd9a8') }, uHondo: { value: 1 }, uSel: { value: 0 }, uSelC: { value: col('#ffae45') } };
const VERT_ATR = `attribute vec3 aI,aNI,cA,cB; attribute float aS,aCara,aSel,aBro; uniform float uInfla,uMezcla; varying vec3 vCol,vP0; varying float vS,vCara,vSel;`;
const VERT_POS = `vCol=mix(cA,cB,uMezcla); vS=aS; vCara=aCara; vSel=aSel; vP0=position;`;
const PELA_F = `float hondura(vec3 p){return p.y+.030*sin(p.x*21.+p.z*13.)+.022*sin(p.z*37.-p.x*17.)+.012*sin(p.x*61.+p.y*53.);} `;
const PULSO_F = `uniform vec4 uP[5]; uniform vec3 uPc; float onda(vec3 p){float s=0.;for(int i=0;i<5;i++){float d=distance(p,uP[i].xyz),e=uP[i].w; float r=e*.42; s+=exp(-pow((d-r)/.028,2.))*exp(-e*1.5)*smoothstep(0.,.15,e);} return s;} float grano(vec3 p){vec3 q=p*170.,i=floor(q),f=fract(q)-.5; float h=fract(sin(dot(i,vec3(12.98,78.23,37.71)))*43758.5); return step(.90,h)*smoothstep(.5,.1,length(f));} `;
function carne({ rug = .46, barniz = .35, propio = {} } = {}) {
  const m = new THREE.MeshPhysicalMaterial({ roughness: rug, clearcoat: barniz, clearcoatRoughness: .38, sheen: .55, sheenRoughness: .45, sheenColor: col('#ffb3a0'), side: 2, clippingPlanes: [] });
  m.userData.u = { uPela: { value: 0 }, uFunde: { value: 1 }, ...propio };
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, U, m.userData.u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + VERT_ATR).replace('#include <beginnormal_vertex>', 'vec3 objectNormal=normalize(mix(normal,aNI,uInfla));').replace('#include <begin_vertex>', `vec3 transformed=mix(position,aI,uInfla); ${VERT_POS}`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec3 vCol,vP0; varying float vS,vCara,vSel; uniform float uPela,uFunde,uT,uHondo,uSel,uInfla; uniform vec3 uSelC; ${PELA_F}${PULSO_F}`)
      .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>\n float borde=0.; if(uPela>.001){float k=mix(.60,-.62,uPela)-hondura(vP0); if(k<0.) discard; borde=smoothstep(.05,0.,k);} `)
      .replace('#include <color_fragment>', `float cav=smoothstep(.46,.80,vS)*(1.-.45*uInfla); vec3 baseC=vCol;
        if(vCara>1.5) baseC=vec3(.80,.36,.33); else if(vCara>.5) baseC=vec3(.86,.62,.52); else baseC*=mix(vec3(1.),vec3(.40,.17,.24),cav*uHondo);
        baseC=mix(baseC,mix(baseC*.40,vec3(.20,.13,.33),.42),uSel*(1.-vSel)); baseC=mix(baseC,mix(baseC,uSelC,.30),uSel*vSel); diffuseColor.rgb=baseC;`)
      .replace('#include <emissivemap_fragment>', `float ndv=saturate(dot(normalize(vNormal),normalize(vViewPosition))); float filo=pow(1.-ndv,3.);
        totalEmissiveRadiance+=baseC*(.10+.30*filo)*vec3(1.05,.72,.86)*(1.-.75*uSel*(1.-vSel));
        float on=onda(vP0); totalEmissiveRadiance+=uPc*on*(.42+1.5*grano(vP0))*.55*(1.-cav*.5);
        totalEmissiveRadiance+=vec3(1.,.62,.36)*borde*1.7;
        float ola=.5+.5*sin(uT*3.1-length(vP0-vec3(0.,-.05,0.))*34.); totalEmissiveRadiance+=mix(baseC,uSelC,.6)*vSel*uSel*(.26+.30*ola+.55*filo); totalEmissiveRadiance+=uSelC*pow(4.*vSel*(1.-vSel),2.)*uSel*.42;`);
  };
  m.customProgramCacheKey = () => 'carne'; return m;
}
const cristal = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.FrontSide, blending: THREE.NormalBlending, uniforms: { ...U, uAl: { value: 1 } },
  vertexShader: `${VERT_ATR} varying vec3 vN,vV; void main(){ ${VERT_POS} vec4 mv=modelViewMatrix*vec4(mix(position,aI,uInfla),1.); vN=normalMatrix*normalize(mix(normal,aNI,uInfla)); vV=-mv.xyz; gl_Position=projectionMatrix*mv; }`,
  fragmentShader: `varying vec3 vCol,vP0,vN,vV; varying float vS,vCara,vSel; uniform float uAl,uT,uSel; uniform vec3 uSelC; ${PULSO_F} void main(){ if(vCara>.5) discard; float f=pow(1.-abs(dot(normalize(vN),normalize(vV))),2.6), on=onda(vP0)*(.4+1.4*grano(vP0));
    vec3 c=mix(vec3(.62,.50,.92),vec3(1.,.80,.74),f); c=mix(c,vCol,.35); float a=.035+.62*f*(1.-.45*smoothstep(.45,.8,vS)); c+=uPc*on; a+=on*.5; c=mix(c,uSelC,vSel*uSel*.8); a=mix(a,max(a,.40+.16*sin(uT*3.1-length(vP0)*30.)),vSel*uSel); gl_FragColor=vec4(c,a*uAl); #include <colorspace_fragment>
  }`.replace('#include', '\n#include') });

// ———————————————————————————————————————————————— Corteza: cada lóbulo es una lámina con su grosor real
const raiz = new THREE.Group(); escena.add(raiz); const mallas = [], H = {}, tinte = new THREE.Color();
const ponAtr = (g, n, a, k) => g.setAttribute(n, new THREE.BufferAttribute(a, k));
for (const lado of ['izq', 'der']) {
  const h = D['corteza_' + lado], P = pos(h.pos), W = pos(h.blanca), I = pos(h.inflada), F = lee(h.caras), S = lee(h.surco), L = lee(h.lobulo), Br = lee(h.brodmann); let vol = 0;
  for (let i = 0; i < F.length; i += 3) { const a = F[i] * 3, b = F[i + 1] * 3, c = F[i + 2] * 3; vol += P[a] * (P[b + 1] * P[c + 2] - P[b + 2] * P[c + 1]) - P[a + 1] * (P[b] * P[c + 2] - P[b + 2] * P[c]) + P[a + 2] * (P[b] * P[c + 1] - P[b + 1] * P[c]); }
  if (vol < 0) for (let i = 0; i < F.length; i += 3) { const t = F[i]; F[i] = F[i + 1]; F[i + 1] = t; }
  const NP = normales(P, F), NW = normales(W, F), NI = normales(I, F); H[lado] = { P, W, I, F, S, L, Br, NP, NW, NI, n: h.n }; const FL = lee(h.lobcara), de = (i) => FL[i / 3];
  for (let k = 1; k <= 6; k++) {
    const fs = []; for (let i = 0; i < F.length; i += 3) if (de(i) === k) fs.push(F[i], F[i + 1], F[i + 2]);
    const id = new Map(), orig = []; for (const v of fs) if (!id.has(v)) { id.set(v, orig.length); orig.push(v); }
    const ar = new Map(); for (let i = 0; i < fs.length; i += 3) for (const [a, b] of [[0, 1], [1, 2], [2, 0]]) { const x = fs[i + a], y = fs[i + b], r = `${y}_${x}`; if (ar.has(r)) ar.delete(r); else ar.set(`${x}_${y}`, [x, y]); }
    const n = orig.length, bo = [...ar.values()], N = n * 2 + bo.length * 4, p = new Float32Array(N * 3), nn = new Float32Array(N * 3), pi = new Float32Array(N * 3), ni = new Float32Array(N * 3), s = new Uint8Array(N), ca = new Float32Array(N), br = new Float32Array(N), ix = [], ref = new Uint32Array(N);
    const pon = (j, v, A, NA, sg, cara, hn = 0) => { for (let q = 0; q < 3; q++) { p[j * 3 + q] = A[v * 3 + q]; nn[j * 3 + q] = NA[v * 3 + q] * sg; pi[j * 3 + q] = I[v * 3 + q] - NI[v * 3 + q] * hn; ni[j * 3 + q] = NI[v * 3 + q] * sg; } s[j] = S[v]; ca[j] = cara; br[j] = Br[v]; ref[j] = v; };
    orig.forEach((v, j) => { pon(j, v, P, NP, 1, 0); pon(j + n, v, W, NW, -1, 1, .012); });
    for (const v of fs) ix.push(id.get(v)); for (let i = 0; i < fs.length; i += 3) ix.push(id.get(fs[i]) + n, id.get(fs[i + 2]) + n, id.get(fs[i + 1]) + n); // primero la cara de fuera: cerrado solo se dibuja esa
    bo.forEach(([x, y], q) => { const j = n * 2 + q * 4; pon(j, x, P, NP, 1, 2); pon(j + 1, y, P, NP, 1, 2); pon(j + 2, x, W, NW, 1, 2, .012); pon(j + 3, y, W, NW, 1, 2, .012); ix.push(j, j + 2, j + 1, j + 1, j + 2, j + 3); });
    const g = new THREE.BufferGeometry(); ponAtr(g, 'position', p, 3); ponAtr(g, 'normal', nn, 3); ponAtr(g, 'aI', pi, 3); ponAtr(g, 'aNI', ni, 3); g.setAttribute('aS', new THREE.BufferAttribute(s, 1, true)); ponAtr(g, 'aCara', ca, 1); ponAtr(g, 'aBro', br, 1); ponAtr(g, 'aSel', new Float32Array(N), 1); ponAtr(g, 'cA', new Float32Array(N * 3), 3); ponAtr(g, 'cB', new Float32Array(N * 3), 3); g.setIndex(ix); g.computeBoundingSphere();
    const c = V3(); let m = 0; for (let j = 0; j < n; j++) { c.x += p[j * 3]; c.y += p[j * 3 + 1]; c.z += p[j * 3 + 2]; m++; } c.divideScalar(m);
    const M = new THREE.Mesh(g, carne()); M.frustumCulled = false; const sg = lado === 'izq' ? 1 : -1;
    M.userData = { fuera: fs.length, nombre: LOB[k], capa: 'corteza', lado: sg, k, ref, nv: n, centro: c, mat: M.material, id: mallas.length + 1, dZ: k === 5 ? V3(sg * -.02, .1, 0) : k === 6 ? V3(sg * .42, .02, .1) : V3(sg * .17, c.y * .52 + (k === 3 ? -.13 : .05), c.z * .62), dT: V3(sg * .1, 1.14, 0) };
    raiz.add(M); mallas.push(M);
  }
}
const corteza = [...mallas];
// — Sustancia blanca (cerrada, con los mismos pliegues) y piezas de dentro
const plano3 = (x, f) => { const n = normales(x, f), g = new THREE.BufferGeometry(), N = x.length / 3; ponAtr(g, 'position', x, 3); ponAtr(g, 'normal', n, 3); ponAtr(g, 'aI', x, 3); ponAtr(g, 'aNI', n, 3); ponAtr(g, 'aSel', new Float32Array(N).fill(1), 1); ponAtr(g, 'aCara', new Float32Array(N), 1); ponAtr(g, 'aBro', new Float32Array(N), 1); g.setIndex(new THREE.BufferAttribute(f, 1)); g.computeBoundingSphere(); g.computeBoundingBox(); return g; };
const tinta = (g, c, atr = ['cA', 'cB']) => { const n = g.attributes.position.count; tinte.set(c); for (const a of atr) { const x = g.attributes[a]?.array ?? new Float32Array(n * 3); for (let i = 0; i < n; i++) { x[i * 3] = tinte.r; x[i * 3 + 1] = tinte.g; x[i * 3 + 2] = tinte.b; } if (g.attributes[a]) g.attributes[a].needsUpdate = true; else ponAtr(g, a, x, 3); } };
for (const lado of ['izq', 'der']) {
  const h = H[lado], g = plano3(h.W, h.F); g.setAttribute('aS', new THREE.BufferAttribute(h.S, 1, true)); ponAtr(g, 'aI', h.I, 3); tinta(g, '#f4dfce'); const M = new THREE.Mesh(g, carne({ rug: .5, barniz: .25 })), sg = lado === 'izq' ? 1 : -1;
  M.userData = { nombre: 'Sustancia blanca', capa: 'blanca', lado: sg, mat: M.material, id: mallas.length + 1, centro: V3(sg * .22, .12, 0), dZ: V3(), dT: V3(sg * .06, .56, 0) }; M.frustumCulled = false; raiz.add(M); mallas.push(M);
}
const DT = { limbico: [.30, .0, 0], nucleos: [.15, .02, 0], ventriculos: [.05, .2, 0], arterias: [0, -.34, .1], tronco: [0, -.52, 0], cerebelo: [0, -.5, -.18], blanca: [.07, .27, 0] };
for (const p of D.piezas) {
  const f = lee(p.caras), g = plano3(pos(p.pos), f); let x = g.attributes.position.array, vol = 0; for (let i = 0; i < f.length; i += 3) { const a = f[i] * 3, b = f[i + 1] * 3, c = f[i + 2] * 3; vol += (x[a] - p.centro[0]) * ((x[b + 1] - p.centro[1]) * (x[c + 2] - p.centro[2]) - (x[b + 2] - p.centro[2]) * (x[c + 1] - p.centro[1])) - (x[a + 1] - p.centro[1]) * ((x[b] - p.centro[0]) * (x[c + 2] - p.centro[2]) - (x[b + 2] - p.centro[2]) * (x[c] - p.centro[0])) + (x[a + 2] - p.centro[2]) * ((x[b] - p.centro[0]) * (x[c + 1] - p.centro[1]) - (x[b + 1] - p.centro[1]) * (x[c] - p.centro[0])); }
  if (vol < 0) { const n = g.attributes.normal.array; for (let i = 0; i < n.length; i++) n[i] = -n[i]; }
  g.setAttribute('aS', new THREE.BufferAttribute(new Uint8Array(p.n), 1, true)); tinta(g, COL[p.nombre] ?? '#f1c0b4'); const agua = p.capa === 'ventriculos', M = new THREE.Mesh(g, carne({ rug: agua ? .12 : .38, barniz: agua ? 1 : .55 })), sg = p.lado === 'izq' ? 1 : p.lado === 'der' ? -1 : 0, d = DT[p.capa];
  if (agua) { M.material.transparent = true; M.material.opacity = .72; }
  if (p.id === 'cerebelo') { // las láminas del cerebelo: surcos sacados de la propia forma
    const n = g.attributes.normal.array, s = g.attributes.aS.array, c = new Float32Array(p.n), q = new Float32Array(p.n); for (let i = 0; i < f.length; i += 3) for (const [a, b] of [[f[i], f[i + 1]], [f[i + 1], f[i + 2]], [f[i + 2], f[i]]]) { const k = (x[b * 3] - x[a * 3]) * n[a * 3] + (x[b * 3 + 1] - x[a * 3 + 1]) * n[a * 3 + 1] + (x[b * 3 + 2] - x[a * 3 + 2]) * n[a * 3 + 2]; const l = Math.hypot(x[b * 3] - x[a * 3], x[b * 3 + 1] - x[a * 3 + 1], x[b * 3 + 2] - x[a * 3 + 2]) || 1; c[a] += k / l; q[a]++; }
    let u = c.map((v, i) => v / (q[i] || 1)); for (let k = 0; k < 3; k++) { const w = new Float32Array(p.n), m = new Uint16Array(p.n); for (let i = 0; i < f.length; i += 3) { const a = f[i], b = f[i + 1], e = f[i + 2], t = (u[a] + u[b] + u[e]) / 3; w[a] += t; w[b] += t; w[e] += t; m[a]++; m[b]++; m[e]++; } u = w.map((v, i) => v / (m[i] || 1)); }
    for (let i = 0; i < p.n; i++) { const X = x[i * 3] - p.centro[0], Y = x[i * 3 + 1] - p.centro[1], Z = x[i * 3 + 2] - p.centro[2], fase = (Y + .30 * Z + .10 * Math.abs(X) + .010 * Math.sin(X * 34) + .006 * Math.sin(X * 71 + Z * 40)) * 430, o = Math.sin(fase); s[i] = lim(.46 + u[i] * 2.1 + .17 * o) * 255; n[i * 3 + 1] += Math.cos(fase) * .30; const l = Math.hypot(n[i * 3], n[i * 3 + 1], n[i * 3 + 2]) || 1; n[i * 3] /= l; n[i * 3 + 1] /= l; n[i * 3 + 2] /= l; }
  }
  M.userData = { nombre: p.nombre, capa: p.capa, lado: sg, mat: M.material, id: mallas.length + 1, centro: V3(...p.centro), dZ: p.capa === 'cerebelo' ? V3(0, -.12, -.22) : p.capa === 'tronco' ? V3(0, -.24, 0) : V3(), dT: V3(sg * d[0], d[1], d[2]) }; M.frustumCulled = false; raiz.add(M); mallas.push(M);
}
const dePieza = (n) => mallas.filter((m) => m.userData.nombre === n || (n === 'Tronco del encéfalo' && m.userData.capa === 'tronco')), dentro = mallas.filter((m) => !corteza.includes(m) && m.userData.nombre !== 'Sustancia blanca'), blancas = mallas.filter((m) => m.userData.nombre === 'Sustancia blanca');
const cen = (n, l = 1) => { const m = dePieza(n), x = m.find((o) => o.userData.lado === l) ?? m[0]; return x?.userData.centro.clone() ?? V3(); };
// Colores de la corteza según lo que se enseñe. Se funden de uno a otro.
let pintado = '';
function pinta(como, ya) {
  if (como === pintado) return; pintado = como; const cs = AREAS.reduce((o, a) => (o[a.n] = col(a.color).lerp(col('#ffffff'), .04), o), {}), rosa = col('#eea193'), gris = col('#cdbfd8');
  for (const m of corteza) { const g = m.geometry, a = g.attributes.cA.array, b = g.attributes.cB.array, br = g.attributes.aBro.array; if (U.uMezcla.value > .5) a.set(b); else if (U.uMezcla.value > 0) for (let i = 0; i < a.length; i++) a[i] += (b[i] - a[i]) * U.uMezcla.value;
    const u = como === 'natural' ? rosa : como === 'accion' ? col('#d9a7ad') : col(COL[m.userData.nombre]); for (let i = 0; i < br.length; i++) { let c = u; if (como === 'areas') { const n = Math.round(br[i]); c = cs[n] ?? (n >= 13 && n <= 16 ? cs['14-16'] ?? cs[13] : gris) ?? gris; } b[i * 3] = c.r; b[i * 3 + 1] = c.g; b[i * 3 + 2] = c.b; } if (ya) a.set(b); g.attributes.cA.needsUpdate = g.attributes.cB.needsUpdate = true; }
  U.uMezcla.value = ya ? 1 : 0;
}

// ———————————————————————————————————————————————— Fibras: los grandes haces, trazados sobre la anatomía, con señales que viajan
let sem = 7; const azar = () => ((sem = (sem * 16807) % 2147483647) / 2147483647), HAZ = { calloso: ['Puente entre los dos lados', '#ffb59c'], motor: ['Movimiento y tacto', '#7fb4ff'], radiacion: ['Del tálamo a la corteza', '#b99cff'], arqueado: ['Lenguaje (arqueado)', '#ffd76a'], cingulo: ['Emoción y memoria (cíngulo)', '#ff8fc4'], largo: ['De atrás adelante', '#7fe0b8'] };
const fibras = {}; {
  const cc = D.piezas.find((p) => p.id === 'cuerpo_calloso'), X = pos(cc.pos), cuerpo = []; for (let k = 0; k < 24; k++) { const z = -.22 + k / 23 * .44; let y = 0, n = 0; for (let i = 0; i < X.length; i += 3) if (Math.abs(X[i + 2] - z) < .02 && Math.abs(X[i]) < .03 && X[i + 1] > .0) { y += X[i + 1]; n++; } cuerpo.push(n ? y / n : null); } for (let k = 1; k < 24; k++) cuerpo[k] ??= cuerpo[k - 1]; for (let k = 22; k >= 0; k--) cuerpo[k] ??= cuerpo[k + 1];
  const yCC = (z) => cuerpo[Math.round(lim((z + .22) / .44) * 23)] ?? .12, pt = (h, v, m = 0) => V3(h.W[v * 3] - h.NW[v * 3] * m, h.W[v * 3 + 1] - h.NW[v * 3 + 1] * m, h.W[v * 3 + 2] - h.NW[v * 3 + 2] * m), saca = (h, ok, n) => { const c = []; for (let v = 0; v < h.n; v++) if (h.L[v] && h.S[v] < 128 && ok(v)) c.push(v); return Array.from({ length: Math.min(n, c.length) }, () => c[Math.floor(azar() * c.length)]); };
  const tmpF = V3(), L = Object.fromEntries(Object.keys(HAZ).map((k) => [k, []])), ru = (e) => (azar() - .5) * 2 * e, mov = (v, e) => v.add(V3(ru(e), ru(e), ru(e)));
  const xB = pos(D.piezas.find((p) => p.id === 'bulbo').pos), zB = (y) => { let z = 0, n = 0; for (let i = 0; i < xB.length; i += 3) if (Math.abs(xB[i + 1] - y) < .02) { z += xB[i + 2]; n++; } return n ? z / n : 0; }; const izq = H.izq, espejo = (h, p) => { let b = 0, d = 9; for (let i = 0; i < h.n; i += 2) { const q = (h.W[i * 3] - p.x) ** 2 + (h.W[i * 3 + 1] - p.y) ** 2 + (h.W[i * 3 + 2] - p.z) ** 2; if (q < d && h.L[i]) { d = q; b = i; } } return pt(h, b, .004); };
  for (const v of saca(izq, (v) => ![5, 6].includes(izq.L[v]), 230)) { const a = pt(izq, v, .004), z = lim(a.z * .62, -.2, .2), y = yCC(z), m = V3(.0, y + ru(.008), z + ru(.01)), b = espejo(H.der, V3(-a.x, a.y, a.z)), c1 = a.clone().lerp(m, .55); c1.y = Math.max(c1.y, y + .035); c1.x = Math.max(.1, c1.x * .8); const c2 = b.clone().lerp(m, .55); c2.y = Math.max(c2.y, y + .035); c2.x = Math.min(-.1, c2.x * .8); L.calloso.push([a, c1, V3(.045, y + .006, z), m, V3(-.045, y + .006, z), c2, b]); }
  for (const [lado, sg] of [['izq', 1], ['der', -1]]) { const h = H[lado], ca = cen('Cápsula interna', sg), me = cen('Mesencéfalo'), pu = cen('Protuberancia (puente)'), bu = cen('Bulbo raquídeo'), ta = cen('Tálamo', sg);
    for (const v of saca(h, (v) => [4, 6, 3, 1, 2].includes(h.Br[v]) && h.W[v * 3 + 1] > .1, 120)) { const a = pt(h, v, .004), c = V3(sg * .145 + ru(.012), .06, ca.z * .4 + a.z * .3 + ru(.02)); L.motor.push([a, a.clone().lerp(c, .5).add(V3(sg * .015, .02, 0)), c, V3(sg * .075 + ru(.01), me.y + .02, me.z + .05), V3(sg * .032 + ru(.012), pu.y, pu.z - .01 + ru(.012)), V3(sg * .014 + ru(.006), bu.y + .05, zB(bu.y + .05)), V3(-sg * .01 + ru(.006), bu.y - .06, zB(bu.y - .06))]); }
    for (const v of saca(h, (v) => h.L[v] < 5 && ![3, 4].includes(h.L[v]) || h.L[v] === 4, 150)) { const a = pt(h, v, .004), s = mov(ta.clone(), .025), m = s.clone().lerp(a, .4); m.x += sg * .05; m.y += a.y > 0 ? .02 : -.02; L.radiacion.push([s, m, a.clone().lerp(m, .35).add(V3(ru(.012), ru(.012), ru(.012))), a]); }
    const t = saca(h, (v) => [22, 21].includes(h.Br[v]) && h.W[v * 3 + 2] < .05, 90), f = saca(h, (v) => [44, 45, 6].includes(h.Br[v]) && Math.abs(h.W[v * 3]) > .24 && h.W[v * 3 + 1] < .2, 90); t.forEach((v, i) => { const a = pt(h, v, .008), b = pt(h, f[i % f.length], .008), r = ru(.02); L.arqueado.push([a, V3(sg * (.27 + r), a.y * .5 + .02, Math.min(a.z, -.13) - .03 + r), V3(sg * (.245 + r), .145 + r, -.14 + r), V3(sg * (.235 + r), .175 + r, -.02), V3(sg * (.245 + r), .15 + r, .09), b]); });
    for (let i = 0; i < 70; i++) { const x = () => sg * (.052 + azar() * .02), r = () => ru(.012), A = .05 + azar() * .05; L.cingulo.push([V3(x(), -.02 + r(), .26 + r()), V3(x(), .09 + r(), .3 + r()), V3(x(), yCC(.12) + A, .14), V3(x(), yCC(0) + A, 0), V3(x(), yCC(-.12) + A, -.13), V3(x() * 1.2, .08 + r(), -.245 + r()), V3(sg * (.12 + ru(.015)), -.06 + r(), -.16 + r()), V3(sg * (.16 + ru(.015)), -.13 + r(), -.03 + r())]); }
    const oc = saca(h, (v) => [17, 18, 19].includes(h.Br[v]), 80), fr = saca(h, (v) => [10, 11, 47, 46].includes(h.Br[v]), 80); oc.forEach((v, i) => { const r = ru(.018); L.largo.push([pt(h, v, .006), V3(sg * (.2 + r), -.02 + r, -.24), V3(sg * (.215 + r), -.045 + r, -.06), V3(sg * (.2 + r), -.06 + r, .07), V3(sg * (.15 + r), -.03 + r, .2), pt(h, fr[i % fr.length], .006)]); }); }
  for (const [k, ls] of Object.entries(L)) { const N = 30, P = [], T = [], G = [], ix = []; ls.forEach((p, i) => { const c = new THREE.CatmullRomCurve3(p, false, 'centripetal'), q = c.getPoints(N), o = P.length / 3, a = azar(); q.forEach((v, j) => { P.push(v.x, v.y, v.z); T.push(j / N); G.push(a); if (j) ix.push(o + j - 1, o + j); }); });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('aT', new THREE.Float32BufferAttribute(T, 1)); g.setAttribute('aG', new THREE.Float32BufferAttribute(G, 1)); g.setIndex(ix);
    const q3 = new Float32Array(P.length); for (let i = 0; i < P.length / 3; i++) { const j = i % (N + 1) ? i - 1 : i, l = i % (N + 1) === N ? i : i + 1; tmpF.set(P[l * 3] - P[j * 3], P[l * 3 + 1] - P[j * 3 + 1], P[l * 3 + 2] - P[j * 3 + 2]).normalize().toArray(q3, i * 3); } ponAtr(g, 'aD', q3, 3); const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { uT: U.uT, uC: { value: col(HAZ[k][1]) }, uA: { value: 0 }, uViva: { value: 1 } }, vertexShader: `attribute float aT,aG; attribute vec3 aD; varying float vT,vG,vZ; void main(){vT=aT;vG=aG; vec4 mv=modelViewMatrix*vec4(position,1.); vec3 T=normalize(normalMatrix*aD); float l=dot(T,normalize(vec3(.45,.75,.5))); vZ=.30+.70*pow(1.-l*l,1.6); gl_Position=projectionMatrix*mv;}`,
      fragmentShader: `varying float vT,vG,vZ; uniform float uT,uA,uViva; uniform vec3 uC; void main(){ float d=fract(vT*(vG>.5?1.:-1.)-uT*(.16+.12*vG)+vG*7.), s=pow(d,16.)*uViva; vec3 c=uC*vZ*(.62+.55*fract(vG*13.)); c=mix(c,mix(uC,vec3(1.,.97,.9),.72),s); gl_FragColor=vec4(c,min(1.,(.40+.6*s)*uA)); \n#include <colorspace_fragment>\n }` });
    const o = new THREE.LineSegments(g, m); o.visible = false; o.frustumCulled = false; o.renderOrder = 3; raiz.add(o); fibras[k] = o; }
}

// ———————————————————————————————————————————————— El corte: la cara recién cortada enseña el interior real (media de 152 personas)
const corte = { eje: null, x: .5, plano: new THREE.Plane(V3(-1, 0, 0), .4), malla: null, voces: null, sel: { value: 0 }, mapa: { value: 1 } }, EJE = { lado: { n: [-1, 0, 0], r: [-.385, .385] }, frente: { n: [0, 0, -1], r: [-.50, .50] }, arriba: { n: [0, -1, 0], r: [-.30, .42] } };
let pideVol = null; function cargaVol() {
  return pideVol ??= baja('volumen.bin.gz').then((b) => {
    const v = D.volumen, n = v.dim[0] * v.dim[1] * v.dim[2], t = (a, f) => { const x = new THREE.Data3DTexture(a, ...v.dim); x.format = THREE.RedFormat; x.type = THREE.UnsignedByteType; x.minFilter = x.magFilter = f; x.unpackAlignment = 1; x.needsUpdate = true; return x; }, E = new Uint8Array(b, n, n);
    const pal = new Uint8Array(32 * 4); v.nombres.forEach((x, i) => { const c = col(COL[x] ?? '#000').convertLinearToSRGB(); pal.set([c.r * 255, c.g * 255, c.b * 255, x && !/^Lóbulo|Ínsula|blanca|Cerebelo|Tronco|calloso|Diencéf/.test(x) ? 255 : 0], i * 4); }); const pt = new THREE.DataTexture(pal, 32, 1); pt.colorSpace = THREE.SRGBColorSpace; pt.needsUpdate = true; corte.voces = E;
    const m = new THREE.ShaderMaterial({ side: 2, glslVersion: THREE.GLSL3, uniforms: { uV: { value: t(new Uint8Array(b, 0, n), THREE.LinearFilter) }, uE: { value: t(E, THREE.NearestFilter) }, uPal: { value: pt }, uO: { value: V3(...v.origen) }, uDim: { value: V3(...v.dim) }, uPaso: { value: v.paso }, uEsc: { value: D.escala }, uC0: { value: V3(...D.centro) }, uSel: corte.sel, uMapa: corte.mapa, uT: U.uT, uN: { value: V3() } },
      vertexShader: `out vec3 vW; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }`,
      fragmentShader: `precision highp sampler3D; in vec3 vW; out vec4 o; uniform sampler3D uV,uE; uniform sampler2D uPal; uniform vec3 uO,uDim,uC0,uN; uniform float uPaso,uEsc,uSel,uMapa,uT;
        vec3 g(vec3 w){ vec3 m=vec3(-w.x,w.z,w.y)/uEsc+uC0; return ((m-uO)/uPaso+.5)/uDim; }
        void main(){ vec3 p=g(vW); if(any(lessThan(p,vec3(0.)))||any(greaterThan(p,vec3(1.)))) discard; float i=texture(uV,p).r; if(i<.17) discard;
          vec3 a=abs(uN.x)>.5?vec3(0,0,1):vec3(1,0,0), b=abs(uN.y)>.5?vec3(0,0,1):vec3(0,1,0); float e=.0045; float dx=texture(uV,g(vW+a*e)).r-texture(uV,g(vW-a*e)).r, dy=texture(uV,g(vW+b*e)).r-texture(uV,g(vW-b*e)).r;
          vec3 c=mix(vec3(.20,.07,.13),vec3(.80,.36,.34),smoothstep(.20,.50,i)); c=mix(c,vec3(.97,.86,.74),smoothstep(.66,.84,i));
          vec4 t=vec4(0.); float s=0.; for(int k=0;k<18;k++){ float r=sqrt((float(k)+.5)/18.)*.0125, h=float(k)*2.39996; float l=texture(uE,g(vW+(a*cos(h)+b*sin(h))*r)).r*255.; vec4 q=texelFetch(uPal,ivec2(int(l+.5),0),0); q.rgb*=q.a; t+=q/18.; s+=step(abs(l-uSel),.5)/18.; }
          if(t.a>0.) c=mix(c,t.rgb/t.a*(.62+.5*i),smoothstep(.3,.7,t.a)*.74*uMapa); float luz=1.+clamp((dx*.7-dy)*1.5,-.34,.34); c*=luz;
          if(uSel>.5){ float k=smoothstep(.4,.6,s); c=mix(c*.42,c*1.15+vec3(.24,.17,.08)*(.8+.4*sin(uT*2.6)),k); float r=smoothstep(.2,.45,s)*(1.-smoothstep(.55,.8,s)); c+=vec3(1.,.8,.5)*r*.8; }
          o=vec4(c*.98,1.); \n#include <colorspace_fragment>\n }`.replace('#include <colorspace_fragment>', 'o=sRGBTransferOETF(o);') });
    corte.malla = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.5), m); corte.malla.visible = false; corte.malla.renderOrder = 1; raiz.add(corte.malla); aplicaCorte();
  });
}
const etiq3 = (w) => { const v = D.volumen, m = [-w.x / D.escala + D.centro[0], w.z / D.escala + D.centro[1], w.y / D.escala + D.centro[2]], i = m.map((x, k) => Math.floor((x - v.origen[k]) / v.paso + .5)); return i.some((x, k) => x < 0 || x >= v.dim[k]) ? '' : v.nombres[corte.voces[i[0] + v.dim[0] * (i[1] + v.dim[1] * i[2])]]; };
function aplicaCorte() {
  const on = modo === 'dentro' && corte.eje && corte.malla; if (corte.malla) corte.malla.visible = !!on;
  if (on) { const e = EJE[corte.eje], d = e.r[0] + (e.r[1] - e.r[0]) * corte.x, n = V3(...e.n); corte.plano.set(n, d); corte.malla.position.copy(n).multiplyScalar(-d); corte.malla.lookAt(corte.malla.position.clone().sub(n)); corte.malla.material.uniforms.uN.value.copy(n); if (corte.eje === 'arriba') corte.malla.rotation.set(-Math.PI / 2, 0, 0); }
  for (const m of mallas) { const c = on ? [corte.plano] : []; if (m.userData.mat.clippingPlanes.length !== c.length) { m.userData.mat.clippingPlanes = c; m.userData.mat.needsUpdate = true; } }
}

// ———————————————————————————————————————————————— Polvo de luz, sombra y arcos de conexión
const polvo = (() => { const n = 150, p = new Float32Array(n * 3), s = new Float32Array(n); for (let i = 0; i < n; i++) { const a = azar() * 6.283, r = .8 + azar() * 1.5; p.set([Math.cos(a) * r, (azar() - .5) * 2.6, Math.sin(a) * r], i * 3); s[i] = azar(); } const g = new THREE.BufferGeometry(); ponAtr(g, 'position', p, 3); ponAtr(g, 'aS', s, 1);
  const o = new THREE.Points(g, new THREE.ShaderMaterial({ ...SUMA, uniforms: { uT: U.uT, uE: { value: innerHeight * dpr } }, vertexShader: `attribute float aS; uniform float uT,uE; varying float vA; void main(){ vec3 p=position; p.y+=sin(uT*.17+aS*40.)*.12; p.x+=cos(uT*.13+aS*23.)*.09; vec4 m=modelViewMatrix*vec4(p,1.); gl_Position=projectionMatrix*m; gl_PointSize=(.008+.02*aS*aS)*uE/-m.z; vA=(.25+.55*fract(aS*17.))*(.6+.4*sin(uT*.8+aS*60.)); }`, fragmentShader: `varying float vA; void main(){ float d=length(gl_PointCoord-.5)*2.; gl_FragColor=vec4(vec3(1.,.84,.78)*pow(max(0.,1.-d),2.4)*vA*.55,1.); }` })); o.frustumCulled = false; escena.add(o); return o; })();
const arcos = new THREE.Group(); raiz.add(arcos);
function traza(pares, c = '#ffd9a0') { arcos.children.forEach((a) => a.geometry.dispose()); arcos.clear(); for (const [a, b, cc = c] of pares) { const d = a.distanceTo(b); if (d < .03) continue; const m = a.clone().lerp(b, .5), f = m.clone().sub(V3(0, 0, 0)).setLength(d * .22); m.add(f); const g = new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(a, m, b), 48, cc === c ? .0036 : .008, 8);
  arcos.add(Object.assign(new THREE.Mesh(g, new THREE.ShaderMaterial({ ...SUMA, depthTest: false, uniforms: { uT: U.uT, uN: { value: U.uT.value }, uC: { value: col(cc) }, uK: { value: cc === c ? 0. : 1. } }, vertexShader: 'varying vec2 vU; void main(){vU=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 vU; uniform float uT,uN,uK; uniform vec3 uC; void main(){ float n=uT-uN; if(vU.x>n*1.4) discard; float s=pow(fract(vU.x-uT*.7),8.); gl_FragColor=vec4(uC*(.30+.55*uK+1.5*s)*smoothstep(0.,.25,n),1.); }' })), { renderOrder: 9 }));
  if (cc !== c) for (const [q, r] of [[a, .016], [b, .013]]) { const o = new THREE.Mesh(new THREE.SphereGeometry(r, 18, 12), new THREE.MeshBasicMaterial({ color: col(q === a ? '#fff4e6' : cc), depthTest: false, transparent: true, opacity: .95 })); o.position.copy(q); o.renderOrder = 10; arcos.add(o); } } }

// ———————————————————————————————————————————————— Estado: cada modo dice a dónde ir; todo llega suavemente
let foco2 = null, modo = 'capas', val = 0, valObj = 0, auto = false, tAuto = 0, sel = null, sola = null, medio = false, paso = -1, accion = null, ocultas = new Set(), nombres = true, mira = null, encuadra = true, zoom = 1, centroObj = V3(), focoP = null, fibrasOn = new Set(Object.keys(HAZ)), etapa = -1;
const S = { sep: 0, torre: 0, pela: 0, pelaB: 0, fib: 0, cris: 0, abre: 0, cer: 0, sel: 0, hemi: 0 };
const MODOS = [['capas', 'Capas'], ['zonas', 'Zonas'], ['dentro', 'Dentro'], ['areas', 'Áreas'], ['accion', innerWidth < 360 ? 'Acción' : 'En acción'], ['avanzado', 'Todo']];
const ETAPAS = [[0, 'Corteza', 'La capa de fuera: de 2 a 4 mm de neuronas, plegadas para que quepan más. Aquí pensamos, sentimos y decidimos.'], [.30, 'Sustancia blanca', 'Los cables. Fibras envueltas en mielina que unen unas zonas con otras.'], [.56, 'Las grandes vías', 'Las señales viajan por estos haces: entre los dos lados, hacia el cuerpo y de atrás adelante.'], [.76, 'El corazón del cerebro', 'Emoción, memoria, hábitos y alerta: las piezas que comparten casi todos los animales con columna.'], [.94, 'Pieza a pieza', 'Todas trabajan a la vez y en red. Toca una para conocerla.']];
const chips = $('#chips'), relato = (b, t) => { $('#relato b').textContent = b; $('#relato span').textContent = t; };
function chip(t, { c, on, quita, num, fn }) { const b = document.createElement('button'); b.className = 'chip' + (quita ? ' quita' : '') + (num ? ' num' : ''); if (c && !num) { const i = document.createElement('i'); i.style.background = c; b.append(i); } if (num) b.style.background = c; b.append(t); b.setAttribute('aria-pressed', !!on); b.onclick = () => fn(b); chips.append(b); return b; }
const pulsa = (b) => { [...chips.children].forEach((x) => x.setAttribute('aria-pressed', x === b)); b?.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' }); };
function controles() {
  chips.innerHTML = ''; const lsl = $('#lsl'), fila = $('#barra'); fila.style.visibility = 'visible';
  if (modo === 'capas') { lsl.textContent = 'Profundidad'; ETAPAS.forEach(([x, n], i) => chip(n, { on: i === etapa, fn: () => { auto = false; valObj = [0, .33, .60, .80, 1][i]; botonPlay(); } })); }
  if (modo === 'zonas') { lsl.textContent = 'Separar los lóbulos'; relato('Los lóbulos', 'Cada color es un lóbulo. Toca uno para saber qué hace.'); [1, 2, 3, 4, 5, 6].forEach((k) => chip(CORTO(LOB[k]), { c: COL[LOB[k]], fn: () => elige({ pieza: LOB[k] }) })); chip('Cerebelo', { c: COL.Cerebelo, fn: () => elige({ pieza: 'Cerebelo' }) }); chip('Tronco', { c: COL['Tronco del encéfalo'], fn: () => elige({ pieza: 'Protuberancia (puente)' }) }); }
  if (modo === 'dentro') { lsl.textContent = corte.eje ? 'Mover el corte' : 'Transparencia'; const bs = [[null, 'De cristal'], ['lado', 'Cortar de lado'], ['frente', 'Cortar de frente'], ['arriba', 'Cortar desde arriba']].map(([k, t]) => chip(t, { on: corte.eje === k, fn: (b) => { ponCorte(k); bs.forEach((x) => x.setAttribute('aria-pressed', x === b)); } })); chip('Fibras', { c: '#ffb59c', on: S.fibras, fn: (b) => { S.fibras = !S.fibras; b.setAttribute('aria-pressed', S.fibras); } }); for (const k of ['limbico', 'nucleos', 'ventriculos', 'tronco', 'arterias']) chip(GRUPO[k][0], { c: GRUPO[k][1], quita: 1, on: !ocultas.has(k), fn: (b) => { ocultas.has(k) ? ocultas.delete(k) : ocultas.add(k); b.setAttribute('aria-pressed', !ocultas.has(k)); } });
    relato(corte.eje ? 'Una rebanada' : 'Por dentro', corte.eje ? 'Rosa: donde están las neuronas. Marfil: los cables. Toca cualquier punto del corte.' : 'La corteza es de cristal y se ve lo escondido. Toca una pieza o corta por donde quieras.'); }
  if (modo === 'areas') { lsl.textContent = 'Desplegar los pliegues'; relato('Las áreas de Brodmann', 'En 1909, Korbinian Brodmann numeró la corteza según la forma de sus células. Dos tercios están dentro de los surcos: despliégala para verlas.'); AREAS.forEach((a) => chip(a.n, { c: a.color, num: 1, fn: () => elige({ area: a.n }) })); }
  if (modo === 'accion') { fila.style.visibility = accion ? 'visible' : 'hidden'; lsl.textContent = accion ? 'Paso a paso' : ''; if (!accion) relato('El cerebro en acción', 'Elige un momento de la vida diaria y mira qué partes se encienden, en orden.'); ACCIONES.forEach((a) => chip(a.n, { on: accion === a, fn: (b) => { pulsa(b); empieza(a); } })); }
  if (modo === 'avanzado') { lsl.textContent = 'Separar'; relato('Todas las piezas', 'Toca una pieza: verás qué hace, qué sustancias usa y con cuáles conecta.'); chip('Nombres', { on: nombres, fn: (b) => { nombres = !nombres; b.setAttribute('aria-pressed', nombres); } }); for (const [k, [n, c]] of Object.entries(GRUPO)) chip(n, { c, quita: 1, on: !ocultas.has(k), fn: (b) => { ocultas.has(k) ? ocultas.delete(k) : ocultas.add(k); b.setAttribute('aria-pressed', !ocultas.has(k)); } }); }
  chips.scrollLeft = 0; etapa = -1;
}
const botonPlay = () => { $('#play').innerHTML = auto ? ICONO.pausa : ICONO.play; $('#play').setAttribute('aria-label', auto ? 'Pausar' : 'Animar'); };
function ponCorte(k) { corte.eje = k; valObj = val = k ? .5 : 0; corte.x = .5; auto = false; elige(null); if (k) { cargaVol().then(aplicaCorte); vista(k === 'lado' ? 'lado' : k === 'frente' ? 'frente' : 'arriba', k === 'lado' ? [1, .18, .22] : k === 'frente' ? [.24, .2, 1] : [.12, 1, .42]); } else vista(null, VISTAS.dentro); aplicaCorte(); controles(); botonPlay(); }
function cambia(m) {
  modo = m; sel = sola = null; medio = false; accion = null; paso = -1; ocultas = new Set(m === 'avanzado' ? [] : ['arterias']); corte.eje = null; aplicaCorte(); traza([]); focoP = null; cierra(); S.fibras = m === 'dentro'; nombres = true; ponSel(null);
  val = valObj = m === 'avanzado' ? .0 : 0; if (m === 'avanzado') valObj = .55; auto = false; botonPlay();
  document.querySelectorAll('#modos button').forEach((b) => b.setAttribute('aria-selected', b.dataset.m === m)); controles();
  pinta(m === 'zonas' || m === 'avanzado' ? 'lobulos' : m === 'areas' ? 'areas' : m === 'accion' ? 'accion' : 'natural', !pintado);
  vista(m === 'zonas' || m === 'areas' ? 'lado' : null, { capas: [.8, .22, .62], zonas: VISTAS.lado, dentro: VISTAS.dentro, areas: VISTAS.lado, accion: [.86, .2, .5], avanzado: [.8, .12, .6] }[m]); ctl.autoRotate = !QUIETO && !['areas', 'zonas'].includes(m) && !foto;
}
function vista(k, d) { medio = k === 'medial'; document.querySelectorAll('#vistas button').forEach((b) => { b.classList.toggle('on', b.dataset.v === k); b.setAttribute('aria-pressed', b.dataset.v === k); }); mira = V3(...(d ?? VISTAS[k])).normalize(); encuadra = true; if (k) ctl.autoRotate = false; }
// Encender: áreas de Brodmann, piezas o lóbulos
function ponSel(q) {
  const A = new Set((q?.a ?? []).map(Number)), P = new Set(q?.p ?? []);
  for (const m of corteza) { const s = m.geometry.attributes.aSel, br = m.geometry.attributes.aBro.array, todo = P.has(m.userData.nombre); for (let i = 0; i < s.count; i++) s.array[i] = todo || A.has(Math.round(br[i])) ? 1 : 0; if (!todo && A.size) { const ix = m.geometry.index.array, F = m.userData.fuera, a = s.array; for (let k = 0; k < 4; k++) { const q = new Float32Array(m.userData.nv), w = new Uint8Array(m.userData.nv); for (let i = 0; i < F; i += 3) { const x = ix[i], y = ix[i + 1], z = ix[i + 2], t = (a[x] + a[y] + a[z]) / 3; q[x] += t; q[y] += t; q[z] += t; w[x]++; w[y]++; w[z]++; } for (let i = 0; i < q.length; i++) if (w[i]) a[i] = q[i] / w[i]; } } s.needsUpdate = true; }
  for (const m of mallas) if (!corteza.includes(m)) { const v = P.has(m.userData.nombre) || (P.has('Tronco del encéfalo') && m.userData.capa === 'tronco') ? 1 : 0, s = m.geometry.attributes.aSel; if (s.array[0] !== v) { s.array.fill(v); s.needsUpdate = true; } m.userData.luce = v; }
  S.selObj = q ? 1 : 0;
}
const conecta = (n) => new Set((DETALLE[n]?.c ?? []).concat(Object.keys(DETALLE).filter((k) => DETALLE[k].c.includes(n))));
function anclaArea(n, lado = 1) { const h = H[lado > 0 ? 'izq' : 'der'], c = V3(); let m = 0; for (let v = 0; v < h.n; v++) if (h.Br[v] === +n) { c.x += h.P[v * 3]; c.y += h.P[v * 3 + 1]; c.z += h.P[v * 3 + 2]; m++; } if (!m) return null; c.divideScalar(m); let b = 0, d = 9; for (let v = 0; v < h.n; v++) if (h.Br[v] === +n && h.S[v] < 140) { const q = (h.P[v * 3] - c.x) ** 2 + (h.P[v * 3 + 1] - c.y) ** 2 + (h.P[v * 3 + 2] - c.z) ** 2; if (q < d) { d = q; b = v; } } return { v: b, p: V3(h.P[b * 3], h.P[b * 3 + 1], h.P[b * 3 + 2]), n: V3(h.NI[b * 3], h.NI[b * 3 + 1], h.NI[b * 3 + 2]) }; }
const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
function abre(t, sub, c, num, html) { const f = $('#ficha'), i = f.querySelector('header i'); i.style.background = c; i.textContent = num ?? ''; f.querySelector('h2').innerHTML = `${esc(t)}${sub ? `<small>${esc(sub)}</small>` : ''}`; $('#cuerpo').innerHTML = html; $('#cuerpo').scrollTop = 0; f.classList.add('on'); document.body.classList.add('leyendo'); }
function cierra() { $('#ficha').classList.remove('on'); document.body.classList.remove('leyendo'); }
function elige(q) {
  foco2 = q?.pieza ? dePieza(q.pieza).find((m) => m.userData.lado === (q.lado || 1)) ?? dePieza(q.pieza)[0] : null;
  if (!q) { sel = null; corte.sel.value = 0; ponSel(null); traza([]); cierra(); if (sola) { sola = null; focoP = null; encuadra = true; } return; }
  sel = q; auto = false; botonPlay();
  if (q.area) {
    const n = q.area, a = AREA_DE(n); if (!a) return; const ns = a.n.includes('-') ? [13, 14, 15, 16] : [+a.n]; ponSel({ a: ns }); const k = anclaArea(ns[0]);
    if (modo === 'areas') { const b = [...chips.children].find((x) => x.textContent === a.n); pulsa(b); if (k && !q.tocado) { const d = k.n.clone(); if (Math.abs(d.y) > .93) d.z += .3; const mi = d.x < -.25; d.x = Math.abs(d.x) + .15; vista(mi ? 'medial' : null, d.toArray()); ctl.autoRotate = false; if (k && H.izq.S[k.v] > 150 && valObj < .5) valObj = 1; } }
    const la = medio ? -1 : 1, kk = medio ? anclaArea(ns[0], -1) : k; if (kk) traza(a.conecta.map((x) => [anclaArea(x, la), AREA_DE(x)?.color]).filter(([x]) => x).map(([x, cc]) => [kk.p, x.p, cc]));
    abre(a.nombre, REGION[a.region], a.color, a.n, `<h3>En tu día a día</h3><p>${esc(a.cotidiano)}</p><h3>Qué hace</h3><p>${esc(a.texto)}</p>${a.conecta.length ? `<h3>Trabaja sobre todo con</h3><div class="con">${a.conecta.map((x) => `<button data-a="${x}"><i style="display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:8px;background:${AREA_DE(x)?.color}"></i>${x} · ${esc(AREA_DE(x)?.nombre.replace(/ \(.*/, '') ?? '')}</button>`).join('')}</div>` : ''}<p style="color:var(--suave);font-size:14px">Los límites cambian de una persona a otra.</p>`);
  } else {
    const n = q.pieza, d = DETALLE[n]; ponSel({ p: [n] }); const l = q.lado || 1, con = [...conecta(n)], nm = D.volumen.nombres.indexOf(n); corte.sel.value = corte.eje && nm > 0 ? nm : 0;
    if (modo !== 'zonas' && !corte.eje) traza(con.filter((x) => dePieza(x).length).map((x) => [cen(n, l), cen(x, l)])); else traza([]);
    abre(n, con.length ? '' : null, COL[n] ?? '#f1c0b4', null, d ? `<h3>Qué hace</h3><p>${esc(d.f)}</p><h3>En tu día a día</h3><p>${esc(d.b)}</p>${corte.eje || modo === 'zonas' ? '' : `<div class="acc"><button id="bsola">${sola === n ? 'Ver todo' : 'Verla sola'}</button></div>`}<h3>Con qué conecta</h3><div class="con">${con.map((c) => `<button data-n="${esc(c)}">${esc(CORTO(c))}</button>`).join('')}</div><h3>Qué sustancias usa</h3><p>${esc(d.l)}</p><h3>Una curiosidad</h3><p>${esc(d.d)}</p>` : '');
    const b = $('#bsola'); if (b) b.onclick = () => { if (sola === n) { sola = null; focoP = null; encuadra = true; elige({ pieza: n, lado: l }); } else { sola = n; const m = dePieza(n), bb = new THREE.Box3(); m.forEach((o) => { o.geometry.computeBoundingBox(); bb.union(o.geometry.boundingBox); }); focoP = { c: bb.getCenter(V3()), r: bb.getSize(V3()).length() }; encuadra = true; traza([]); b.textContent = 'Ver todo'; } };
  }
  $('#cuerpo').querySelectorAll('[data-a]').forEach((b) => { b.onclick = () => elige({ area: b.dataset.a }); }); $('#cuerpo').querySelectorAll('[data-n]').forEach((b) => { b.onclick = () => { sola = null; focoP = null; elige({ pieza: b.dataset.n, lado: q.lado }); }; });
}
$('#ficha .x').innerHTML = ICONO.x; $('#ficha .x').onclick = () => elige(null);
// — En acción
function empieza(a, i = 0) { accion = a; $('#barra').style.visibility = 'visible'; $('#lsl').textContent = a.n; auto = !Q.has('d'); tAuto = 0; ponPaso(i); botonPlay(); }
function ponPaso(i) {
  paso = i; const p = accion.pasos[i], prev = accion.pasos[i - 1]; $('#vsl').textContent = `${i + 1} de ${accion.pasos.length}`; val = valObj = accion.pasos.length > 1 ? i / (accion.pasos.length - 1) : 1; relato(p.a?.length && !p.p ? AREA_DE(p.a[0])?.nombre.replace(/ \(.*/, '') ?? '' : p.p.map(CORTO).join(' y '), p.t); ponSel({ a: p.a, p: p.p }); U.uSelC.value.set(p.calma ? '#9fe6d8' : '#ffae45'); const giro = ctl.autoRotate; vista(p.v === 'medial' ? 'medial' : null, VISTAS[p.v]); ctl.autoRotate = giro && p.v === 'dentro';
  const c = (q) => (q.a?.length && !(q.p?.length && q.v === 'dentro') ? q.a.map((n) => anclaArea(n, p.v === 'medial' ? -1 : 1)?.p).filter(Boolean) : []).concat(q.a?.length && q.v !== 'dentro' ? [] : (q.p ?? []).map((n) => cen(n, p.v === 'medial' ? -1 : 1))), A = prev ? c(prev) : [], Bn = c(p); traza(A.length ? Bn.slice(0, 3).map((b, k) => [A[k % A.length], b]) : [], p.calma ? '#9fe6d8' : '#ffd9a0'); Bn.slice(0, 2).forEach((x, k) => destello(x, k));
}
let nP = 0; function destello(p, k = 0) { const u = U.uP.value[nP++ % 5]; u.set(p.x, p.y, p.z, -k * .2); }

// ———————————————————————————————————————————————— Tocar y saber qué está delante (se pinta una copia pequeña con números en vez de colores)
const rt = new THREE.WebGLRenderTarget(8, 8, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }); let ids = null, idW = 0, idH = 0;
function matId(m) { return m.userData.mId ??= new THREE.ShaderMaterial({ side: 2, clipping: true, uniforms: { ...U, uPela: m.userData.mat.userData.u.uPela, uId: { value: m.userData.id } }, vertexShader: `#include <common>\n#include <clipping_planes_pars_vertex>\nattribute vec3 aI; attribute float aBro; uniform float uInfla; varying vec3 vP0; varying float vB; void main(){ vec3 transformed=mix(position,aI,uInfla); vP0=position; vB=aBro; vec4 mvPosition=modelViewMatrix*vec4(transformed,1.); gl_Position=projectionMatrix*mvPosition; \n#include <clipping_planes_vertex>\n }`, fragmentShader: `#include <common>\n#include <clipping_planes_pars_fragment>\nvarying vec3 vP0; varying float vB; uniform float uPela,uId; ${PELA_F} void main(){ \n#include <clipping_planes_fragment>\n if(uPela>.001 && mix(.60,-.62,uPela)<hondura(vP0)) discard; gl_FragColor=vec4(uId/255.,floor(vB+.5)/255.,0.,1.); }` }); }
const matCorteId = new THREE.MeshBasicMaterial({ color: 0x0000ff, side: 2 });
function pintaIds(w, h) {
  idW = w; idH = h; rt.setSize(w, h); const esc0 = [polvo, arcos, ...Object.values(fibras)].map((o) => [o, o.visible]); esc0.forEach(([o]) => { o.visible = false; }); const g = []; for (const m of mallas) { if (!m.visible) continue; g.push([m, m.material]); if (m.material === cristal || m.userData.agua) { m.visible = false; continue; } const i = matId(m); i.clippingPlanes = m.userData.mat.clippingPlanes; m.material = i; } const cm = corte.malla?.material; if (corte.malla) corte.malla.material = matCorteId;
  const f = render.toneMapping, cl = new THREE.Color(); render.getClearColor(cl); const al = render.getClearAlpha(); render.toneMapping = THREE.NoToneMapping; render.setClearColor(0, 0); render.setRenderTarget(rt); render.clear(); render.render(escena, camara); ids = new Uint8Array(w * h * 4); render.readRenderTargetPixels(rt, 0, 0, w, h, ids); render.setRenderTarget(null); render.toneMapping = f; render.setClearColor(cl, al);
  g.forEach(([m, x]) => { m.material = x; m.visible = true; }); if (cm) corte.malla.material = cm; esc0.forEach(([o, v]) => { o.visible = v; });
}
const idEn = (x, y) => { const i = Math.floor(lim(x / innerWidth, 0, .999) * idW), j = Math.floor(lim(1 - y / innerHeight, 0, .999) * idH), k = (j * idW + i) * 4; return [ids[k], ids[k + 1], ids[k + 2]]; };
const rayo = new THREE.Raycaster(); let ini = null;
render.domElement.addEventListener('pointerdown', (e) => { ini = [e.clientX, e.clientY, performance.now()]; });
render.domElement.addEventListener('pointerup', (e) => {
  if (!ini || Math.hypot(e.clientX - ini[0], e.clientY - ini[1]) > 8 || performance.now() - ini[2] > 600) return; toca(e.clientX, e.clientY);
});
function toca(x, y) {
  pintaIds(Math.round(innerWidth / 2), Math.round(innerHeight / 2)); const [i, a, c] = idEn(x, y);
  if (c > 200 && corte.voces) { rayo.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), camara); const p = rayo.ray.intersectPlane(corte.plano, V3()), n = p && etiq3(p); if (n) { destello(p); return elige({ pieza: n === 'Tronco del encéfalo' ? 'Protuberancia (puente)' : n === 'Diencéfalo ventral' ? 'Hipotálamo' : n, corte: n }); } return elige(null); }
  const m = mallas.find((o) => o.userData.id === i); if (!m) return elige(null); if (modo === 'accion') return;
  destello(m.userData.centro); if (modo === 'areas' && corteza.includes(m)) return a ? elige({ area: String(a), tocado: 1 }) : elige(null); elige({ pieza: m.userData.nombre, lado: m.userData.lado || 1 });
}

// ———————————————————————————————————————————————— Nombres flotantes
const capaEt = $('#etiquetas'), ets = []; {
  const pon = (n, p, nrm, m, tipo, c) => { const d = document.createElement('button'); d.className = 'et'; d.tabIndex = -1; d.textContent = tipo === 'area' ? n : CORTO(n); d.style.background = '#' + col(c).lerp(col('#fff'), lim(.52 - col(c).getHSL({}, THREE.SRGBColorSpace).l, 0, .3)).getHexString(); d.onclick = () => elige(tipo === 'area' ? { area: n, tocado: 1 } : { pieza: n, lado: m.userData.lado || 1 }); capaEt.append(d); ets.push({ d, n, p, nrm, m, tipo, a: 0, w: 0 }); };
  for (const m of corteza) { const { nv, centro: c, ref, k, lado } = m.userData, h = H[lado > 0 ? 'izq' : 'der']; for (const dir of k === 5 ? [V3(-lado, 0, 0)] : k === 6 ? [V3(lado, 0, 0)] : [V3(lado, 0, 0), V3(-lado, 0, 0), k === 4 ? V3(0, 0, -1) : k === 3 ? V3(0, -1, 0) : V3(0, 1, 0)]) { let b = -1, q = 9; for (let i = 0; i < nv; i += 3) { const v = ref[i], nx = h.NI[v * 3] * dir.x + h.NI[v * 3 + 1] * dir.y + h.NI[v * 3 + 2] * dir.z; if (nx < .7 || h.S[v] > 125) continue; const e = Math.hypot(h.P[v * 3] - c.x, h.P[v * 3 + 1] - c.y, h.P[v * 3 + 2] - c.z); if (e < q) { q = e; b = v; } } if (b >= 0) pon(LOB[k], V3(h.P[b * 3], h.P[b * 3 + 1], h.P[b * 3 + 2]), dir, m, 'lobulo', COL[LOB[k]]); } }
  for (const m of dentro) pon(m.userData.nombre, m.userData.centro, null, m, 'pieza', COL[m.userData.nombre]); for (const m of blancas) pon('Sustancia blanca', V3(m.userData.lado * .33, .2, 0), V3(m.userData.lado, 0, 0), m, 'pieza', COL['Sustancia blanca']);
  for (const a of AREAS) for (const l of [1, -1]) { const k = anclaArea(a.n.split('-')[0], l); if (!k) continue; const h = H[l > 0 ? 'izq' : 'der']; pon(a.n, k.p, k.n, corteza.find((m) => m.userData.lado === l && m.userData.k === h.L[k.v]) ?? corteza[0], 'area', a.color); ets.at(-1).pi = V3(h.I[k.v * 3], h.I[k.v * 3 + 1], h.I[k.v * 3 + 2]); }
}
const DEN = new Set(['Hipocampo', 'Amígdala', 'Tálamo', 'Hipotálamo', 'Núcleo caudado', 'Putamen', 'Ventrículo lateral', 'Cuerpo calloso', 'Núcleo accumbens', 'Glándula pineal', 'Hipófisis', 'Fórnix']); let marco = 0; const tmp = V3(), tmp2 = V3();
function nombra() {
  marco++; const ficha = $('#ficha').classList.contains('on'), alto = innerHeight <= 520 ? innerHeight - 112 : ficha ? innerHeight - $('#ficha').offsetHeight - 4 : innerHeight - 214, oc = [], ver = nombres && !(ficha && modo !== 'areas' && !sola); if (marco % 18 === 1) pintaIds(Math.round(innerWidth / 5), Math.round(innerHeight / 5));
  const cand = []; for (const e of ets) { let ok = ver && e.m.visible; if (ok) { if (modo === 'zonas') ok = e.tipo === 'lobulo' || (e.tipo === 'pieza' && ['Cerebelo', 'Protuberancia (puente)'].includes(e.n)); else if (modo === 'areas') ok = e.tipo === 'area'; else if (modo === 'dentro') ok = !corte.eje && e.tipo === 'pieza' && DEN.has(e.n) && (!e.m.userData.lado || e.m.userData.lado * camara.position.x > 0); else if (modo === 'capas') ok = val > .985 && e.tipo === 'pieza' && DEN.has(e.n) && e.m.userData.lado >= 0 && S.pela > .98; else if (modo === 'avanzado') ok = val > .3 && (e.tipo === 'lobulo' ? e.nrm.x * camara.position.x > 0 : e.tipo === 'pieza' && (!e.m.userData.lado || e.m.userData.lado * camara.position.x > 0)); else ok = false; if (sel?.area && modo === 'areas') ok &&= e.n === AREA_DE(sel.area)?.n || AREA_DE(sel.area)?.conecta.includes(e.n); }
    if (ok) { tmp.copy(e.p); if (e.pi) tmp.lerp(e.pi, U.uInfla.value); e.m.localToWorld(tmp); tmp2.copy(camara.position).sub(tmp).normalize(); if (e.nrm && e.nrm.dot(tmp2) < .22) ok = false; const z = tmp.distanceTo(camara.position); tmp.project(camara); e.x = (tmp.x + 1) / 2 * innerWidth; e.y = (1 - tmp.y) / 2 * innerHeight; e.z = z; if (tmp.z > 1 || e.y < 186 || e.y > alto) ok = false; if (ok && ids && modo !== 'dentro' && !(modo === 'avanzado' && e.tipo === 'pieza')) { const i = idEn(e.x, e.y); if (i[0] !== e.m.userData.id && !(e.tipo === 'pieza' && modo === 'capas')) ok = false; } }
    if (ok) cand.push(e); else { e.a = 0; } }
  cand.sort((a, b) => (b.a - a.a) || a.z - b.z); const ya = new Set(); for (const e of cand) { const cl = e.n + (modo === 'areas' ? e.m.userData.lado : ''); if (ya.has(cl)) { e.a = 0; continue; } ya.add(cl); e.w ||= e.d.offsetWidth || 60; let y = null; for (const dy of e.tipo === 'area' ? [0] : [0, 30, -30, 60, -60]) if (!oc.some(([X, Y, W]) => Math.abs(X - e.x) < (W + e.w) / 2 + 3 && Math.abs(Y - e.y - dy) < 30)) { y = e.y + dy; break; } if (y === null) { e.a = 0; continue; } e.a = 1; oc.push([e.x, y, e.w]); e.d.style.transform = `translate(${lim(e.x, e.w / 2 + 6, innerWidth - e.w / 2 - 6).toFixed(1)}px,${(y - 20).toFixed(1)}px) translate(-50%,-50%)`; }
  for (const e of ets) { if (e.o !== e.a) { e.o = e.a; e.d.style.opacity = e.a; e.d.style.pointerEvents = e.a ? 'auto' : 'none'; } }
}

// ———————————————————————————————————————————————— Botones
const solo = Q.get('modos')?.split(','); for (const [m, n] of MODOS.filter(([m]) => !solo || solo.includes(m))) { const b = document.createElement('button'); b.textContent = n; b.dataset.m = m; b.setAttribute('role', 'tab'); b.onclick = () => cambia(m); $('#modos').append(b); } if (solo?.length === 1) $('#modos').style.display = 'none';
for (const [v, d] of Object.entries(CARA)) { const b = document.createElement('button'); b.dataset.v = v; b.setAttribute('aria-label', NOMV[v]); b.title = NOMV[v]; b.innerHTML = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.700" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`; b.onclick = () => vista(v); $('#vistas').append(b); }
$('#giro').innerHTML = ICONO.giro; $('#giro').onclick = () => { ctl.autoRotate = !ctl.autoRotate; mira = null; };
$('#play').onclick = () => { if (modo === 'accion' && !accion) { pulsa(chips.children[0]); return empieza(ACCIONES[0]); } if (modo === 'dentro' && !corte.eje) ponCorte('lado'); auto = !auto; if (auto) { cierra(); if (modo !== 'accion') { if (sel) elige(null); tAuto = 0; } else if (paso >= accion.pasos.length - 1) { tAuto = 0; ponPaso(0); } } botonPlay(); };
const sl = $('#sl'); sl.oninput = () => { auto = false; botonPlay(); if (modo === 'accion') { if (!accion) return; const i = Math.round(sl.value * (accion.pasos.length - 1)); if (i !== paso) ponPaso(i); return; } valObj = +sl.value; if (modo === 'dentro' && corte.eje) val = valObj; };
ctl.addEventListener('start', () => { mira = null; encuadra = false; }); addEventListener('resize', () => { camara.aspect = innerWidth / innerHeight; camara.updateProjectionMatrix(); render.setSize(innerWidth, innerHeight); polvo.material.uniforms.uE.value = innerHeight * dpr; encuadra = true; });

// ———————————————————————————————————————————————— Cada fotograma
const reloj = new THREE.Clock(); let lento = 0, mide = 0, prox = 1.5; const va = (a, b, dt, v = 5) => a + (b - a) * (1 - Math.exp(-dt * v));
function fotograma(dt) {
  U.uT.value += dt; const t = U.uT.value;
  if (auto) { tAuto += dt; if (modo === 'accion') { if (tAuto > 6.5) { tAuto = 0; if (paso < accion.pasos.length - 1) ponPaso(paso + 1); else { auto = false; botonPlay(); } } } else { const T = { capas: 15, zonas: 5, dentro: 9, areas: 6, avanzado: 7 }[modo], c = (tAuto % (T * 2 + 3)); valObj = c < T ? tramo(c, 0, T) * (modo === 'capas' ? 1 : 1) : c < T + 1.5 ? 1 : 1 - tramo(c, T + 1.5, T * 2 + 1.5); if (modo === 'capas') valObj = c < T ? c / T : valObj; if (modo === 'dentro') val = valObj; } }
  val = va(val, valObj, dt, auto ? 8 : 4.5); if (Math.abs(val - valObj) < .0005) val = valObj;
  if (modo !== 'accion') { if (document.activeElement !== sl || auto) sl.value = valObj; $('#vsl').textContent = ''; } else sl.value = val; sl.style.setProperty('--v', `${sl.value * 100}%`);
  const C = modo === 'capas', d = val;
  if (C) { let e = 0; ETAPAS.forEach(([x], i) => { if (d >= x - .001) e = i; }); if (e !== etapa) { etapa = e; if (!sel) relato(ETAPAS[e][1], ETAPAS[e][2]); [...chips.children].forEach((x, i) => { x.setAttribute('aria-pressed', i === e); if (i === e && auto) x.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' }); }); } }
  const acc = modo === 'accion' && accion ? accion.pasos[paso] : null, verDentro = acc?.v === 'dentro' || !!acc?.f, cortando = modo === 'dentro' && corte.eje && corte.malla;
  const O = { pela: C ? tramo(d, .0, .30) : 0, pelaB: C ? tramo(d, .30, .56) : modo === 'dentro' && !cortando || verDentro ? 1 : 0, fib: C ? tramo(d, .28, .5) * (1 - tramo(d, .74, .88)) : modo === 'dentro' && S.fibras && !cortando ? .62 : acc?.f ? 1.2 : verDentro ? .16 : 0, cris: modo === 'dentro' && !cortando || verDentro ? 1 : 0, sep: modo === 'zonas' ? d : 0, torre: modo === 'avanzado' ? d : 0, abre: C ? tramo(d, .84, 1) : 0, cer: C ? tramo(d, .60, .74) : 0, sel: S.selObj && !corte.eje ? 1 : 0, infla: modo === 'areas' ? d : 0 };
  for (const k of ['pela', 'pelaB']) S[k] = C || Math.abs(O[k] - S[k]) < .01 ? (C ? O[k] : O[k]) : S[k]; if (!C) { S.pela = 0; S.pelaB = O.pelaB; } for (const k of ['fib', 'cris', 'sep', 'torre', 'abre', 'cer', 'sel']) S[k] = va(S[k], O[k], dt, k === 'sel' ? 5 : 7); U.uInfla.value = va(U.uInfla.value, O.infla, dt, 7); U.uSel.value = S.sel; U.uMezcla.value = lim(U.uMezcla.value + dt * 1.5);
  if (cortando && val !== corte.x) { corte.x = val; aplicaCorte(); }
  const late = QUIETO ? 0 : Math.pow(Math.max(0, Math.sin(t * 1.15)), 6) * .0035 + Math.sin(t * .9) * .0015; raiz.scale.setScalar(1 + late);
  const vidrio = modo === 'dentro' && !cortando || verDentro; cristal.uniforms.uAl.value = modo === 'dentro' ? 1 - .85 * d : 1;
  for (const m of mallas) { const u = m.userData, co = corteza.includes(m), bl = u.nombre === 'Sustancia blanca', mu = u.mat.userData.u; let v = !ocultas.has(u.capa) || (modo === 'accion' && u.luce); if (medio && u.lado > 0 && (co || bl || modo === 'areas')) v = false; if (medio && u.lado > 0 && modo !== 'accion') v = false;
    if (sola) v = u.nombre === sola; if (co) { m.geometry.setDrawRange(0, C && S.pela > .001 || S.sep > .004 || S.torre > .004 || cortando || medio || sola ? Infinity : u.fuera); mu.uPela.value = C ? S.pela : 0; if (S.pela > .995) v = false; m.material = vidrio && !sola ? cristal : u.mat; if (sola === u.nombre) m.material = u.mat; } else if (bl) { mu.uPela.value = C ? S.pelaB : 0; if (sola ? false : C ? S.pelaB > .995 : vidrio || modo === 'zonas' || U.uInfla.value > .01 || (modo === 'areas') || (modo === 'accion' && verDentro)) v = false; } else if (u.capa === 'cerebelo') { mu.uPela.value = C ? S.cer * .92 + (S.cer > .99 ? .08 : 0) : 0; if (C && S.cer > .97) v = false; if (U.uInfla.value > .25) v = false; } else { if (modo === 'zonas' && u.capa !== 'tronco') v = false; if (modo === 'areas' && (u.capa !== 'tronco' || U.uInfla.value > .25)) v = false; if (modo === 'accion' && !verDentro && u.capa !== 'tronco') v = false; if (C && S.pela < .02 && u.capa !== 'tronco') v = false; }
    if (u.capa === 'ventriculos') { u.agua = true; if (modo === 'accion') v = false; } m.visible = v;
    m.position.copy(u.dZ).multiplyScalar(S.sep).addScaledVector(u.dT, S.torre); if (S.abre > .001 && !co && !bl) m.position.addScaledVector(u.dT, S.abre * .62); if (modo === 'zonas' && !co && u.capa === 'tronco') m.position.copy(V3(0, -.24, 0)).multiplyScalar(S.sep); }
  if (cortando) for (const m of mallas) if (dentro.includes(m) && !['cerebelo', 'tronco'].includes(m.userData.capa)) m.visible = false;
  for (const [k, f] of Object.entries(fibras)) { let a = S.fib; if (acc?.f) a = k === acc.f ? S.fib : 0; if (sola || sel && modo === 'dentro') a *= .25; f.material.uniforms.uA.value = a; f.visible = a > .01; }
  prox -= dt; if (prox < 0 && !QUIETO) { prox = 1.4 + Math.random() * 1.6; const h = Math.random() < .5 ? H.izq : H.der, v = Math.floor(Math.random() * h.n); destello(V3(h.P[v * 3], h.P[v * 3 + 1], h.P[v * 3 + 2])); } for (const p of U.uP.value) p.w += dt * .85;
  // Cámara: encuadra según la pantalla y lo abierto que esté
  const fi = $('#ficha').classList.contains('on'), bajo = innerHeight <= 520, ar = foto ? 0 : bajo ? 58 : fi ? 116 : 166, ba = foto ? innerHeight : bajo ? innerHeight - (fi ? 10 : 112) : fi ? innerHeight - $('#ficha').offsetHeight - 14 : innerHeight - 196, hueco = Math.max(120, ba - ar), infl = U.uInfla.value, na = focoP ? focoP.r * .92 : 1.05 + S.sep * .74 + infl * .42 + S.torre * .05, nh = focoP ? focoP.r * .92 : 1.02 + S.sep * .42 + S.torre * (fi ? .35 : 1.55) + S.abre * .30 + infl * .02, tg = 2 * Math.tan(camara.fov * Math.PI / 360), dist = Math.max(.75, na / (tg * innerWidth / innerHeight), nh / (tg * hueco / innerHeight)) + (focoP ? .1 : .32);
  centroObj.set(0, focoP ? focoP.c.y : -.02 - S.sep * .03 + S.torre * .30 + S.abre * -.05, 0); if (focoP) centroObj.copy(focoP.c); else if (fi && modo === 'avanzado' && foco2) centroObj.set(0, (foco2.userData.centro.y + foco2.position.y) * .85, 0); ctl.target.lerp(centroObj, 1 - Math.exp(-dt * 4));
  if (mira || encuadra) { const o = camara.position.clone().sub(ctl.target), r = o.length(), n = o.normalize(); if (mira) { if (n.dot(mira) < -.97) n.add(V3(.05, .1, .05)); n.lerp(mira, 1 - Math.exp(-dt * 3.4)).normalize(); if (n.dot(mira) > .99995) mira = null; } camara.position.copy(ctl.target).addScaledVector(n, encuadra ? va(r, dist, dt, 3.4) : r); }
  const sube = foto ? 0 : innerHeight / 2 - (ar + ba) / 2; u0 = va(u0, sube, dt, 5); if (u0 > .5) camara.setViewOffset(innerWidth, innerHeight, 0, u0, innerWidth, innerHeight); else camara.clearViewOffset(); ctl.update();
  foco1.position.copy(camara.position).applyAxisAngle(V3(0, 1, 0), -.75).add(V3(0, 1.8, 0)); contra.position.copy(camara.position).multiplyScalar(-1).add(V3(0, 1.4, 0)).applyAxisAngle(V3(0, 1, 0), .5); lila.position.copy(camara.position).applyAxisAngle(V3(0, 1, 0), 1.3);
  render.render(escena, camara); if (!foto) nombra();
}
let u0 = 0;
// — Arranque
const pedido = { avanzado: 'avanzado', zonas: 'zonas', dentro: 'dentro', capas: 'capas', areas: 'areas', brodmann: 'areas', accion: 'accion' }[Q.get('modo')] ?? 'capas'; if (foto) document.body.classList.add('foto'); cambia(pedido);
if (Q.get('corte')) ponCorte(Q.get('corte')); if (Q.has('d')) { valObj = val = +Q.get('d'); corte.x = val; } if (Q.get('area')) elige({ area: Q.get('area') }); if (Q.get('pieza')) elige({ pieza: Q.get('pieza') }); if (Q.get('accion')) { const [a, i] = Q.get('accion').split(':'), k = ACCIONES.findIndex((x) => x.id === a); pulsa(chips.children[k]); empieza(ACCIONES[k], +(i ?? 0)); } if (Q.get('vista')) vista(Q.get('vista')); if (Q.has('quieto')) ctl.autoRotate = false;
camara.position.copy(mira ?? V3(...VISTAS.dentro)).multiplyScalar(4.2); render.compile(escena, camara);
globalThis.visor = { mallas, ets, U, S, H, toca, camara, ctl, elige, cambia, fotograma, ponSel, ponCorte, traza, vista, raiz, THREE, corteza, cristal, render, escena, para: () => render.setAnimationLoop(null), pon: (d) => { val = valObj = d; } };
if (Q.has('paso')) for (let i = 0; i < +Q.get('paso'); i++) fotograma(.05);
render.setAnimationLoop(() => { const r = reloj.getDelta(), dt = Math.min(r, .05); fotograma(dt); if (r < .5) { mide++; lento += r; if (mide === 45) { if (lento / mide > .030 && dpr > 1) { dpr = Math.max(1, dpr * .78); render.setPixelRatio(dpr); polvo.material.uniforms.uE.value = innerHeight * dpr; } mide = lento = 0; } } });
$('#carga').style.opacity = 0; setTimeout(() => $('#carga').remove(), 900);
