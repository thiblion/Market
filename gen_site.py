#!/usr/bin/env python3
"""Génère une page HTML statique « Suivi marchés » (sans Plan DCA) à partir des CSV.
Usage : python3 gen_site.py <dossier_csv> <dossier_sortie> "<horodatage lisible>"
CSV attendus : watchlist, top_zones, faits_marquants, synthese, agenda, semaine (les absents sont ignorés)."""
import csv, html, os, sys
from datetime import date

src, out, stamp = sys.argv[1], sys.argv[2], sys.argv[3]
def load(n):
    p = os.path.join(src, n + '.csv')
    return list(csv.DictReader(open(p, encoding='utf-8'))) if os.path.exists(p) else []
E = lambda s: html.escape(str(s or ''))

def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None
def fr(x, d):
    s = f"{abs(x):,.{d}f}".replace(',', ' ').replace('.', ',')
    return s
def pct(v, d=1):
    x = num(v)
    if x is None: return '<span class="f">—</span>'
    cls = 'u' if x > 0 else 'd' if x < 0 else 'f'
    sg = '+' if x > 0 else '−' if x < 0 else ''
    return f'<span class="{cls}">{sg}{fr(x, d)}%</span>'
def price(v):
    x = num(v)
    if x is None: return '—'
    a = abs(x)
    if a >= 1e9: return fr(x / 1e9, 0) + ' Md'
    if a >= 1000: return ('−' if x < 0 else '') + fr(x, 0)
    if a >= 10: return ('−' if x < 0 else '') + fr(x, 2)
    if a >= 1: return ('−' if x < 0 else '') + fr(x, 3)
    return ('−' if x < 0 else '') + f"{a:.4g}".replace('.', ',')
def bp(c, p):
    c, p = num(c), num(p)
    if c is None or p is None or p == -100: return '<span class="f">—</span>'
    d = round((c - c / (1 + p / 100)) * 100)
    cls = 'u' if d > 0 else 'd' if d < 0 else 'f'
    return f'<span class="{cls}">{"+" if d > 0 else "−" if d < 0 else ""}{abs(d)}</span>'

wl = {r['ticker']: r for r in load('watchlist')}
syn = load('synthese'); faits = load('faits_marquants'); ag = load('agenda'); sem = load('semaine'); tz = load('top_zones')

parts = []
# --- En bref
chips = ''.join(f'<span class="chip n-{E(r["niveau"])}">{E(r["texte"])}</span>' for r in sorted([r for r in syn if r['type'] == 'pastille'], key=lambda r: int(r['ordre'])))
week = ''
if sem:
    rows = ''.join('<tr><td>' + E(r['indice']) + '</td>' + ''.join(f'<td{" class=w" if f == "semaine" else ""}>{pct(r[f])}</td>' for f in ['lun', 'mar', 'mer', 'jeu', 'ven', 'semaine']) + '</tr>' for r in sem)
    week = f'<table class="wk"><thead><tr><th></th><th>Lun</th><th>Mar</th><th>Mer</th><th>Jeu</th><th>Ven</th><th>Sem.</th></tr></thead><tbody>{rows}</tbody></table>'
pts = ''
for r in sorted([r for r in syn if r['type'] == 'point'], key=lambda r: int(r['ordre'])):
    t = r['texte']; i = t.find(' : ')
    body = f'<b>{E(t[:i])}</b>{E(t[i+3:])}' if 0 < i < 40 else E(t)
    pts += f'<li class="n-{E(r["niveau"])}">{body}</li>'
parts.append(f'<section class="bref"><h2>Le marché en bref</h2><div class="chips">{chips}</div>{week}<ul class="pts">{pts}</ul></section>')

# --- À retenir
MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']
def dcourt(s):
    try: d = date.fromisoformat(s); return f'{d.day} {MOIS[d.month-1]}'
    except ValueError: return ''
fl = ''.join(f'<li class="s-{E(r["sens"])} i-{E(r["importance"])}"><b>{E(r["titre"])}</b><span class="meta"><em>{E(r["categorie"])} · {dcourt(r["date"])}</em> — {E(r["detail"])}</span></li>'
             for r in sorted(faits, key=lambda r: 0 if r['importance'] == 'haute' else 1))
parts.append(f'<section class="card"><h2>À retenir</h2><ul class="faits">{fl}</ul></section>')

