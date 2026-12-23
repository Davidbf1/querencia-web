import numpy as np, mano3d as M
u=M.u
def agarra(m, r=.08, alto=.47, incl=9.):
    """Puño cerrado de verdad alrededor de una barra de radio r (en manos): cada falange gira hasta tocarla, y el pulgar cierra por el otro lado.
    Devuelve (gesto, centro de la barra, dirección de la barra), en ejes (radial, dedos, dorso)."""
    b = lambda n: m.pesos[:, m.i[n]] > .6; g = {f: [0., 0., 0., 0.] for f in '2345'}; g['pulgar'] = [0, 20, 0, 0]; D, O = (0, 1, 0), (0, 0, 1); e = np.sign(np.cross(D, O)[0]) or 1.; v = m.pon(g, D, O); s = 1. if (v[b('finger2-1'), 0].mean() > v[b('finger5-1'), 0].mean()) else -1.
    pal = (np.abs(v[:, 1] - alto) < .06) & (m.pesos[:, [m.i[f'metacarpal{k}'] for k in (1, 2, 3, 4)] + [m.i[f'finger{f}-1'] for f in '2345']].sum(1) > .8); x0 = v[pal, 0].mean(); c = np.array([x0, alto, np.percentile(v[pal, 2], 8) - r * .95]); a = u([np.cos(np.radians(incl)) * s, np.sin(np.radians(incl)), 0])
    def dist(v, w): q = v[w] - c; return np.linalg.norm(q - (q @ a)[:, None] * a, axis=1).min()
    for f in '2345':
        for j, tope in ((1, 90), (2, 112), (3, 75)):
            w = b(f'finger{f}-{j}'); ok = 0.
            for x in np.arange(0, tope + 1, 3.):
                g[f][j] = x
                if dist(m.pon(g, D, O), w) < r * .92: break
                ok = x
            g[f][j] = ok if j == 1 else max(ok, (0, 0, 35, 20)[j])
    # el pulgar: la yema cae por delante de la barra, a la altura del índice, sin atravesar nada
    ws = b('finger1-3') | b('finger1-2'); xi = v[b('finger2-2'), 0].mean(); meta = c + a * ((xi - c[0]) / a[0]) * .55 + np.array([0, -.75, -.66]) * r * 1.35; az = np.random.default_rng(3); mejor = (9e9, None); C0, D0 = np.array([35., 5, 25, 30]), np.array([35., 25, 25, 30])
    for n in range(420):
        x = C0 + D0 * az.uniform(-1, 1, 4) if n < 260 else mejor[1] + D0 * .22 * az.normal(size=4); x = np.clip(x, (-10, -20, -5, -5), (78, 34, 55, 70)); g['pulgar'] = list(x); v = m.pon(g, D, O); de = v[b('finger2-2') | b('finger2-3') | b('finger3-2') | b('finger3-3')][::5]; vt = v[ws][::5]
        co = np.linalg.norm(m.puntas['1'] / m.largo - meta) + 6 * max(0, r * .95 - dist(v, ws)) + 6 * max(0, .014 - np.sqrt(((vt[:, None] - de[None]) ** 2).sum(2)).min()) + .0006 * np.abs(x - (30, 5, 20, 25)).sum()
        if co < mejor[0]: mejor = (co, x)
    g['pulgar'] = [float(t) for t in mejor[1]]; return {k: tuple(x) for k, x in g.items()}, c, a
if __name__=='__main__':
    import cv2; from prueba_vista import vista
    m=M.Mano(1); S=[]
    for r in (.06,.08,.11): g,c,a=agarra(m,r); print(r,{k:tuple(int(t) for t in x) for k,x in g.items()},c.round(3),a.round(2)); S.append((g,c,a,r))
    vista(m,S,'ag.jpg')
