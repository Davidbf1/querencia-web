"""Pintor de Querencia (FLUX.2 klein 4B, licencia Apache 2.0). Pinta la escena entera de una vez y, si se le da una imagen de referencia, mantiene a la misma
persona, la misma ropa y el mismo sitio. Sustituye a SDXL-Lightning, que no sabía dibujar manos, pies ni patas.
python pinta.py <trabajos.json|laminas> <trozo> <trozos> <salida> [filtro]     (trozo -1: solo cuenta lo que falta)
Trabajo: {n, texto, ref: [rama/archivo | ruta], recorte: [x0, y0, x1, y1], sem, w, h, lado}. Lo que ya está en hechas.txt no se repite; si a una imagen le falta su referencia, espera a la vuelta siguiente."""
import gc, glob, hashlib, io, json, os, re, shutil, sys, time, urllib.request
D = os.path.dirname(os.path.abspath(__file__)); M = os.environ.get('MODELO', 'modelo'); REPO = 'black-forest-labs/FLUX.2-klein-4B'; T0 = time.time(); MIN = float(os.environ.get('MINUTOS', 300))
TAM = {'mini': (1024, 1024), 'portada': (1536, 640), 'cerebroimg': (1344, 768)}                # láminas; lo demás, en vertical
ESTILO = '3D animated feature film still, {}. Cinematic soft lighting, rich harmonious colors, highly detailed, a single coherent scene{}, no lettering.'
# solo se nombra a quien sale: decir «people and animals» en todas metía perros y gatos en habitaciones vacías
GENTE = re.compile(r'\b(man|men|woman|women|person|people|child|children|boy|girl|baby|friends?|family|couple|doctor|teacher|scientist|student|hands?|mother|father|grand\w+|patient|therapist|character|runner|\w*player|musician|worker|nurse|crowd|someone)\b')
BICHO = re.compile(r'\b(dogs?|cats?|horses?|birds?|fish|bears?|cows?|foxe?s?|owls?|rabbits?|mouse|mice|elephants?|lions?|deer|sheep|goats?|turtles?|frogs?|bees?|butterfl\w+|ducks?|ducklings?|chicks?|snails?|puppy|kitten|animals?|squirrels?|monkeys?|gulls?|swans?|whales?|dolphins?|parrots?|ants?|hamster|octopus|penguins?|wolf|wolves|hedgehog|crab|donkey|zebra)\b')
def quien(i): a, b = GENTE.search(i), BICHO.search(i); return ', anatomically correct people and animals' if a and b else ', anatomically correct people' if a else ', the animal has a natural anatomy' if b else ''
ORDEN = [('tema',), ('zona', 'larga-cerebro', 'neuro'), ('psico',), ('sonido', 'fondo'), ('mini', 'portada', 'cerebroimg')]               # lo que antes se puede publicar, primero
def trabajos(que, fil):
    """Una lista de trabajos (listas/*.json) o las ideas de las láminas (../cine3d/ideas/*.txt), con el mismo nombre que ya tenían."""
    if que != 'laminas': return [j for j in json.load(open(que if os.path.isfile(que) else f'{D}/listas/{que}.json')) if re.search(fil, j['n'])]
    sys.path.insert(0, f'{D}/../cine3d'); from pinta_ideas import ideas; antes = {x: i for i, x in enumerate(open(f'{D}/primero.txt').read().split())} if os.path.exists(f'{D}/primero.txt') else {}; out = []
    for v, _, idea, n in ideas():
        if idea[0] == '@' or v.startswith('plato-') or not re.search(fil, n): continue                              # los platos salen de su receta: listas/platos.json
        w, h = TAM.get(v.split('-')[0], (720, 1280)); out.append(dict(n=n, texto=ESTILO.format(idea.rstrip('.'), quien(idea.lower())), w=w, h=h, sem=int(hashlib.sha1(n.encode()).hexdigest()[:8], 16) % 10 ** 6, cal=84))
    return sorted(out, key=lambda j: (antes.get(j['n'].rsplit('-', 1)[0], 10 ** 6), next((i for i, z in enumerate(ORDEN) if j['n'].startswith(z)), 9)))
def baja(sub):
    if not glob.glob(f'{M}/{sub}/*'):
        from huggingface_hub import snapshot_download
        snapshot_download(REPO, local_dir=M, allow_patterns=[f'{sub}/*'])
    return f'{M}/{sub}'