# --- Agenda
JOURS = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
today = date.today().isoformat()
agh = ''; last = None
for r in sorted([r for r in ag if r['date'] >= today], key=lambda r: r['date'] + ('00:00' if r['heure']=='matin' else r['heure'].lstrip('~'))):
    if r['date'] != last:
        last = r['date']; d = date.fromisoformat(r['date'])
        agh += f'<div class="day">{JOURS[d.weekday()]} {d.day} {MOIS[d.month-1]}</div>'
    agh += f'<div class="ev"><span class="h">{E(r["heure"])}</span><span class="dot {E(r["importance"])}"></span><span><b>{E(r["titre"])}</b> <span class="crt">{E(r["court"])}</span><br><small>{E(r["enjeu"])}</small></span></div>'
parts.append(f'<section class="card"><h2>Prochains rendez-vous</h2>{agh}<p class="note">Heure de Luxembourg ; point rouge = impact fort.</p></section>')

# --- L'essentiel
GROUPS = [('Actions', [('SP:SPX', 'S&P 500'), ('NASDAQ:NDX', 'Nasdaq 100'), ('NASDAQ:SOX', 'Semi-conducteurs (SOX)'), ('AMEX:URTH', 'MSCI World (ETF, $)'), ('AMEX:AAXJ', 'MSCI Asie hors Japon'), ('AMEX:EEM', 'MSCI Émergents'), ('TVC:SX5E', 'Euro Stoxx 50'), ('TVC:SXXP', 'Stoxx 600'), ('XETR:DAX', 'DAX'), ('EURONEXT:PX1', 'CAC 40'), ('TVC:NI225', 'Nikkei 225'), ('HSI:HSI', 'Hang Seng'), ('KRX:KOSPI', 'Kospi')]),
          ('Crypto', [('BITSTAMP:BTCUSD', 'Bitcoin'), ('BITSTAMP:ETHUSD', 'Ethereum')]),
          ('Taux (variations en pb)', [('TVC:US02Y', 'US 2 ans'), ('TVC:US10Y', 'US 10 ans'), ('TVC:DE10Y', 'Bund 10 ans'), ('TVC:FR10Y', 'OAT 10 ans')]),
          ('Matières premières', [('TVC:GOLD', 'Or'), ('TVC:SILVER', 'Argent'), ('ICEEUR:BRN1!', 'Brent'), ('NYMEX:CL1!', 'WTI'), ('ICEENDEX:TFM1!', 'Gaz TTF')]),
          ('Devises et volatilité', [('FX:EURUSD', 'EUR/USD'), ('FX:EURCHF', 'EUR/CHF'), ('TVC:DXY', 'Dollar (DXY)'), ('CBOE:VIX', 'VIX'), ('EUREX:FVS1!', 'VSTOXX')])]
rows = ''
for g, items in GROUPS:
    rows += f'<tr class="g"><td colspan="6">{E(g)}</td></tr>'
    rate = g.startswith('Taux')
    for t, lab in items:
        r = wl.get(t)
        if not r: continue
        if rate:
            lv = fr(num(r['cours']), 2) + ' %'
            cells = ''.join(f'<td>{bp(r["cours"], r[f])}</td>' for f in ['var_jour_pct', 'perf_1s_pct', 'perf_1m_pct', 'perf_ytd_pct'])
        else:
            lv = price(r['cours'])
            cells = ''.join(f'<td>{pct(r[f])}</td>' for f in ['var_jour_pct', 'perf_1s_pct', 'perf_1m_pct', 'perf_ytd_pct'])
        rows += f'<tr><td>{E(lab)}</td><td class="lv">{lv}</td>{cells}</tr>'
parts.append(f'<section class="card"><h2>L\'essentiel</h2><table class="t"><colgroup><col class="c1"><col class="c2"><col><col><col><col></colgroup><thead><tr><th></th><th>Niveau</th><th>Jour</th><th>Sem.</th><th>1 mois</th><th>YTD</th></tr></thead><tbody>{rows}</tbody></table></section>')

