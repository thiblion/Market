#!/usr/bin/env python3
"""Génère une page HTML statique « Suivi marchés » (sans Plan DCA) à partir des CSV.
Usage : python3 gen_site.py <dossier_csv> <dossier_sortie> "<horodatage lisible>"
CSV attendus : watchlist, top_zones, faits_marquants, synthese, agenda, semaine, macro, bc_hist, bc_prev (les absents sont ignorés).
La watchlist sert aux tableaux ; elle n'est pas affichée en liste, et le Plan DCA n'est jamais publié."""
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
parts.append(f'<section class="card wide" id="a-retenir"><h2>À retenir</h2><ul class="faits">{fl}</ul></section>')

# --- Agenda
JOURS = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
today = date.today().isoformat()
agh = ''; last = None
for r in sorted([r for r in ag if r['date'] >= today], key=lambda r: r['date'] + ('00:00' if r['heure']=='matin' else r['heure'].lstrip('~'))):
    if r['date'] != last:
        last = r['date']; d = date.fromisoformat(r['date'])
        agh += f'<div class="day">{JOURS[d.weekday()]} {d.day} {MOIS[d.month-1]}</div>'
    agh += f'<div class="ev"><span class="h">{E(r["heure"])}</span><span class="dot {E(r["importance"])}"></span><span><b>{E(r["titre"])}</b> <span class="crt">{E(r["court"])}</span><br><small>{E(r["enjeu"])}</small></span></div>'
parts.append(f'<section class="card" id="agenda"><h2>Prochains rendez-vous</h2>{agh}<p class="note">Heure de Luxembourg ; point rouge = impact fort.</p></section>')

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
parts.append(f'<section class="card" id="essentiel"><h2>L\'essentiel</h2><table class="t"><colgroup><col class="c1"><col class="c2"><col><col><col><col></colgroup><thead><tr><th></th><th>Niveau</th><th>Jour</th><th>Sem.</th><th>1 mois</th><th>YTD</th></tr></thead><tbody>{rows}</tbody></table></section>')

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
parts.append(f'<section class="card" id="drawdowns"><h2>Drawdowns</h2><div class="dds">{ddh}</div><p class="note">Premier chiffre : recul depuis le plus haut de 2026 ; en gris : depuis le plus haut historique. * = plus haut sur 52 semaines.</p></section>')

# --- Top 35
def topt(z, titre):
    rs = sorted([r for r in tz if r['zone'] == z], key=lambda r: int(r['rang']))
    b = ''.join(f'<tr><td><span class="rk">{E(r["rang"])}</span>{E(r["nom_court"])}</td><td>{pct(r["var_jour_pct"])}</td><td>{pct(r["perf_1m_pct"])}</td><td>{pct(r["perf_ytd_pct"])}</td><td class="f">{fr(num(r["capi_md_usd"]), 0)}</td></tr>' for r in rs)
    return f'<div class="card"><h2>{titre}</h2><table class="t top"><colgroup><col class="c1"><col><col><col><col></colgroup><thead><tr><th>Société</th><th>Jour</th><th>1 mois</th><th>YTD</th><th>Md$</th></tr></thead><tbody>{b}</tbody></table></div>'
parts.append(f'<section class="grid2" id="top35">{topt("US", "Top 35 États-Unis")}{topt("EUROPE_ASIE", "Top 35 Europe et Asie")}</section>')


# ================= Sections ajoutées : volatilité, marchés, macro =================
mac = {r['id']: r for r in load('macro')}; bch = load('bc_hist'); bcp = {r['banque']: r for r in load('bc_prev')}
def nfr(x, d):
    return ('−' if x < 0 else '') + fr(x, d)
def bpv(d):
    if d is None: return '<span class="f">—</span>'
    return f'<span class="f">{"+" if d > 0 else "−" if d < 0 else ""}{abs(d)}</span>'
def pbch(c, p):
    c, p = num(c), num(p)
    if c is None or p is None or p == -100: return None
    return round((c - c / (1 + p / 100)) * 100)

# Volatilité
VOL = [('CBOE:VIX', 'VIX', 'Volatilité attendue des actions US (S&P 500)'), ('EUREX:FVS1!', 'VSTOXX', 'Le « VIX européen » : volatilité attendue de l\'Euro Stoxx 50'), ('TVC:MOVE', 'MOVE', 'Volatilité attendue des taux US (Treasuries)')]
vh = ''
for t, n, d in VOL:
    r = wl.get(t)
    if not r: continue
    vh += f'<div class="vol"><span class="vn">{E(n)}</span><span class="vd">{E(d)}</span><span class="vv">{fr(num(r["cours"]), 1)}</span><span class="vc">{pct(r["var_jour_pct"])} sur la séance</span></div>'
