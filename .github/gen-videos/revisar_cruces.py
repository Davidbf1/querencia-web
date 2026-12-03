"""Revisa que brazos y piernas no se intercambien ni crucen al lado del otro y que la cabeza acompañe al tronco."""
import math, sys
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import videos as V, revisar_esqueletos as R
def cruces(c):
    S = R.secuencia(c); F = S[len(S)//2-1] if c[0]=='gym' else S[-1]
    tam = math.dist(S[0]['cadera'], S[0]['cuello']) or 1; out = []
    for k in ('brazos', 'piernas'):
        o = 'cuello' if k == 'brazos' else 'cadera'
        def adel(p):  # cuánto va la punta 0 por delante de la 1 (perfil: en la dirección en que mira; de frente: en x)
            a, b = V.dos(p[k]); m = p.get('mira') or 1
            return ((a[1][0] - b[1][0]) * (1 if float(p.get('frente') or 0) >= .5 else m)) / tam
        x0, x1 = adel(S[0]), adel(F)
        fr0, fr1 = float(S[0].get('frente') or 0) >= .5, float(F.get('frente') or 0) >= .5
        if fr0 == fr1 and abs(x0) > .25 and abs(x1) > .25 and (x0 > 0) != (x1 > 0):
            out.append(f'{k} se intercambian ({x0:+.2f}→{x1:+.2f})')
        # de frente: cada mano/pie en su lado (0 a la izquierda de la imagen); si pasa al otro lado a mitad de camino
        def lado(p, i):
            e = V.dos(p[k])[i][1]; return (e[0] - p[o][0]) / tam * (1 if i == 1 else -1)
        for i in range(2):
            mids = [lado(p, i) for p in S if float(p.get('frente') or 0) >= .7]
            if mids and lado(S[0], i) > -.1 and lado(F, i) > -.1 and min(mids) < -.35:
                out.append(f'{k}{i} cruza al otro lado ({min(mids):+.2f})')
    # cabeza que no acompaña al tronco: ángulo cabeza-tronco fuera de lo que hay en los extremos
    rel = lambda p: (V.polar(p['cuello'], p['cabeza'])[0] - V.tronco(p) + math.pi) % (2*math.pi) - math.pi
    r0, r1 = rel(S[0]), rel(F); lo, hi = min(r0, r1), max(r0, r1)
    if any(rel(p) < lo - .45 or rel(p) > hi + .45 for p in S): out.append('cabeza se descuelga del tronco')
    return out
n = 0; tipos = {}
for c in V.clips():
    p = cruces(c)
    if p:
        n += 1; print(V.nombre(c), '·', '; '.join(p))
        for x in p: t = x.split(' (')[0]; tipos[t] = tipos.get(t, 0) + 1
print(n, 'de', len(V.clips())); print(tipos)
