"""La voz, sin prisa: cada frase baja hasta el mismo ritmo tranquilo, hable como hable esa voz, y las pausas respiran.
Lo pidió el usuario el 28-dic: «sobre todo lo principal es que calme y que suene tranquila». La que gustó (Martín) va a unas 5 sílabas por segundo; las demás iban a 6 o 7.
from calma import serena;  w = serena(w, texto, sr, voz)"""
import re, subprocess, numpy as np
RITMO = 5.0                                                    # sílabas por segundo mientras habla (sin contar pausas)
POR_VOZ = {}                                                   # si el usuario elige otro ritmo para una voz: {'7bruma': 4.5}
SUELO = .8                                                     # más lento que esto, la voz suena arrastrada: lo que falte se gana con pausas
CIFRA = 'cero uno dos tres cuatro cinco seis siete ocho nueve'.split()
def silabas(t):
    t = re.sub(r'\d', lambda m: ' ' + CIFRA[int(m[0])] + ' ', t.lower()); return max(1, len(re.findall(r'[aeiouáéíóúü]+', re.sub(r'([aeoáéó])(?=[aeoáéó])|([íú])(?=[aeo])|([aeo])(?=[íú])', lambda m: m[0] + ' ', t))))
def tramos(w, sr, minimo=.16):
    """(principio, fin) hablado y los silencios de dentro, en muestras."""
    h = int(.01 * sr); e = np.sqrt((w[:len(w) // h * h].reshape(-1, h) ** 2).mean(1) + 1e-12); e = np.convolve(e, np.ones(3) / 3, 'same'); on = np.flatnonzero(e > np.percentile(e, 95) * .06)
    if not len(on): return 0, len(w), []
    s = [(int(a + 1) * h, int(b) * h) for a, b in zip(on, on[1:]) if (b - a - 1) * h / sr >= minimo]; return int(on[0]) * h, int(on[-1] + 1) * h, s
def estira(w, sr, r):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', '-af', f'atempo={r:.4f}', '-f', 'f32le', '-'], input=w.astype(np.float32).tobytes(), capture_output=True, check=True).stdout, np.float32) if r < .995 else w
def factor(w, texto, sr, ritmo, suelo=SUELO):
    a, b, s = tramos(w, sr); habla = (b - a - sum(y - x for x, y in s)) / sr; return float(np.clip(ritmo / (silabas(texto) / max(habla, .2)), suelo, 1.))
def serena(w, texto, sr, voz='', ritmo=None, pausas=1.35, suelo=SUELO):
    """La frase a su ritmo tranquilo, con el mismo tono. Las pausas de dentro se alargan (de 0,3 a 0,9 s)."""
    w = estira(w, sr, factor(w, texto, sr, ritmo or POR_VOZ.get(voz, RITMO), suelo)); a, b, s = tramos(w, sr); out, x = [], 0; f = int(.012 * sr)
    for p, q in s:
        d = (q - p) / sr; falta = max(0., min(.9, max(.3, d * pausas)) - d); m = (p + q) // 2; c = w[x:m].copy(); c[-f:] *= np.linspace(1, 0, f); out += [c, np.zeros(int(falta * sr), np.float32)]; x = m
        if m + f < len(w): w = w.copy(); w[m:m + f] *= np.linspace(0, 1, f)
    return np.concatenate(out + [w[x:]]).astype(np.float32)