sec_vol = f'<section class="card wide" id="volatilite"><h2>Volatilité</h2><div class="vols">{vh}</div><p class="note">Repères VIX et VSTOXX : sous 15, marché calme ; 15 à 25, nervosité normale ; au-dessus de 30, stress. MOVE : au-dessus de 100, marché obligataire tendu. VSTOXX relevé sur le contrat à terme le plus proche (Eurex).</p></section>'

def table(head, body, cls=''):
    ths = ''.join(f'<th>{E(h)}</th>' for h in head)
    return f'<table class="t mt {cls}"><colgroup><col class="c1">{"<col>" * (len(head) - 1)}</colgroup><thead><tr>{ths}</tr></thead><tbody>{body}</tbody></table>'

# Taux d'État
RATES = [('États-Unis', [('TVC:US01MY', '1 mois'), ('TVC:US01Y', '1 an'), ('TVC:US02Y', '2 ans'), ('TVC:US10Y', '10 ans')]),
         ('Allemagne', [('TVC:DE01MY', '1 mois'), ('TVC:DE01Y', '1 an'), ('TVC:DE02Y', '2 ans'), ('TVC:DE10Y', '10 ans')]),
         ('Europe, 10 ans', [('TVC:FR10Y', 'France'), ('TVC:IT10Y', 'Italie'), ('TVC:ES10Y', 'Espagne'), ('TVC:CH10Y', 'Suisse')]),
         ('Royaume-Uni', [('TVC:GB02Y', '2 ans'), ('TVC:GB10Y', '10 ans')]), ('Japon', [('TVC:JP10Y', '10 ans')])]
b = ''
for g, items in RATES:
    b += f'<tr class="g"><td colspan="5">{E(g)}</td></tr>'
    for t, lab in items:
        r = wl.get(t)
        if not r: continue
        b += f'<tr><td>{E(lab)}</td><td class="lv">{fr(num(r["cours"]), 2)} %</td>' + ''.join(f'<td>{bpv(pbch(r["cours"], r[f]))}</td>' for f in ['var_jour_pct', 'perf_1m_pct', 'perf_ytd_pct']) + '</tr>'
c_rates = f'<div class="card" id="courbe-taux"><h2>Taux d\'État (rendement en %)</h2>{table(["", "Taux", "Jour", "1 mois", "YTD"], b)}<p class="note">Variations en points de base (1 pb = 0,01 %).</p></div>'

# Spreads
def prevv(r, f):
    c, p = num(r['cours']), num(r[f])
    return None if c is None or p is None or p == -100 else c / (1 + p / 100)
SPR = [('Pentes de courbe', [('États-Unis 10 ans − 2 ans', 'TVC:US10Y', 'TVC:US02Y', False), ('États-Unis 10 ans − 3 mois', 'TVC:US10Y', 'TVC:US03MY', False), ('Allemagne 10 ans − 2 ans', 'TVC:DE10Y', 'TVC:DE02Y', False)]),
       ('Spreads souverains 10 ans vs Allemagne', [('France (OAT)', 'TVC:FR10Y', 'TVC:DE10Y', True), ('Italie (BTP)', 'TVC:IT10Y', 'TVC:DE10Y', True), ('Espagne (Bonos)', 'TVC:ES10Y', 'TVC:DE10Y', True), ('États-Unis (Treasury)', 'TVC:US10Y', 'TVC:DE10Y', False)])]
b = ''
for g, items in SPR:
    b += f'<tr class="g"><td colspan="5">{E(g)}</td></tr>'
    for lab, a, z, risk in items:
        ra, rz = wl.get(a), wl.get(z)
        if not ra or not rz: continue
        now = (num(ra['cours']) - num(rz['cours'])) * 100
        cells = ''
        for f in ['var_jour_pct', 'perf_1m_pct', 'perf_ytd_pct']:
            pa, pz = prevv(ra, f), prevv(rz, f)
            if pa is None or pz is None: cells += '<td><span class="f">—</span></td>'; continue
            d = round(now - (pa - pz) * 100)
            cl = ('d' if d > 0 else 'u' if d < 0 else 'f') if risk else 'f'
            cells += f'<td><span class="{cl}">{"+" if d > 0 else "−" if d < 0 else ""}{abs(d)}</span></td>'
        b += f'<tr><td>{E(lab)}</td><td class="lv">{nfr(round(now), 0)}</td>{cells}</tr>'
