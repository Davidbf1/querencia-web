# El brazo como es: hombro, codo y muñeca en tres dimensiones, con largos fijos y la muñeca dentro de lo que un cuerpo puede hacer (hasta unos 55°).
# Medido en fotos y vídeos reales: al juntar las palmas el codo cae y el antebrazo SUBE en diagonal (30-40°) hasta la muñeca; nunca va horizontal con la mano a 90°.
# Lo usan el pintor (figuras.py: dónde van codo y muñeca) y las manos (coloca.py: hacia dónde miran los dedos y de dónde viene el antebrazo).
import re, numpy as np
U, F = 57., 49.                                                                    # brazo y antebrazo, en puntos del lienzo de 480
u = lambda v: np.asarray(v, float) / np.linalg.norm(v)
# Muñeca de cada postura: x desde el centro del pecho, y por debajo del hombro, z hacia quien mira; abre: cuánto se separa el codo del cuerpo.
FIN = {'rezo': dict(m=(5, 32, 31), abre=14), 'pecho': dict(m=(17, 37, 25), abre=24)}
SUBE = {25: dict(m=(16, 78, 40), abre=16), 50: dict(m=(15, 60, 38), abre=20), 75: {'rezo': dict(m=(5, 41, 40), abre=2), 'pecho': dict(m=(16, 46, 31), abre=22)}}
# Subir los brazos es abrirlos en arco (abajo a los lados → en cruz → arriba), casi estirados: brazo y antebrazo en grados desde «colgando», y cuánto van hacia delante.
ARCO = {25: (34, 44, 24), 50: (84, 92, 14), 75: (126, 146, 10)}
def cual(n):
    """('rezo'|'pecho', 25|50|75|100) si la postura sube las manos al pecho; ('arriba', 25|50|75) si los brazos se están abriendo hacia arriba; si no, None."""
    m = re.search(r'sentado-(rezo|pecho)(?:_(25|50|75))?$|(?:sentado|brazos)-(arriba)_(25|50|75)$', n); return ((m[1] or m[3]), int(m[2] or m[4] or 100)) if m else None
def medidas(n):
    c, t = cual(n); return FIN[c] if t == 100 else SUBE[t][c] if t == 75 else SUBE[t]
def brazo(n, S):
    """Codo y muñeca (desde el hombro; x hacia fuera, y abajo, z hacia quien mira) para unos hombros de media anchura S."""
    if cual(n)[0] == 'arriba':
        a, b, z = np.radians(ARCO[cual(n)[1]]); v = lambda t: np.array([np.sin(t) * np.cos(z), np.cos(t) * np.cos(z), np.sin(z)]); e = U * v(a); return e, e + F * v(b)
    q = medidas(n); w = np.array([q['m'][0] - S, *q['m'][1:]], float); D = min(np.linalg.norm(w), (U + F) * .995); w = u(w) * D; n_ = u(w); a = (U * U - F * F + D * D) / (2 * D); r = np.sqrt(max(U * U - a * a, 0))
    e1 = u(np.array([0, 1., 0]) - n_ * n_[1]); f = np.array([1., 0, 0]); e2 = u(f - n_ * n_[0] - e1 * e1[0]); g = np.radians(q['abre']); return n_ * a + r * (e1 * np.cos(g) + e2 * np.sin(g)), w
def coloca(k, n):
    """Pone codos y muñecas en el esqueleto (en su sitio, de frente)."""
    if not cual(n): return k
    k = k.copy(); S = abs(k[5, 0] - k[6, 0]) / 2; e, w = brazo(n, S); c = (k[5, 0] + k[6, 0]) / 2
    for h, co, mu, l in ((5, 7, 9, 1), (6, 8, 10, -1)):
        l = l * np.sign(k[5, 0] - k[6, 0]); k[co, :2] = k[h, :2] + (l * e[0], e[1]); k[mu, :2] = k[h, :2] + (l * w[0], w[1])
    return k
def mano(n, S=28):
    """Antebrazo y dedos de la mano derecha de la persona (x hacia el centro, y arriba, z hacia quien mira), con la muñeca doblada lo justo."""
    e, w = brazo(n, S); a = u((w - e) * (-1, -1, 1)); c, t = cual(n)
    if c == 'arriba':                                                              # la mano sigue al antebrazo; la palma mira al suelo y, al subir, una palma va mirando a la otra
        d = u(a + np.array([0, {25: .10, 50: .06, 75: .05}[t], 0])); o = {25: (.30, .80, .52), 50: (.05, .86, .50), 75: (-.62, .62, -.35)}[t]
    elif c == 'rezo' and t >= 75: d = u((.10, 1, .12 if t == 100 else .42)); o = (-1, .10, .10)
    else: d = u(a * (1, 1, .55) + np.array([.30 if t > 50 else .55, 0, 0]) * (1 if t > 25 else .4)); o = (-.10, .14, .98) if t > 25 else (-.22, .22, .95)
    return a, d, np.array(o, float), float(np.degrees(np.arccos(np.clip(a @ d, -1, 1))))
if __name__ == '__main__':
    for n in ('rezo_25', 'rezo_50', 'rezo_75', 'rezo', 'pecho_75', 'pecho', 'arriba_25', 'arriba_50', 'arriba_75'):
        for S in (26, 32): a, d, o, g = mano('sentado-' + n, S); print(n, S, 'antebrazo sube', round(float(np.degrees(np.arctan2(a[1], a[0])))), 'la muñeca dobla', round(g)); assert g < 58
