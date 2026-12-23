"""Solo mira cuánto se ha gastado este mes en Modal y si queda saldo gratuito. No genera nada."""
import datetime as d, subprocess
import modal
print('modal', modal.__version__); h = d.datetime.now(d.timezone.utc); ini = h.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
try:
    import modal.billing as b
    f = [x for x in dir(b) if 'report' in x and not x.startswith('_')]; print(f); r = getattr(b, f[0])(start=ini, end=h.replace(minute=0, second=0, microsecond=0), resolution='d'); t = 0
    for x in r:
        c = float(x['cost'] if isinstance(x, dict) else x.cost); t += c; print(x)
    print('TOTAL DEL MES', round(t, 2), 'dólares')
except Exception as e: print('sin informe:', repr(e)[:400])
for c in (['modal', 'billing', '--help'], ['modal', 'profile', 'list'], ['modal', 'app', 'list'], ['modal', 'volume', 'ls', 'querencia-modelos', '/hub']): r = subprocess.run(c, capture_output=True, text=True); print('$', ' '.join(c)); print((r.stdout + r.stderr)[:1800])