c_spr = f'<div class="card" id="spreads"><h2>Spreads et pentes de courbe</h2>{table(["", "Écart", "Jour", "1 mois", "YTD"], b)}<p class="note">En points de base. Spreads pays : rouge quand l\'écart avec l\'Allemagne s\'élargit (plus de risque perçu), vert quand il se resserre. Pente négative = courbe inversée.</p></div>'

# Devises et matières premières
VOLS = {'CBOE:VIX', 'TVC:MOVE', 'CBOE:VXN', 'EUREX:FVS1!'}
def mkt(keep):
    out = ''
    for r in wl.values():
        if not keep(r): continue
        neutral = r['categorie'] == 'Devises et volatilité'
        cells = ''.join(f'<td>{pct(r[f]) if not neutral else pct(r[f]).replace(chr(34)+"u"+chr(34), chr(34)+"f"+chr(34)).replace(chr(34)+"d"+chr(34), chr(34)+"f"+chr(34))}</td>' for f in ['var_jour_pct', 'perf_1m_pct', 'perf_ytd_pct'])
        out += f'<tr><td>{E(r["nom"])}</td><td class="lv">{price(r["cours"])}</td>{cells}</tr>'
    return out
c_fx = f'<div class="card" id="devises"><h2>Devises</h2>{table(["", "Cours", "Jour", "1 mois", "YTD"], mkt(lambda r: r["categorie"] == "Devises et volatilité" and r["ticker"] not in VOLS))}</div>'
c_cmd = f'<div class="card" id="matieres-premieres"><h2>Matières premières</h2>{table(["", "Cours", "Jour", "1 mois", "YTD"], mkt(lambda r: r["categorie"] == "Matières premières"))}</div>'
sec_mkt = f'<h2 class="sec" id="marches-cles">Taux, devises, matières premières</h2>{c_rates}{c_spr}{c_fx}{c_cmd}'

# Macro
def fm(v, u):
    x = num(v)
    if x is None: return '—'
    s = f'{x:,.2f}'.rstrip('0').rstrip('.') if abs(x - round(x, 1)) > 1e-9 else f'{x:.1f}'
    return ('−' if x < 0 else '') + s.lstrip('-').replace(',', ' ').replace('.', ',') + (' %' if u == '%' else '')
def mcell(r):
    if not r: return '<td><span class="f">—</span></td>'
    x, p = num(r['valeur']), num(r['precedent'])
    pill = ''
    if x is not None and p is not None and round(x - p, 2) != 0:
        d = round(x - p, 2)
        pill = f' <span class="pill f">{"+" if d > 0 else "−"}{fm(abs(d), "")}</span>'
    return f'<td><b>{fm(r["valeur"], r["unite"])}</b>{pill}</td>'
def mlabel(t, per):
    return f'<td>{E(t)}<small class="per">{E(per)}</small></td>'
MOIS_C = MOIS
def dfr(s, prec):
    try: d = date.fromisoformat(s)
    except ValueError: return E(s)
    return f'{MOIS_C[d.month-1]} {str(d.year)[2:]}' if prec == 'mois' else f'{d.day} {MOIS_C[d.month-1]} {str(d.year)[2:]}'
CB = [('FED', 'Fed (borne haute)'), ('BCE', 'BCE (taux de dépôt)'), ('BOE', 'Banque d\'Angleterre'), ('BOJ', 'Banque du Japon'), ('BNS', 'Banque nationale suisse'), ('PBOC', 'Banque de Chine (LPR 1 an)'), ('BOC', 'Banque du Canada'), ('RBA', 'Banque d\'Australie')]
b = ''
for i, lab in CB:
    r = mac.get(i)
    if not r: continue
    b += f'<tr>{mlabel(lab, r["periode"])}{mcell(r)}<td class="f">{fm(r["precedent"], r["unite"])}</td></tr>'
    extra = ''
    p = bcp.get(i)
    if p:
        vp = num(p['variation_pb']) or 0
        cl = 'd' if vp > 0 else 'u' if vp < 0 else 'f'
        txt = p['prevision'] + (f' {"+" if vp > 0 else "−"}{abs(int(vp))} pb' if vp else '') + (f' → {fm(p["taux_vise"], "%")}' if vp and p['taux_vise'] else '')
        prob = (p['proba_pct'] + ' % · ' if p['proba_pct'] else '') + p['base']
        extra += f'<div class="next"><span class="nl">Prochaine · {dfr(p["date_reunion"], p["precision_date"])}</span> <b class="{cl}">{E(txt)}</b> <span class="np">{E(prob)}</span></div>'
    mv = sorted([m for m in bch if m['banque'] == i], key=lambda m: m['date'], reverse=True)[:5]
    if mv:
        extra += '<div class="hist">' + ''.join(f'<span class="hc {"up" if num(m["variation_pb"]) > 0 else "dn"}"><small>{dfr(m["date"], m["precision_date"])}</small>{"+" if num(m["variation_pb"]) > 0 else "−"}{abs(int(num(m["variation_pb"])))} pb</span>' for m in mv) + '</div>'
    if extra: b += f'<tr class="sub"><td colspan="3">{extra}</td></tr>'
