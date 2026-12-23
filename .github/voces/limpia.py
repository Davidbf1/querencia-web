# Limpia el final de cada frase grabada. Chatterbox, al acabar, a veces toma aire y empieza una sílaba que no está en el texto
# (se oye «una letra» y un corte seco). Aquí se busca dónde acaba de verdad la última palabra, se quita lo que sobra y se
# cierra con una caída suave. Uso como módulo: limpia(onda, texto) → (onda, resto en segundos, nota).
import re, numpy as np
SR, H = 24000, 240                                         # se mide cada 10 ms
def trozos(t, maxc=240):                                   # igual que en grabar.py: los textos largos se graban por partes
    out, cur = [], ''
    for f in re.split(r'(?<=[.!?…:;])\s+', t):
        if cur and len(cur) + len(f) + 1 > maxc: out.append(cur); cur = f
        else: cur = (cur + ' ' + f).strip()
    return out + [cur]
def _db(x): n = len(x) // H; return 20 * np.log10(np.sqrt((x[:n * H].reshape(-1, H).astype(np.float64) ** 2).mean(1)) + 1e-6)
def _graves(x):                                            # por debajo de 1 kHz: la voz tiene mucho; el aire, casi nada
    n = 2 ** int(np.ceil(np.log2(len(x)))); f = np.fft.rfft(x, n); q = np.fft.rfftfreq(n, 1 / SR); f[(q < 90) | (q > 1000)] = 0
    return np.fft.irfft(f, n)[:len(x)]
def bloques(x):
    """Tramos con voz [inicio, fin) en pasos de 10 ms; los huecos cortos (oclusivas) no separan."""
    e, g = _db(x), _db(_graves(x)); on = (g > np.percentile(g, 90) - 24) | (e > np.percentile(e, 90) - 17); out = []
    for i in np.flatnonzero(on):
        if out and i - out[-1][1] <= 15: out[-1][1] = i + 1
        else: out.append([i, i + 1])
    return out, e
def fin_real(x, t, duda=None):
    """Paso de 10 ms en que acaba la última palabra. `duda` recoge los casos en que conviene escuchar."""
    b, e = bloques(x); cola = re.split(r'[,;:.!?…—–]\s+|\s+(?=[(«¿¡"])', t.strip())[-1]; letras = len(re.sub(r'\W', '', cola))
    while len(b) > 1:
        dur, hueco = (b[-1][1] - b[-1][0]) * 10, (b[-1][0] - b[-2][1]) * 10
        # Lo que quedaría por decir tras la última coma necesita, como poco, una duración: si el tramo es mucho más corto, sobra.
        if hueco >= 200 and dur <= 520 and dur < max(110, letras / 24 * 1000):
            if duda is not None and dur > 110: duda.append((b[-2][1], b[-1][1]))
            b.pop()
        else: break
    return b[-1][1] if b else len(e)
def cierra(x, fin, aire=.16):
    """Deja que la palabra se apague (sin cortar la última consonante) y baja a cero con suavidad."""
    a = min(len(x), fin * H + int(.05 * SR)); z = min(len(x), a + int(aire * SR)); y = x[:z].copy(); n = z - a
    if n > 8: y[a:] *= .5 + .5 * np.cos(np.linspace(0, np.pi, n))
    m = min(len(y), int(.012 * SR)); y[:m] *= np.linspace(0, 1, m)
    k = min(len(y), int(.02 * SR)); y[-k:] *= np.linspace(1, 0, k)
    return y
def partes(w):
    """Las partes que se grabaron por separado van unidas con 0,25 s de silencio exacto."""
    z = np.abs(w) < 2e-4; d = np.diff(np.r_[0, z.astype(np.int8), 0]); i, j = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
    c = [(a, b) for a, b in zip(i, j) if b - a > .19 * SR and a > .3 * SR and b < len(w) - .3 * SR]; out, k = [], 0
    for a, b in c: out.append(w[k:a]); k = b
    return out + [w[k:]]
def limpia(w, t, union=.3):
    ps, ts = partes(w), trozos(t); ts = ts if len(ts) == len(ps) else [t] * len(ps); out, resto, dudas = [], 0., []
    for x, y in zip(ps, ts):
        d = []; f = fin_real(x, y, d); n = len(x) // H; resto += max(0, n - f) / 100 if d or n - f > 25 else 0
        dudas += [(len(out) // 2, y, *q) for q in d]; out += [cierra(x, f), np.zeros(int(union * SR), np.float32)]
    return np.concatenate(out[:-1]).astype(np.float32), resto, dudas