# --- Drawdowns
DD = [('SP:SPX', 'S&P 500'), ('NASDAQ:NDX', 'Nasdaq 100'), ('AMEX:URTH', 'MSCI World'), ('AMEX:AAXJ', 'MSCI Asie ex-Japon'), ('NASDAQ:SOX', 'Semi-conducteurs'), ('TVC:SX5E', 'Euro Stoxx 50'), ('XETR:DAX', 'DAX'), ('EURONEXT:PX1', 'CAC 40'), ('TVC:NI225', 'Nikkei 225'), ('HSI:HSI', 'Hang Seng'), ('TVC:GOLD', 'Or'), ('TVC:SILVER', 'Argent'), ('ICEEUR:BRN1!', 'Brent'), ('BITSTAMP:BTCUSD', 'Bitcoin'), ('BITSTAMP:ETHUSD', 'Ethereum'), ('NASDAQ:NVDA', 'Nvidia')]
dd = []
for t, n in DD:
    r = wl.get(t)
    if not r: continue
    c = num(r['cours']); hy = num(r.get('plus_haut_ytd')); h52 = num(r.get('plus_haut_52s')); ha = num(r.get('plus_haut_historique'))
    ref, star = (hy, '') if hy else (h52, '*')
    if not c or not ref: continue
    v = min(0, (c / ref - 1) * 100); vh = min(0, (c / ha - 1) * 100) if ha else None
    dd.append((v, n, star, vh))
dd.sort()
worst = min([-1] + [x[0] for x in dd])
ddh = ''.join(f'<div class="dd"><span>{E(n)}</span><span class="bar"><i style="width:{max(2, round(v / worst * 100))}%" class="{"deep" if v <= -20 else "mid" if v <= -10 else ""}"></i></span><b>{pct(v)}{s}</b><span class="f">{pct(vh) if vh is not None else "—"}</span></div>' for v, n, s, vh in dd)
parts.append(f'<section class="card"><h2>Drawdowns</h2><div class="dds">{ddh}</div><p class="note">Premier chiffre : recul depuis le plus haut de 2026 ; en gris : depuis le plus haut historique. * = plus haut sur 52 semaines.</p></section>')

# --- Top 35
def topt(z, titre):
    rs = sorted([r for r in tz if r['zone'] == z], key=lambda r: int(r['rang']))
    b = ''.join(f'<tr><td><span class="rk">{E(r["rang"])}</span>{E(r["nom_court"])}</td><td>{pct(r["var_jour_pct"])}</td><td>{pct(r["perf_1m_pct"])}</td><td>{pct(r["perf_ytd_pct"])}</td><td class="f">{fr(num(r["capi_md_usd"]), 0)}</td></tr>' for r in rs)
    return f'<div class="card"><h2>{titre}</h2><table class="t top"><colgroup><col class="c1"><col><col><col><col></colgroup><thead><tr><th>Société</th><th>Jour</th><th>1 mois</th><th>YTD</th><th>Md$</th></tr></thead><tbody>{b}</tbody></table></div>'
parts.append(f'<section class="grid2">{topt("US", "Top 35 États-Unis")}{topt("EUROPE_ASIE", "Top 35 Europe et Asie")}</section>')