def abre(r, cache={}):
    """Imagen de referencia: del disco o de una rama de este repositorio (rama/archivo)."""
    from PIL import Image
    if r not in cache:
        if os.path.exists(r): b = open(r, 'rb').read()
        else:
            try: b = urllib.request.urlopen(r if r.startswith('http') else f'https://raw.githubusercontent.com/{os.environ.get("GITHUB_REPOSITORY", "Davidbf1/querencia-web")}/{r}', timeout=60).read()
            except Exception as e: print('sin referencia', r, e, flush=True); return None
        cache[r] = Image.open(io.BytesIO(b)).convert('RGB')
    return cache[r]
if __name__ == '__main__':
    que, k, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sal = sys.argv[4] if len(sys.argv) > 4 else 'sal'; fil = sys.argv[5] if len(sys.argv) > 5 else ''; os.makedirs(sal, exist_ok=True)
    hechas = set(open('hechas.txt').read().split()) if os.path.exists('hechas.txt') else set(); J = [j for j in trabajos(que, fil) if j['n'] not in hechas]
    if k < 0: print(len(J)); sys.exit()
    T = int(os.environ.get('TROZO') or 0); J = J[k * T:(k + 1) * T] if T else J[k::n]; J = [j for j in J if not os.path.exists(f'{sal}/{j["n"]}.webp')]; J = [j for j in J if all(abre(r) for r in j.get('ref', []))]; print(len(J), 'imágenes', flush=True)
    if not J: sys.exit()
    import torch
    from diffusers import AutoencoderKLFlux2, FlowMatchEulerDiscreteScheduler, Flux2KleinPipeline, Flux2Transformer2DModel
    from PIL import Image
    from transformers import AutoTokenizer, Qwen3ForCausalLM
    BF = torch.bfloat16; torch.set_num_threads(int(os.environ.get('HILOS', os.cpu_count()))); rss = lambda: f"{int(open('/proc/self/status').read().split('VmRSS:')[1].split('kB')[0]) / 1e6:.1f} GB"
    # Primero se leen todas las frases y se suelta el lector (8 GB); después entra el pintor (8 GB). Así cabe en 16 GB.
    q = Qwen3ForCausalLM.from_pretrained(baja('text_encoder'), dtype=BF).eval(); p = Flux2KleinPipeline(scheduler=None, vae=None, text_encoder=q, tokenizer=AutoTokenizer.from_pretrained(baja('tokenizer')), transformer=None); E = {}
    with torch.no_grad():
        for j in J: E[j['texto']] = E[j['texto']] if j['texto'] in E else p.encode_prompt(j['texto'], device='cpu')[0].to(BF).clone()
    del p, q; gc.collect(); print('frases', len(E), round(time.time() - T0), 's', flush=True)
    if os.environ.get('SUELTA'): shutil.rmtree(f'{M}/text_encoder', ignore_errors=True)
    p = Flux2KleinPipeline(scheduler=FlowMatchEulerDiscreteScheduler.from_pretrained(baja('scheduler')), vae=AutoencoderKLFlux2.from_pretrained(baja('vae'), torch_dtype=BF), text_encoder=None, tokenizer=None, transformer=Flux2Transformer2DModel.from_pretrained(baja('transformer'), torch_dtype=BF)); p.set_progress_bar_config(disable=True); print('pintor listo', round(time.time() - T0), 's', rss(), flush=True)
    for j in J:
        if time.time() - T0 > MIN * 60: print('sin tiempo'); break
        t = time.time(); R = [abre(r) for r in j.get('ref', [])]; C = j.get('recorte'); R = [x.resize((1024, 1024), Image.LANCZOS).crop(C) if C and x.width == x.height else x for x in R]; l = j.get('lado', 768);   # recorte: solo esa zona de las referencias cuadradas (sobre 1024×1024)
        R = [x.resize((l, round(x.height * l / x.width / 16) * 16), Image.LANCZOS) for x in R]
        with torch.no_grad(): im = p(image=R or None, prompt_embeds=E[j['texto']], width=j.get('w', 768), height=j.get('h', 768), num_inference_steps=4, guidance_scale=1., generator=torch.Generator().manual_seed(j.get('sem', 1))).images[0]
        im.save(f'{sal}/{j["n"]}.webp', quality=j.get('cal', 94), method=6); print(j['n'], round(time.time() - t), 's', rss(), flush=True)
