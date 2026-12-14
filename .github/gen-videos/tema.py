# Estilo Querencia elegido: cuerpo E (cabeza grande), calma cálida para meditación/yoga/mindfulness y gimnasio claro moderno.
import medita as M
CUERPO_E = dict(cab=1.32, brazo=(15, 15, 12.5, 12, 10), pierna=(25, 25, 18, 17, 12), torso=1.1)   # algo más realista que el E original (cab 1.5)
CALMA = {'': ((250, 244, 234), (222, 204, 186)), 'awa': ((246, 232, 214), (204, 170, 150)), 'kofi': ((234, 240, 230), (186, 198, 180)),
         'hugo': ((240, 236, 228), (200, 190, 174)), 'wei': ((244, 236, 246), (206, 194, 222)), 'freya': ((250, 240, 236), (224, 196, 190))}
GYM = {'': (150, 222, 214), 'awa': (255, 206, 120), 'kofi': (176, 210, 255), 'hugo': (176, 230, 190), 'wei': (255, 255, 255), 'freya': (255, 182, 200)}
def aplicar(tema):
    M.CUERPO.update(CUERPO_E); M._spr.clear()
    if tema == 'gym':
        M.ESTILO.update(deco='moderno', coleta=True, manga=False, cara=True); M.SUELO = (66, 54, 110); M.CALZADO[0] = True
        M.CUERPO['pierna'] = (25, 25, 18, 17, 12)
        for k, t in GYM.items(): M.ROPA[k].update(top=t, leg=(222, 220, 234))
    else:
        M.ESTILO.update(deco='calido', coleta=False, manga=True, cara=True); M.SUELO = (226, 208, 226); M.CALZADO[0] = False
        M.CUERPO['pierna'] = (28, 28, 22, 21, 18)    # pantalón holgado
        for k, (t, l) in CALMA.items(): M.ROPA[k].update(top=t, leg=l)

ZAPATILLAS = {'': (236, 96, 124), 'awa': (34, 168, 156), 'kofi': (242, 146, 44), 'hugo': (210, 62, 62), 'wei': (238, 196, 48), 'freya': (80, 132, 232)}
def persona(key, ojos='abiertos'):
    """Hombros más anchos en los chicos; ojos abiertos en movimiento y cerrados al meditar."""
    M.L['hombro'] = 24 if M.ROPA[key].get('hombre') else 20
    M.ZAP = ZAPATILLAS.get(key, M.ZAP)   # zapatillas de un color distinto para cada profesor/a
    if M.ESTILO.get('ojos') != ojos: M.ESTILO['ojos'] = ojos; M._spr.clear()