c_cb = f'<div class="card" id="banques-centrales"><h2>Banques centrales</h2>{table(["", "Taux", "Préc."], b, "cb")}<p class="note">Prochaine décision : mouvement attendu et probabilité, selon les prix de marché ou un sondage d\'économistes (indiqué à côté). Puis les 5 derniers mouvements.</p></div>'
MM = [('ESTR', '€STR (jour le jour)'), ('EURIBOR1M', 'Euribor 1 mois'), ('EURIBOR3M', 'Euribor 3 mois'), ('EURIBOR6M', 'Euribor 6 mois'), ('EURIBOR12M', 'Euribor 12 mois'), ('SOFR', 'SOFR (dollar, jour le jour)')]
b = ''.join(f'<tr>{mlabel(lab, mac[i]["periode"])}{mcell(mac[i])}<td class="f">{fm(mac[i]["precedent"], "%")}</td></tr>' for i, lab in MM if i in mac)
c_mm = f'<div class="card" id="taux-monetaires"><h2>Taux monétaires</h2>{table(["", "Taux", "Préc."], b)}</div>'
INF = [('États-Unis', 'US_CPI', 'US_CORE', 'US_CPI_AVG', 'US_CPI_YTD'), ('Zone euro', 'EZ_HICP', 'EZ_CORE', 'EZ_HICP_AVG', 'EZ_HICP_YTD'), ('Allemagne', 'DE_CPI', None, None, None), ('France', 'FR_CPI', None, None, None), ('Royaume-Uni', 'UK_CPI', 'UK_CORE', None, None), ('Japon', 'JP_CPI', None, None, None), ('Suisse', 'CH_CPI', None, None, None), ('Chine', 'CN_CPI', None, None, None)]
b = ''
for t, *ids in INF:
    first = next((mac[i] for i in ids if i and i in mac), None)
    b += '<tr>' + mlabel(t, first['periode'] if first else '') + ''.join(mcell(mac.get(i) if i else None) for i in ids) + '</tr>'
c_inf = f'<div class="card" id="inflation"><h2>Inflation</h2>{table(["", "Sur 1 an", "Sous-jacente", "Moy. 2026", "Depuis janv."], b, "c5")}</div>'
PMI = [('États-Unis (ISM)', 'US_ISM_M', 'US_ISM_S', None), ('États-Unis (S&P Global)', 'US_PMI_M', 'US_PMI_S', 'US_PMI_C'), ('Zone euro', 'EZ_PMI_M', 'EZ_PMI_S', 'EZ_PMI_C'), ('Allemagne', 'DE_PMI_M', 'DE_PMI_S', 'DE_PMI_C'), ('France', 'FR_PMI_M', 'FR_PMI_S', 'FR_PMI_C'), ('Royaume-Uni', 'UK_PMI_M', 'UK_PMI_S', 'UK_PMI_C'), ('Chine (officiel)', 'CN_PMI_M', 'CN_PMI_NM', 'CN_PMI_C')]
b = ''
for z, *ids in PMI:
    cells = ''
    for i in ids:
        r = mac.get(i) if i else None
        if not r: cells += '<td><span class="f">—</span></td>'; continue
        x = num(r['valeur'])
        cells += f'<td><b class="{"u" if x is not None and x >= 50 else "d"}">{fm(r["valeur"], "")}</b>{"<span class=f>*</span>" if "flash" in r["periode"] else ""}</td>'
    b += f'<tr><td>{E(z)}</td>{cells}</tr>'