CSS = """
*{box-sizing:border-box}body{margin:0;font:15px/1.45 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;background:#f4f6f9;color:#16202c}
main{max-width:1180px;margin:0 auto;padding:16px;display:grid;grid-template-columns:1fr 1fr;gap:14px}
header,.bref,section.grid2{grid-column:1/-1}h1{font:400 26px Georgia,serif;margin:4px 0}header p{margin:0;color:#5b6675;font-size:13px}
h2{font-size:12px;text-transform:uppercase;letter-spacing:.06em;color:#5b6675;margin:0 0 8px}
.card{background:#fff;border:1px solid #dde3ea;border-radius:10px;padding:12px 14px;min-width:0}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.bref{background:linear-gradient(135deg,#0f2742,#173a63);color:#f3f6fa;border-radius:12px;padding:16px}.bref h2{color:#a9b8cc;font:400 22px Georgia,serif;text-transform:none;letter-spacing:0}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0 12px}.chip{padding:6px 12px;border-radius:999px;font-weight:600;font-size:13px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.2)}
.chip.n-bad{border-color:#ff8a80}.chip.n-warn{border-color:#ffd36b}.chip.n-ok{border-color:#7ee2a8}
.pts{list-style:none;margin:12px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:8px}
.pts li{background:rgba(255,255,255,.06);border-left:3px solid #a9b8cc;border-radius:8px;padding:8px 10px;font-size:14px}.pts b{display:block;font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:#a9b8cc}
.pts li.n-bad{border-left-color:#ff8a80}.pts li.n-warn{border-left-color:#ffd36b}.pts li.n-ok{border-left-color:#7ee2a8}
.wk{width:100%;table-layout:fixed;border-collapse:collapse;font-variant-numeric:tabular-nums}.wk th{font-size:11px;color:#a9b8cc;text-align:right;font-weight:600}.wk td{padding:5px 2px;text-align:right;border-top:1px solid rgba(255,255,255,.12);font-weight:600}
.wk th:first-child,.wk td:first-child{text-align:left;width:24%}.wk td.w{border-left:1px solid rgba(255,255,255,.2)}.bref .u{color:#7ee2a8}.bref .d{color:#ff8a80}
.u{color:#0f8a4a}.d{color:#c62f2f}.f{color:#7a8594}
.faits{list-style:none;margin:0;padding:0}.faits li{padding:7px 0 7px 14px;border-bottom:1px solid #eef1f4;position:relative}.faits li:before{content:"";position:absolute;left:0;top:13px;width:8px;height:8px;border-radius:50%;background:#9aa4b0}
.faits li.s-hausse:before{background:#0f8a4a}.faits li.s-baisse:before{background:#c62f2f}.faits li.s-a_venir:before{background:#e0a800}.faits li.i-moyenne b{font-weight:500}.meta{display:block;font-size:12.5px;color:#5b6675}.meta em{font-style:normal;font-weight:600;color:#16202c}
.day{margin:10px 0 2px;font-weight:600;font-size:12px;text-transform:uppercase;color:#5b6675}.ev{display:grid;grid-template-columns:46px 10px 1fr;gap:6px;padding:5px 0;border-bottom:1px solid #eef1f4;font-size:14px}
.ev .h{font-variant-numeric:tabular-nums;font-weight:600}.dot{width:8px;height:8px;border-radius:50%;background:#9aa4b0;margin-top:7px}.dot.haute{background:#c62f2f}.crt{font-size:12px;background:#eef1f4;padding:1px 6px;border-radius:5px}.ev small{color:#5b6675}
.t{width:100%;table-layout:fixed;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:13.5px}.t th{font-size:11px;color:#5b6675;text-align:right;font-weight:600}.t td{padding:4px 3px;text-align:right;border-bottom:1px solid #eef1f4;white-space:nowrap;overflow:hidden}
.t td:first-child,.t th:first-child{text-align:left;white-space:normal}.t col.c1{width:34%}.t col.c2{width:15%}.t .lv{font-weight:600}.t tr.g td{background:#f4f6f9;font-size:11px;text-transform:uppercase;letter-spacing:.05em;color:#5b6675;font-weight:600}
.top col.c1{width:40%}.rk{display:inline-block;width:22px;color:#9aa4b0;font-size:12px}
.dds{display:grid;gap:4px}.dd{display:grid;grid-template-columns:120px 1fr 64px 60px;gap:8px;align-items:center;font-size:13px}.dd b{text-align:right}.dd>span:last-child{text-align:right}
.bar{height:8px;background:#eef1f4;border-radius:4px;display:flex;justify-content:flex-end;overflow:hidden}.bar i{background:#e9a3a3;border-radius:4px}.bar i.mid{background:#d96060}.bar i.deep{background:#c62f2f}
.note{font-size:12px;color:#7a8594;margin:8px 0 0}footer{grid-column:1/-1;font-size:12px;color:#7a8594}
@media(max-width:820px){main,.grid2{grid-template-columns:1fr}.t{font-size:12px}.dd{grid-template-columns:96px 1fr 56px 52px}}
"""
doc = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Suivi marchés</title><style>{CSS}</style></head>
<body><main><header><h1>Suivi marchés</h1><p>Mis à jour le <b>{E(stamp)}</b> (heure de Luxembourg) · données TradingView et presse financière</p></header>
{''.join(parts)}
<footer>Page générée automatiquement. Variations en %, sauf taux (points de base). Les cours US sont intraday si la bourse américaine est ouverte au moment de la mise à jour. Information, pas un conseil en investissement.</footer></main></body></html>"""
os.makedirs(out, exist_ok=True)
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(doc)
open(os.path.join(out, 'robots.txt'), 'w').write('User-agent: *\nDisallow: /\n')
print('ok', len(doc))