c_pmi = f'<div class="card" id="pmi"><h2>PMI</h2>{table(["", "Industrie", "Services", "Composite"], b)}<p class="note">Au-dessus de 50, l\'activité progresse ; en dessous, elle recule. * = estimation flash. Aux États-Unis, l\'ISM est l\'enquête de référence ; il n\'a pas de composite.</p></div>'
def dytd(i, good_up):
    r = mac.get(i)
    if not r or not r.get('fin_2025'): return '<td><span class="f">—</span></td>'
    v = round(num(r['valeur']) - num(r['fin_2025']), 2)
    cl = 'f' if v == 0 else ('u' if (v > 0) == good_up else 'd')
    return f'<td><span class="{cl}">{"+" if v > 0 else "−" if v < 0 else ""}{fm(abs(v), "")} pt</span></td>'
b = ''
for t, g, u in [('États-Unis', 'US_GDP', 'US_UR'), ('Zone euro', 'EZ_GDP', 'EZ_UR'), ('Chine', 'CN_GDP', None)]:
    b += '<tr>' + mlabel(t, mac[g]['periode'] if g in mac else '') + mcell(mac.get(g)) + dytd(g, True) + mcell(mac.get(u) if u else None) + (dytd(u, False) if u else '<td><span class="f">—</span></td>') + '</tr>'
c_gdp = f'<div class="card" id="croissance"><h2>Croissance et emploi</h2>{table(["", "PIB 1 an", "Depuis janv.", "Chômage", "Depuis janv."], b, "c5")}</div>'
sec_macro = f'<h2 class="sec" id="macro">Macro</h2>{c_cb}{c_mm}{c_inf}{c_pmi}{c_gdp}' if mac else ''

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
.wide,h2.sec,.nav{grid-column:1/-1}h2.sec{font:400 22px Georgia,serif;text-transform:none;letter-spacing:0;color:#16202c;margin:12px 0 0}
.nav{display:flex;flex-wrap:wrap;gap:6px}.nav a{font-size:12.5px;padding:4px 10px;border:1px solid #dde3ea;border-radius:999px;background:#fff;color:#16202c;text-decoration:none}
.vols{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}.vol{display:flex;flex-direction:column;gap:2px;background:#f4f6f9;border-radius:8px;padding:10px 12px}.vn{font-weight:700}.vd{font-size:12px;color:#5b6675}.vv{font:400 28px Georgia,serif}.vc{font-size:12.5px}
.mt td b{font-weight:600}.per{display:block;font-size:11px;color:#7a8594}.pill{font-size:11px;background:#eef1f4;border-radius:5px;padding:0 5px;margin-left:4px}
.c5 col.c1{width:28%}.cb tr.sub td{white-space:normal;text-align:left;border-bottom:1px solid #dde3ea;padding:2px 3px 8px}.next{font-size:12.5px;margin-bottom:4px}.nl{color:#5b6675}.np{color:#7a8594;font-size:11.5px}
.hist{display:flex;flex-wrap:wrap;gap:4px}.hc{font-size:11.5px;padding:1px 6px;border-radius:5px;font-weight:600}.hc small{font-weight:400;color:#5b6675;margin-right:4px}.hc.up{background:#fde8e8;color:#c62f2f}.hc.dn{background:#e4f4ea;color:#0f8a4a}
@media(max-width:820px){main,.grid2{grid-template-columns:1fr}.t{font-size:12px}.dd{grid-template-columns:96px 1fr 56px 52px}}
"""
doc = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Suivi marchés</title><style>{CSS}</style></head>
<body><main><header><h1>Suivi marchés</h1><p>Mis à jour le <b>{E(stamp)}</b> (heure de Luxembourg) · données TradingView et presse financière</p></header>
{parts[0]}{parts[1]}<nav class="nav"><a href="#volatilite">Volatilité</a><a href="#essentiel">L'essentiel</a><a href="#drawdowns">Drawdowns</a><a href="#agenda">Agenda</a><a href="#top35">Top 35</a><a href="#courbe-taux">Taux</a><a href="#spreads">Spreads</a><a href="#devises">Devises</a><a href="#matieres-premieres">Matières</a><a href="#banques-centrales">Banques centrales</a><a href="#inflation">Inflation</a><a href="#pmi">PMI</a><a href="#croissance">Croissance</a></nav>{sec_vol}{parts[3]}{parts[4]}{parts[2]}{parts[5]}{sec_mkt}{sec_macro}
<footer>Page générée automatiquement. Variations en %, sauf taux (points de base). Les cours US sont intraday si la bourse américaine est ouverte au moment de la mise à jour. Information, pas un conseil en investissement.</footer></main></body></html>"""
os.makedirs(out, exist_ok=True)
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(doc)
open(os.path.join(out, 'robots.txt'), 'w').write('User-agent: *\nDisallow: /\n')
print('ok', len(doc))
