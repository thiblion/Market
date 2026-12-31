#!/usr/bin/env python3
"""Génère une page HTML statique « Suivi marchés » (sans Plan DCA) à partir des CSV.
Usage : python3 gen_site.py <dossier_csv> <dossier_sortie> "<horodatage lisible>"
CSV attendus : watchlist, top_zones, faits_marquants, synthese, agenda, semaine, macro, bc_hist, bc_prev (les absents sont ignorés).
La watchlist sert aux tableaux ; elle n'est pas affichée en liste, et le Plan DCA n'est jamais publié."""
import csv, html, os, sys
from datetime import date

src, out, stamp = sys.argv[1], sys.argv[2], sys.argv[3]
KEEP = ('macro', 'bc_hist', 'bc_prev', 'semaine_plus', 'perf_long', 'bref_semaine', 'analyse', 'news', 'yt_essentiel', 'yt_themes', 'yt_niveaux', 'yt_videos', 'polymarket', 'futures_tendances', 'futures_cours')  # données publiques conservées dans le dépôt (jamais la watchlist ni le Plan DCA)
def load(n):
    p = os.path.join(src, n + '.csv')
    keep = os.path.join(out, 'data', n + '.csv')
    if os.path.exists(p):
        if n in KEEP:
            os.makedirs(os.path.dirname(keep), exist_ok=True)
            open(keep, 'w', encoding='utf-8').write(open(p, encoding='utf-8').read())
        return list(csv.DictReader(open(p, encoding='utf-8')))
    if n in KEEP and os.path.exists(keep):
        return list(csv.DictReader(open(keep, encoding='utf-8')))
    return []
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
    if abs(x) >= 100: d = 0
    if round(x, d) == 0: x = 0.0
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
    return f'<span class="{cls}">{"+" if d > 0 else "−" if d < 0 else ""}{abs(d)} pb</span>'

wl = {r['ticker']: r for r in load('watchlist')}
syn = load('synthese'); faits = load('faits_marquants'); ag = load('agenda'); sem = load('semaine'); tz = load('top_zones')

parts = []
# --- En bref
chips = ''.join(f'<span class="chip n-{E(r["niveau"])}">{E(r["texte"])}</span>' for r in sorted([r for r in syn if r['type'] == 'pastille'], key=lambda r: int(r['ordre'])))
def pbch(c, p):
    c, p = num(c), num(p)
    if c is None or p is None or p == -100: return None
    return round((c - c / (1 + p / 100)) * 100)
week = ''
sp = load('semaine_plus')
_s = {r['indice']: r for r in sem}; _p = {r['indice']: r for r in sp}
fresh = False and sp and (not sem or ('S&P 500' in _s and 'S&P 500' in _p and num(_s['S&P 500'].get('cloture')) is not None and abs(num(_s['S&P 500']['cloture']) - num(_p['S&P 500']['cloture'])) < 0.5))
WMAP = {'S&P 500': 'SP:SPX', 'Nasdaq 100': 'NASDAQ:NDX', 'Euro Stoxx 50': 'TVC:SX5E', 'Nikkei 225': 'TVC:NI225', 'Hang Seng (Chine)': 'HSI:HSI', 'EUR/USD': 'FX:EURUSD', 'Taux US 10 ans (pb)': 'TVC:US10Y', 'Or': 'TVC:GOLD', 'Brent': 'ICEEUR:BRN1!', 'Bitcoin': 'BITSTAMP:BTCUSD'}
def wcell(v, rate, cls=''):
    x = num(v)
    if x is None: return f'<td{cls}><span class="f">—</span></td>'
    if rate:
        d = round(x) if abs(x - round(x)) < 1e-9 else x
        txt = ('+' if x > 0 else '−' if x < 0 else '') + (fr(abs(d), 0) if isinstance(d, int) else fr(abs(d), 1))
        return f'<td{cls}><span class="{"u" if x > 0 else "d" if x < 0 else "f"}">{txt} pb</span></td>'
    return f'<td{cls}>{pct(x, 1)}</td>'
if fresh and False:
    rows = ''
    rate_line = ''
    for r in sp:
        rate = '(pb)' in r['indice']
        if rate:
            w = wl.get('TVC:US10Y')
            if w:
                c = num(w['cours']); fx = lambda d: fr(c - d / 100, 2) + ' %' if d is not None else '—'
                y0 = pbch(w['cours'], w['perf_ytd_pct']); m0 = pbch(w['cours'], w['perf_1m_pct']); s0 = num(r['semaine']); p0 = num(r['sem_prec'])
                rate_line = (f'<p class="rline"><b>Taux US 10 ans</b><span><em>{fr(c, 2)} %</em> aujourd\'hui</span><span><em>{fx(s0)}</em> fin de semaine passée</span>'
                             f'<span><em>{fx((s0 or 0) + (p0 or 0)) if s0 is not None and p0 is not None else "—"}</em> il y a 2 semaines</span><span><em>{fx(m0)}</em> il y a 1 mois</span><span><em>{fx(y0)}</em> au 1er janvier</span></p>')
            continue
        w = wl.get(WMAP.get(r['indice'], ''))
        m1 = w['perf_1m_pct'] if w else None
        yt = w['perf_ytd_pct'] if w else None
        rows += ('<tr><td>' + E(r['indice']) + '</td>' + ''.join(wcell(r[f], False) for f in ['lun', 'mar', 'mer', 'jeu', 'ven'])
                 + wcell(r['semaine'], False, ' class="w"') + wcell(m1, False, ' class="pm"') + wcell(yt, False, ' class="py"') + '</tr>')
    week = ('<div class="wkwrap"><table class="wk wk2"><thead><tr><th></th><th>Lun</th><th>Mar</th><th>Mer</th><th>Jeu</th><th>Ven</th><th class="w">Semaine</th><th class="pm">1 mois</th><th class="py">YTD</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>{rate_line}<p class="bnote">Variation à la clôture de chaque séance, en %. Les cases se remplissent au fil de la semaine et repartent de zéro chaque lundi. « Semaine » : dernière clôture contre celle du vendredi précédent (Bitcoin : sur 7 jours, week-end compris).</p>')
bs = load('bref_semaine')
_bs = next((r for r in bs if r['ticker'] == 'SP:SPX'), None); _ws2 = wl.get('SP:SPX')
_ref = (num(_bs.get('ref_spx')) or num(_bs.get('cloture'))) if _bs else None
bs_ok = bool(_bs and _ws2 and _ref and abs(_ref / num(_ws2['cours']) - 1) < 0.0005)
if bs_ok:
    def bc(v, cls=''):
        x = num(v)
        return f'<td{cls}></td>' if x is None else f'<td{cls}>{pct(x)}</td>'
    rows = ''.join('<tr><td>' + E(r['indice']) + '</td>' + ''.join(bc(r[f]) for f in ['lun', 'mar', 'mer', 'jeu', 'ven', 'sam', 'dim'])
                   + bc(r['semaine'], ' class="w"') + bc(r['perf_1m'], ' class="pm"') + bc(r['perf_ytd']) + '</tr>' for r in bs)
    week = ('<div class="wkwrap"><table class="wk wk3 wk4"><thead><tr><th></th><th>Lun</th><th>Mar</th><th>Mer</th><th>Jeu</th><th>Ven</th><th>Sam</th><th>Dim</th><th class="w">Sem.</th><th class="pm">1 mois</th><th>YTD</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>')
elif sem:
    MAP2 = {'S&P 500': 'SP:SPX', 'Nasdaq 100': 'NASDAQ:NDX'}
    rows = ''
    for r in sem:
        w = wl.get(MAP2.get(r['indice'], ''))
        rows += ('<tr><td>' + E(r['indice']) + '</td>' + ''.join(f'<td>{pct(r[f])}</td>' for f in ['lun', 'mar', 'mer', 'jeu', 'ven'])
                 + f'<td class="w">{pct(r["semaine"])}</td><td class="pm">{pct(w["perf_1m_pct"]) if w else "—"}</td><td>{pct(w["perf_ytd_pct"]) if w else "—"}</td></tr>')
    week = ('<div class="wkwrap"><table class="wk wk3"><thead><tr><th></th><th>Lun</th><th>Mar</th><th>Mer</th><th>Jeu</th><th>Ven</th><th class="w">Sem.</th><th class="pm">1 mois</th><th>YTD</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div><p class="bnote">Variation à la clôture de chaque séance, en %. Les cases se remplissent au fil de la semaine et repartent de zéro chaque lundi.</p>')
pts = ''
for r in sorted([r for r in syn if r['type'] == 'point'], key=lambda r: int(r['ordre'])):
    t = r['texte']; i = t.find(' : ')
    body = f'<b>{E(t[:i])}</b>{E(t[i+3:])}' if 0 < i < 40 else E(t)
    pts += f'<li class="n-{E(r["niveau"])}">{body}</li>'

def _pc(v):
    x = num(v)
    return '—' if x is None else ('+' if x > 0 else '−' if x < 0 else '') + fr(abs(x), 1) + ' %'
# Points chiffrés calculés automatiquement à partir des cours (complètent les points rédigés)
def _p(t, f='var_jour_pct', d=1):
    r = wl.get(t); x = num(r[f]) if r else None
    return '—' if x is None else ('+' if x > 0 else '−' if x < 0 else '') + fr(abs(x), d) + ' %'
def _lv(t, d=2, suf=''):
    r = wl.get(t); x = num(r['cours']) if r else None
    return '—' if x is None else fr(x, d) + suf
def _bp(t, f='var_jour_pct'):
    r = wl.get(t); v = pbch(r['cours'], r[f]) if r else None
    return '—' if v is None else ('+' if v > 0 else '−' if v < 0 else '') + str(abs(v)) + ' pb'
def _sp(a, b):
    ra, rb = wl.get(a), wl.get(b)
    return '—' if not ra or not rb else str(round((num(ra['cours']) - num(rb['cours'])) * 100)) + ' pb'
auto_pts = []
if wl:
    auto_pts.append(('Actions', f"séance : S&P 500 {_p('SP:SPX')}, Nasdaq 100 {_p('NASDAQ:NDX')}, Dow Jones {_p('DJ:DJI')}, Russell 2000 {_p('TVC:RUT')} ; Euro Stoxx 50 {_p('TVC:SX5E')}, DAX {_p('XETR:DAX')}, CAC 40 {_p('EURONEXT:PX1')} ; Nikkei {_p('TVC:NI225')}, Hang Seng {_p('HSI:HSI')}, Kospi {_p('KRX:KOSPI')}."))
    auto_pts.append(('Taux', f"US 2 ans {_lv('TVC:US02Y')} % ({_bp('TVC:US02Y')}), US 10 ans {_lv('TVC:US10Y')} % ({_bp('TVC:US10Y')}), US 30 ans {_lv('TVC:US30Y')} % ; Bund 10 ans {_lv('TVC:DE10Y')} % ({_bp('TVC:DE10Y')}), OAT 10 ans {_lv('TVC:FR10Y')} % ; écart OAT–Bund {_sp('TVC:FR10Y', 'TVC:DE10Y')}, BTP–Bund {_sp('TVC:IT10Y', 'TVC:DE10Y')} ; pente US 10 ans − 2 ans {_sp('TVC:US10Y', 'TVC:US02Y')}."))
    auto_pts.append(('Devises et volatilité', f"EUR/USD {_lv('FX:EURUSD', 4)} ({_p('FX:EURUSD', 'var_jour_pct', 2)}), EUR/CHF {_lv('FX:EURCHF', 4)}, USD/JPY {_lv('FX:USDJPY')}, dollar index {_lv('TVC:DXY')} ; VIX {_lv('CBOE:VIX', 1)} ({_p('CBOE:VIX')}), VSTOXX {_lv('EUREX:FVS1!', 1)}, MOVE {_lv('TVC:MOVE', 1)}."))
    auto_pts.append(('Matières premières et crypto', f"or {_lv('TVC:GOLD', 0)} $ ({_p('TVC:GOLD')}), argent {_lv('TVC:SILVER')} $, cuivre {_lv('COMEX:HG1!')} $ ({_p('COMEX:HG1!')}), Brent {_lv('ICEEUR:BRN1!')} $ ({_p('ICEEUR:BRN1!')}), gaz TTF {_lv('ICEENDEX:TFM1!', 1)} € ; Bitcoin {_lv('BITSTAMP:BTCUSD', 0)} $ ({_p('BITSTAMP:BTCUSD')} sur 24 h, {_p('BITSTAMP:BTCUSD', 'perf_1s_pct')} sur 7 jours), Ethereum {_lv('BITSTAMP:ETHUSD', 0)} $ ({_p('BITSTAMP:ETHUSD', 'perf_1s_pct')} sur 7 jours)."))
    _all = [r for r in tz if num(r['var_jour_pct']) is not None]
    if _all:
        _up = sum(1 for r in _all if num(r['var_jour_pct']) > 0)
        _b = sorted(_all, key=lambda r: num(r['var_jour_pct']), reverse=True)
        f3 = lambda rs: ', '.join(f"{r['nom_court']} {_pc(r['var_jour_pct'])}" for r in rs)
        auto_pts.append(('Géants de la cote', f"{_up} hausses et {len(_all) - _up} baisses parmi les 70 plus grandes capitalisations ; en tête {f3(_b[:3])} ; en queue {f3(_b[-3:][::-1])}."))
for lab, txt in []:  # points chiffrés retirés : redite des tableaux
    pts += f'<li class="n-auto"><b>{E(lab)}</b>{E(txt)}</li>'
# Points clés : les faits « haute » de À retenir, en une ligne chacun (mis à jour chaque soir avec À retenir)
keys = ''.join(f'<li class="k-{E(r["sens"])}"><span class="kd2"></span>{E(r["titre"])}</li>' for r in faits if r.get('importance') == 'haute')
keys_html = f'<ul class="keys">{keys}</ul>' if keys else ''
# Analyse rédigée pour la page GitHub (sans redite des chiffres) ; sinon les points de l'artefact
an = load('analyse'); _ws3 = wl.get('SP:SPX')
if an and _ws3 and num(an[0].get('sp_close')) and abs(num(an[0]['sp_close']) / num(_ws3['cours']) - 1) < 0.0005:
    pts = ''.join(f'<li class="n-an"><b>{E(r["titre"])}</b>{E(r["texte"])}</li>' for r in sorted(an, key=lambda r: int(r['ordre'])))
parts.append(f'<section class="bref" id="en-bref"><h2>Le marché en bref <span class="kick">Ce qu\'il faut savoir aujourd\'hui</span></h2><div class="chips">{chips}</div>{keys_html}{week}@@KPI@@<ul class="pts">{pts}</ul></section>')

# --- À retenir
MOIS = ['janv.', 'févr.', 'mars', 'avr.', 'mai', 'juin', 'juil.', 'août', 'sept.', 'oct.', 'nov.', 'déc.']
def dcourt(s):
    try: d = date.fromisoformat(s); return f'{d.day} {MOIS[d.month-1]}'
    except ValueError: return ''
fl = ''.join(f'<li class="s-{E(r["sens"])} i-{E(r["importance"])}"><div class="fh"><span class="sd"></span><b>{E(r["titre"])}</b><span class="sc">{E(r["categorie"])} · {dcourt(r["date"])}</span></div><p class="meta">{E(r["detail"])}</p></li>'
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
parts.append(f'<section class="card wide" id="agenda"><h2>À surveiller · prochains rendez-vous</h2>{agh}<p class="note">Heure de Luxembourg ; point rouge = impact fort.</p></section>')

# --- L'essentiel
ESS_L = [('Actions États-Unis', [('SP:SPX', 'S&P 500'), ('NASDAQ:NDX', 'Nasdaq 100'), ('DJ:DJI', 'Dow Jones'), ('TVC:RUT', 'Russell 2000'), ('NASDAQ:SOX', 'Semi-conducteurs (SOX)')]),
         ('Actions monde (ETF, $)', [('AMEX:URTH', 'MSCI World'), ('AMEX:EEM', 'MSCI Émergents'), ('AMEX:AAXJ', 'MSCI Asie hors Japon')]),
         ('Actions Europe', [('TVC:SX5E', 'Euro Stoxx 50'), ('TVC:SXXP', 'Stoxx 600'), ('XETR:DAX', 'DAX'), ('EURONEXT:PX1', 'CAC 40'), ('TVC:UKX', 'FTSE 100'), ('SIX:SMI', 'SMI'), ('STOXX:SX7E', 'Banques zone euro')]),
         ('Actions Asie', [('TVC:NI225', 'Nikkei 225'), ('HSI:HSI', 'Hang Seng'), ('SSE:000001', 'Shanghai'), ('KRX:KOSPI', 'Kospi'), ('NSE:NIFTY', 'Nifty 50 (Inde)')]),
         ('Crypto', [('BITSTAMP:BTCUSD', 'Bitcoin'), ('BITSTAMP:ETHUSD', 'Ethereum'), ('BINANCE:SOLUSDT', 'Solana')])]
ESS_R = [('Taux (variations en pb)', [('TVC:US03MY', 'US 3 mois'), ('TVC:US02Y', 'US 2 ans'), ('TVC:US10Y', 'US 10 ans'), ('TVC:US30Y', 'US 30 ans'), ('TVC:DE02Y', 'Bund 2 ans'), ('TVC:DE10Y', 'Bund 10 ans'), ('TVC:FR10Y', 'OAT 10 ans'), ('TVC:IT10Y', 'BTP 10 ans'), ('TVC:GB10Y', 'Gilt 10 ans'), ('TVC:JP10Y', 'Japon 10 ans')]),
         ('Devises', [('FX:EURUSD', 'EUR/USD'), ('FX:EURCHF', 'EUR/CHF'), ('FX:EURGBP', 'EUR/GBP'), ('FX:USDJPY', 'USD/JPY'), ('FX_IDC:USDCNY', 'USD/CNY'), ('TVC:DXY', 'Dollar (DXY)')]),
         ('Volatilité', [('CBOE:VIX', 'VIX'), ('EUREX:FVS1!', 'VSTOXX'), ('TVC:MOVE', 'MOVE (taux US)')]),
         ('Matières premières', [('TVC:GOLD', 'Or'), ('TVC:SILVER', 'Argent'), ('COMEX:HG1!', 'Cuivre'), ('ICEEUR:BRN1!', 'Brent'), ('NYMEX:CL1!', 'WTI'), ('ICEENDEX:TFM1!', 'Gaz TTF (Europe)'), ('NYMEX:NG1!', 'Gaz naturel US')])]
PL = {r['ticker']: r for r in load('perf_long')}
_ps, _ws = PL.get('SP:SPX'), wl.get('SP:SPX')
PL_OK = bool(_ps and _ws and num(_ps['cours']) and abs(num(_ps['cours']) / num(_ws['cours']) - 1) < 0.0005)
def ess_table(groups):
    rows = ''
    for g, items in groups:
        rows += f'<tr class="g"><td>{E(g)}</td><td>Niveau</td><td>Jour</td><td>Sem.</td><td>1 mois</td><td>3 mois</td><td>6 mois</td><td>YTD</td><td>vs haut 1 an</td></tr>'
        rate = g.startswith('Taux')
        for t, lab in items:
            r = wl.get(t)
            if not r: continue
            if rate:
                lv = fr(num(r['cours']), 2) + ' %'
                q = PL.get(t, {}) if PL_OK else {}
                cells = ''.join(f'<td>{bp(r["cours"], v)}</td>' for v in [r['var_jour_pct'], r['perf_1s_pct'], r['perf_1m_pct'], q.get('perf_3m_pct'), q.get('perf_6m_pct'), r['perf_ytd_pct']])
                hi = '<td><span class="f">—</span></td>'
            else:
                lv = fr(num(r['cours']), 4) if t.startswith('FX') and num(r['cours']) < 10 else price(r['cours'])
                q = PL.get(t, {}) if PL_OK else {}
                cells = ''.join(f'<td>{pct(v)}</td>' for v in [r['var_jour_pct'], r['perf_1s_pct'], r['perf_1m_pct'], q.get('perf_3m_pct'), q.get('perf_6m_pct'), r['perf_ytd_pct']])
                c, h = num(r['cours']), num(r.get('plus_haut_52s'))
                hi = f'<td>{pct(min(0, (c / h - 1) * 100))}</td>' if c and h and not g.startswith(('Devises', 'Volatilité')) else '<td><span class="f">—</span></td>'
            rows += f'<tr><td>{E(lab)}</td><td class="lv">{lv}</td>{cells}{hi}</tr>'
    return f'<table class="t ess"><colgroup><col class="c1"><col class="c2"><col><col><col><col><col><col><col></colgroup><tbody>{rows}</tbody></table>'
sec_bis = (f'<section class="card wide" id="essentiel-bis"><h2>L\'essentiel bis</h2><div class="esswrap wkwrap">{ess_table(ESS_L + ESS_R)}</div><p class="note">Taux : niveau en %, variations en points de base. Autres lignes : variations en %. « vs haut 1 an » : écart avec le plus haut des 52 dernières semaines.</p></section>')
# --- L'essentiel en un coup d'œil : mêmes lignes et colonnes que l'artefact
GROUPS = [('Actions', [('SP:SPX', 'S&P 500'), ('NASDAQ:NDX', 'Nasdaq 100'), ('NASDAQ:SOX', 'Semi-conducteurs (SOX)'), ('AMEX:URTH', 'MSCI World (ETF, $)'), ('AMEX:AAXJ', 'MSCI Asie hors Japon'), ('AMEX:EEM', 'MSCI Émergents'), ('TVC:SX5E', 'Euro Stoxx 50'), ('TVC:SXXP', 'Stoxx 600'), ('XETR:DAX', 'DAX'), ('EURONEXT:PX1', 'CAC 40'), ('TVC:NI225', 'Nikkei 225'), ('HSI:HSI', 'Hang Seng'), ('KRX:KOSPI', 'Kospi')]),
          ('Crypto', [('BITSTAMP:BTCUSD', 'Bitcoin'), ('BITSTAMP:ETHUSD', 'Ethereum')]),
          ('Taux (variations en pb)', [('TVC:US02Y', 'US 2 ans'), ('TVC:US10Y', 'US 10 ans'), ('TVC:DE10Y', 'Bund 10 ans'), ('TVC:FR10Y', 'OAT 10 ans')]),
          ('Matières premières', [('TVC:GOLD', 'Or'), ('TVC:SILVER', 'Argent'), ('ICEEUR:BRN1!', 'Brent'), ('NYMEX:CL1!', 'WTI'), ('ICEENDEX:TFM1!', 'Gaz TTF')]),
          ('Devises et volatilité', [('FX:EURUSD', 'EUR/USD'), ('FX:EURCHF', 'EUR/CHF'), ('TVC:DXY', 'Dollar (DXY)'), ('CBOE:VIX', 'VIX'), ('EUREX:FVS1!', 'VSTOXX')])]
erows = ''
for g, items in GROUPS:
    erows += f'<tr class="g"><td>{E(g)}</td><td>Niveau</td><td>Jour</td><td>Sem.</td><td>1 mois</td><td>YTD</td></tr>'
    rate = g.startswith('Taux')
    for t, lab in items:
        r = wl.get(t)
        if not r: continue
        if rate:
            lv = fr(num(r['cours']), 2) + ' %'
            cells = ''.join(f'<td>{bp(r["cours"], r[f])}</td>' for f in ['var_jour_pct', 'perf_1s_pct', 'perf_1m_pct', 'perf_ytd_pct'])
        else:
            lv = fr(num(r['cours']), 4) if t.startswith('FX') else price(r['cours'])
            cells = ''.join(f'<td>{pct(r[f])}</td>' for f in ['var_jour_pct', 'perf_1s_pct', 'perf_1m_pct', 'perf_ytd_pct'])
        erows += f'<tr><td>{E(lab)}</td><td class="lv">{lv}</td>{cells}</tr>'
parts.append(f'<section class="card wide" id="essentiel-eco"><h2>L\'essentiel en un coup d\'œil</h2><div class="esswrap wkwrap"><table class="t ess ess1"><colgroup><col class="c1"><col class="c2"><col><col><col><col></colgroup><tbody>{erows}</tbody></table></div><p class="note">Taux : niveau en %, variations en points de base. Autres lignes : variations en %.</p></section>')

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
parts.append(f'<section class="card wide" id="regle-dca"><h2>Drawdowns</h2><div class="dds">{ddh}</div><p class="note">Premier chiffre : recul depuis le plus haut de 2026 ; en gris : depuis le plus haut historique. * = plus haut sur 52 semaines.</p></section>')

# --- Top 35
def heat(v, scale):
    x = num(v)
    if x is None: return ''
    a = min(1, abs(x) / scale) * 0.55
    col = '63,185,80' if x > 0 else '248,81,73'
    return ''
def dd(v):
    x = num(v)
    if x is None: return '<span class="f">—</span>'
    if x > -0.05: return '<span class="f">0 %</span>'
    return f'<span class="{"d" if x <= -20 else "f"}">−{fr(abs(x), 0)} %</span>'
def topt(z, titre):
    rs = sorted([r for r in tz if r['zone'] == z], key=lambda r: int(r['rang']))
    b = ''.join(f'<tr><td><span class="rk">{E(r["rang"])}</span>{E(r["nom_court"])}</td><td class="hc2"{heat(r["var_jour_pct"], 5)}>{pct(r["var_jour_pct"])}</td><td class="hc2"{heat(r["perf_1m_pct"], 20)}>{pct(r["perf_1m_pct"])}</td><td class="hc2"{heat(r["perf_ytd_pct"], 60)}>{pct(r["perf_ytd_pct"], 0)}</td><td class="f">{fr(num(r["capi_md_usd"]), 0)}</td></tr>' for r in rs)
    return f'<div class="card"><h2>{titre}</h2><table class="t top"><colgroup><col class="c1"><col><col><col><col></colgroup><thead><tr><th>Société</th><th>Jour</th><th>1 mois</th><th>YTD</th><th>Md$</th></tr></thead><tbody>{b}</tbody></table></div>'
def topdd(z, titre):
    rs = sorted([r for r in tz if r['zone'] == z and num(r.get('dd_ytd_pct')) is not None], key=lambda r: num(r['dd_ytd_pct']))
    if not rs: return ''
    b = ''.join(f'<tr><td>{E(r["nom_court"])}</td><td class="lv">{dd(r["dd_ytd_pct"])}</td><td>{dd(r["dd_ath_pct"])}</td></tr>' for r in rs)
    return f'<div class="card"><h2>{titre}</h2><table class="t top"><colgroup><col class="c1"><col><col></colgroup><thead><tr><th>Société</th><th>Recul 2026</th><th>Recul record</th></tr></thead><tbody>{b}</tbody></table></div>'
parts.append(f'<section class="grid2" id="top25">{topt("US", "États-Unis")}{topt("EUROPE_ASIE", "Europe et Asie")}</section>')
_dd = topdd("US", "Drawdowns · États-Unis") + topdd("EUROPE_ASIE", "Drawdowns · Europe et Asie")
if _dd: parts[-1] += f'<section class="grid2" id="top-drawdowns">{_dd}</section>'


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
    vh += f'<div class="vol"><span class="vn">{E(n)}</span><span class="vv">{fr(num(r["cours"]), 1)}</span><span class="vc">{pct(r["var_jour_pct"])} sur la séance</span></div>'
sec_vol = f'<section class="card wide" id="volatilite"><h2>Volatilité</h2><div class="vols">{vh}</div></section>'
# Sentiment (Fear & Greed CNN, liquidités des gérants BofA, Fear & Greed crypto), lu dans macro.csv
_macs = {r['id']: r for r in load('macro')}
SENT = [('FG_CNN', 'Fear & Greed', 'Humeur du marché actions US (CNN, 0 à 100)'), ('FMS_CASH', 'Liquidités des gérants', 'Part de cash des fonds (enquête mensuelle BofA)'), ('FG_CRYPTO', 'Fear & Greed crypto', 'Humeur du marché crypto (alternative.me, 0 à 100)')]
sh = ''
for i, n, dsc in SENT:
    r = _macs.get(i)
    if not r or num(r.get('valeur')) is None: continue
    u = ' %' if r.get('unite') == '%' else ''
    pv = num(r.get('precedent'))
    prev = f' · précédent {fr(pv, 1).rstrip("0").rstrip(",")}{u}' if pv is not None else ''
    sh += f'<div class="vol"><span class="vn">{E(n)}</span><span class="vc">{E(dsc)}</span><span class="vv">{fr(num(r["valeur"]), 1).rstrip("0").rstrip(",")}{u}</span><span class="vc">{E(r.get("periode"))}{prev}</span></div>'
sec_sent = (f'<section class="card wide" id="sentiment"><h2>Sentiment</h2><div class="vols">{sh}</div>'
            '<p class="note">Repères Fear &amp; Greed : sous 25, peur extrême (signal contrarien d\'achat) ; au-dessus de 75, euphorie. Liquidités des gérants : sous 4 %, signal contrarien de vente ; au-dessus de 5 %, d\'achat. Le Fear &amp; Greed CNN inclut le VIX parmi ses 7 composantes.</p></section>') if sh else ''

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

# Futures : voir sec_fut (avant Polymarket)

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


# ================= Nouveaux blocs : tuiles clés et baromètre =================
KPI = [('SP:SPX', 'S&P 500', 'eq'), ('NASDAQ:NDX', 'Nasdaq 100', 'eq'), ('AMEX:URTH', 'MSCI World ($)', 'eq'), ('TVC:SX5E', 'Euro Stoxx 50', 'eq'), ('TVC:NI225', 'Nikkei 225', 'eq'), ('AMEX:ITB', 'Immobilier US (ITB)', 'eq'),
       ('TVC:US10Y', 'Taux US 10 ans', 'rt'), ('TVC:DE10Y', 'Bund 10 ans', 'rt'), ('FX:EURUSD', 'EUR/USD', 'fx'), ('TVC:GOLD', 'Or', 'cm'), ('ICEEUR:BRN1!', 'Brent', 'cm'), ('BITSTAMP:BTCUSD', 'Bitcoin', 'cr')]
tiles = ''
for t, n, k in KPI:
    r = wl.get(t)
    if not r: continue
    if k == 'rt':
        lv = fr(num(r['cours']), 2) + ' %'
        d = pbch(r['cours'], r['var_jour_pct']); y = pbch(r['cours'], r['perf_ytd_pct']); m = pbch(r['cours'], r['perf_1m_pct'])
        sg = lambda v: '—' if v is None else ('+' if v > 0 else '−' if v < 0 else '') + str(abs(v)) + ' pb'
        dd = f'<span class="kd f">{sg(d)}</span>'; sub = f'1 mois {sg(m)} · YTD {sg(y)}'
        cls = 'k-flat'
    else:
        lv = price(r['cours']) if k != 'fx' else fr(num(r['cours']), 4)
        dv = num(r['var_jour_pct']) or 0
        dd = f'<span class="kd">{pct(r["var_jour_pct"], 2)}</span>'
        sub = f'1 mois {pct(r["perf_1m_pct"])} · YTD {pct(r["perf_ytd_pct"])}'
        cls = 'k-up' if dv > 0 else 'k-down' if dv < 0 else 'k-flat'
        if k == 'fx': cls = 'k-flat'
    ddb = ''
    c, hy = num(r['cours']), num(r.get('plus_haut_ytd')) or num(r.get('plus_haut_52s'))
    if k not in ('rt', 'fx') and c and hy:
        v = min(0, (c / hy - 1) * 100)
        ddb = f'<span class="kb"><i style="width:{min(100, abs(v) * 2):.0f}%"></i></span><span class="kbl">{fr(v, 1).join(["−", ""]) if v < 0 else "0"} % sous le plus haut 2026</span>'
    tiles += f'<div class="kpi {cls} kk-{k}"><span class="kn">{E(n)}</span><span class="kv">{lv}</span>{dd}<span class="ks">{sub}</span>{ddb}</div>'
sec_kpi = f'<div class="kpis" id="grands-mouvements">{tiles}</div>'

# Baromètre des 70 plus grandes capitalisations (top 35 US + top 35 Europe/Asie)
allz = [r for r in tz if num(r['var_jour_pct']) is not None]
up = sum(1 for r in allz if num(r['var_jour_pct']) > 0); dn = sum(1 for r in allz if num(r['var_jour_pct']) < 0)
def zstat(z):
    rs = [r for r in tz if r['zone'] == z]
    if not rs: return ''
    capi = sum(num(r['capi_md_usd']) or 0 for r in rs)
    w = lambda f: sum((num(r[f]) or 0) * (num(r['capi_md_usd']) or 0) for r in rs) / capi if capi else 0
    u = sum(1 for r in rs if (num(r['var_jour_pct']) or 0) > 0)
    return f'<div class="zs"><span class="zn">{"États-Unis" if z == "US" else "Europe + Asie"}</span><span class="zv">{pct(w("var_jour_pct"), 2)}</span><span class="zl">moyenne pondérée du jour</span><span class="zl">{u} en hausse sur {len(rs)} · 1 mois {pct(w("perf_1m_pct"))} · YTD {pct(w("perf_ytd_pct"))}</span></div>'
def movers(key, rev, n=5):
    rs = sorted(allz, key=lambda r: num(r[key]) or 0, reverse=rev)[:n]
    return ''.join(f'<li><span>{E(r["nom_court"])}<small>{"US" if r["zone"] == "US" else E(r["pays"])}</small></span>{pct(r[key])}</li>' for r in rs)
brk = f'<div class="breadth"><i style="width:{up / max(1, up + dn) * 100:.0f}%"></i></div><p class="note">{up} hausses, {dn} baisses parmi les 70 plus grandes capitalisations.</p>' if allz else ''
sec_baro = (f'<section class="card wide" id="barometre"><h2>Baromètre des géants</h2><div class="baro"><div>{zstat("US")}{zstat("EUROPE_ASIE")}{brk}</div>'
            f'<div><h3>Jour · plus fortes hausses</h3><ol class="mv">{movers("var_jour_pct", True)}</ol><h3>Jour · plus fortes baisses</h3><ol class="mv">{movers("var_jour_pct", False)}</ol></div>'
            f'<div><h3>Depuis janvier · en tête</h3><ol class="mv">{movers("perf_ytd_pct", True)}</ol><h3>Depuis janvier · en queue</h3><ol class="mv">{movers("perf_ytd_pct", False)}</ol></div></div>'
            f'<p class="note">Calculé sur le top 35 États-Unis et le top 35 Europe + Asie ; moyennes pondérées par la capitalisation.</p></section>') if allz else ''

def leadv(t, f='var_jour_pct'):
    r = wl.get(t)
    return pct(r[f], 2) if r else '—'
r10 = wl.get('TVC:US10Y')
lead = (f'Dernière séance : S&P 500 <b>{leadv("SP:SPX")}</b>, Nasdaq 100 <b>{leadv("NASDAQ:NDX")}</b>, MSCI World <b>{leadv("AMEX:URTH")}</b>, Euro Stoxx 50 <b>{leadv("TVC:SX5E")}</b>, '
        f'Bitcoin <b>{leadv("BITSTAMP:BTCUSD")}</b>, once d\'or <b>{leadv("TVC:GOLD")}</b>, immobilier US (ITB) <b>{leadv("AMEX:ITB")}</b>. Taux US 10 ans <b>{fr(num(r10["cours"]), 2) + " %" if r10 else "—"}</b>.')

# ================= Marché en bref : principales valeurs =================
BREF_L = ('Actions', [('AMEX:URTH', 'MSCI World'), ('SP:SPX', 'S&P 500'), ('NASDAQ:NDX', 'Nasdaq 100'), ('TVC:SX5E', 'Euro Stoxx 50'), ('XETR:DAX', 'DAX'), ('EURONEXT:PX1', 'CAC 40'), ('TVC:NI225', 'Nikkei 225'), ('AMEX:AAXJ', 'Asie hors Japon'), ('AMEX:ITB', 'Immobilier US (ITB)')])
BREF_R = ('Taux, devises, matières, crypto', [('TVC:US10Y', 'Taux US 10 ans'), ('TVC:DE10Y', 'Bund 10 ans'), ('FX:EURUSD', 'EUR/USD'), ('TVC:DXY', 'Dollar (DXY)'), ('TVC:GOLD', 'Or'), ('ICEEUR:BRN1!', 'Brent'), ('BITSTAMP:BTCUSD', 'Bitcoin'), ('CBOE:VIX', 'VIX')])
def bref_tab(title, items):
    b = ''
    for t, lab in items:
        r = wl.get(t)
        if not r: continue
        if t.startswith('TVC:US') or t.startswith('TVC:DE'):
            lv = fr(num(r['cours']), 2) + ' %'
            cells = ''.join(f'<td>{bpv(pbch(r["cours"], r[f]))}</td>' for f in ['var_jour_pct', 'perf_1s_pct', 'perf_ytd_pct'])
        else:
            lv = fr(num(r['cours']), 4) if t.startswith('FX:') else price(r['cours'])
            cells = ''.join(f'<td>{pct(r[f])}</td>' for f in ['var_jour_pct', 'perf_1s_pct', 'perf_ytd_pct'])
        b += f'<tr><td>{E(lab)}</td><td class="lv">{lv}</td>{cells}</tr>'
    return f'<table class="bt"><thead><tr><th>{E(title)}</th><th>Niveau</th><th>Jour</th><th>Sem.</th><th>YTD</th></tr></thead><tbody>{b}</tbody></table>'
sec_bref_mkt = f'<div class="bmk">{bref_tab(*BREF_L)}{bref_tab(*BREF_R)}</div><p class="bnote">Taux : niveau en %, variations en points de base. Autres lignes : variations en %. Détail complet plus bas, dans « L\'essentiel en un coup d\'œil ».</p>'

# ================= News (Zonebourse, ING Think, Les Echos, L'Echo) et chaînes YouTube suivies =================
NEWS = load('news')
def _lnk(u):
    return u if str(u).startswith(('https://', 'http://')) else ''
nh = ''
for r in NEWS:
    links = [u for u in str(r.get('liens', '')).split() if _lnk(u)]
    names = [x.strip() for x in str(r.get('sources', '')).split(';') if x.strip()]
    nsrc = ' '.join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(names[k] if k < len(names) else (names[-1] if names else "Source"))} ↗</a>' for k, u in enumerate(links))
    nh += f'<li><span class="ns">{E(r["theme"])} · {dcourt(r["date"])}</span><b>{E(r["titre"])}</b><p>{E(r["texte"])}</p><span class="nsrc">{nsrc}</span></li>'
nh = f'<ul class="nl ngrid">{nh}</ul>'
YE, YTH, YN = load('yt_essentiel'), load('yt_themes'), load('yt_niveaux')
yh = ''
if YTH:
    trs = ''.join(f'<tr><td><b>{E(r["theme"])}</b><span class="yv">{E(r["verdict"])}</span></td><td class="yc">{E(r["consensus"])}</td></tr>' for r in YTH)
    yh += f'<h3>Le consensus des chaînes, thème par thème</h3><table class="yt"><tbody>{trs}</tbody></table>'
if YN:
    trs = ''.join(f'<tr><td>{E(r["actif"])}</td><td class="lv">{E(r["niveau"])}</td><td>{E(r["lecture"])}</td><td class="f">{E(r["chaines"])}</td></tr>' for r in YN)
    yh += f'<h3>Niveaux de prix cités</h3><div class="wkwrap"><table class="t yn"><colgroup><col style="width:16%"><col style="width:20%"><col><col style="width:20%"></colgroup><tbody>{trs}</tbody></table></div>'
if YE:
    yh += '<h3>À retenir des dernières vidéos</h3><ul class="ye">' + ''.join(f'<li>{E(r["point"])}</li>' for r in sorted(YE, key=lambda r: int(r['ordre']))) + '</ul>'
# Analyse des vidéos YouTube des 14 derniers jours (dataset videos de l'artefact « Suivi YT »)
import re as _re2
from datetime import timedelta as _td
YV = load('yt_videos')
_lim = (date.today() - _td(days=14)).isoformat()
_prio = ['Hasheur', 'Swissquote FR', 'Interactiv Trading', 'Cryptoast Academy', 'Cédric Froment', 'FinTales', 'Grand Angle', 'Grand Angle Bitcoin', 'Alessio Rastani', 'Benjamin Cowen']
_yv = [r for r in YV if str(r.get('publie', '')) >= _lim]
_ok = [r for r in _yv if r.get('statut') != 'Sans transcription']
_sans = [r for r in _yv if r.get('statut') == 'Sans transcription']
_ok.sort(key=lambda r: r['publie'], reverse=True)
_ok.sort(key=lambda r: _prio.index(r['chaine']) if r['chaine'] in _prio else len(_prio))
def _ytxt(t):
    t = E(t)
    return _re2.sub(r'(Thèse|Arguments et chiffres|Niveaux et scénarios|Ce qui invaliderait|Positionnement de l\'auteur|Positionnement de l&#x27;auteur) :', r'<br><b>\1 :</b>', t).removeprefix('<br>')
yvh = ''
if _ok:
    from collections import Counter as _C
    tons = _C(r.get('ton') or '—' for r in _ok)
    yvh += '<p class="yvs">' + f'{len(_ok)} vidéos analysées depuis le {dcourt(_lim)} · ' + ' · '.join(f'{E(k)} {v}' for k, v in tons.most_common()) + '</p>'
    cur = None
    for r in _ok:
        grp = r['chaine'] if r['chaine'] in _prio else 'Autres chaînes'
        if grp != cur:
            cur = grp; yvh += f'<h4 class="yvg">{E(grp)}</h4>'
        al = f'<span class="yva">⚠ {E(r["alerte"])}</span>' if r.get('alerte') else ''
        meta = f'{E(r["chaine"])} · {dcourt(r["publie"][:10])} · {E(r.get("theme"))} · {E(r.get("ton"))}'
        yvh += (f'<details class="yvd"><summary><span class="yvm">{meta}</span><b>{E(r["titre"])}</b></summary>'
                f'<div class="yvb">{_ytxt(r.get("resume"))}{al}<a href="{E(r.get("url"))}" target="_blank" rel="noopener">Voir la vidéo ↗</a></div></details>')
    if _sans:
        yvh += '<p class="yvs">Sans transcription : ' + ' ; '.join(f'{E(r["chaine"])} – {E(r["titre"])}' for r in _sans) + '</p>'
sec_ytv = f'<section class="card wide" id="yt-videos"><h2>Analyse des vidéos des deux dernières semaines</h2>{yvh}</section>' if yvh else ''
sec_news = (f'<h2 class="sec" id="news">News</h2><section class="card wide" id="news-presse"><h2>L\'essentiel de l\'actualité</h2>{nh}</section>' if NEWS else '') + \
           ''

sec_yt = ((f'<section class="card wide" id="news-yt"><h2>Ce que disent les chaînes YouTube suivies</h2>{yh}</section>' if yh else '') + sec_ytv)
sec_yt = f'<h2 class="sec" id="youtube">Chaînes YouTube</h2>{sec_yt}' if sec_yt else ''
LIVE = '<section class="card wide" id="fut-live"><h2>Cours des futures en direct</h2><div class="tradingview-widget-container"><div class="tradingview-widget-container__widget"></div><script type="text/javascript" src="https://s3.tradingview.com/external-embedding/embed-widget-market-quotes.js" async>{"width": "100%", "height": 620, "symbolsGroups": [{"name": "Actions", "symbols": [{"name": "CME_MINI:ES1!", "displayName": "S&P 500"}, {"name": "CME_MINI:NQ1!", "displayName": "Nasdaq 100"}, {"name": "CBOT_MINI:YM1!", "displayName": "Dow Jones"}, {"name": "CME_MINI:RTY1!", "displayName": "Russell 2000"}, {"name": "EUREX:FESX1!", "displayName": "Euro Stoxx 50"}, {"name": "EUREX:FDAX1!", "displayName": "DAX"}, {"name": "EURONEXT:FCE1!", "displayName": "CAC 40"}, {"name": "OSE:NK2251!", "displayName": "Nikkei 225"}, {"name": "HKEX:HSI1!", "displayName": "Hang Seng"}]}, {"name": "Taux", "symbols": [{"name": "CBOT:ZN1!", "displayName": "T-Note 10 ans"}, {"name": "EUREX:FGBL1!", "displayName": "Bund 10 ans"}]}, {"name": "Matières premières", "symbols": [{"name": "ICEEUR:BRN1!", "displayName": "Brent"}, {"name": "NYMEX:CL1!", "displayName": "WTI"}, {"name": "COMEX:GC1!", "displayName": "Or"}]}, {"name": "Autres", "symbols": [{"name": "CBOE:VX1!", "displayName": "VIX"}, {"name": "CME:6E1!", "displayName": "Euro / dollar"}]}], "showSymbolLogo": false, "isTransparent": true, "colorTheme": "dark", "locale": "fr", "backgroundColor": "rgba(0,0,0,0)"}</script></div></section>'
FT = load('futures_tendances')
sec_fut = ''
if FT:
    trs = ''.join(f'<tr><td class="f">{E(r["theme"])}</td><td>{E(r["question"])}</td><td class="lv">{E(r["anticipation"])}</td><td class="f">{E(r["detail"])}</td><td class="f">{E(r["lecture"])}</td></tr>' for r in FT)
    sec_fut = f'<h2 class="sec" id="futures">Futures</h2>'+LIVE+f'<section class="card wide" id="fut"><h2>Ce qu\'anticipent les marchés à terme</h2><div class="wkwrap"><table class="t pm ft"><colgroup><col style="width:9%"><col style="width:22%"><col style="width:14%"><col><col style="width:24%"></colgroup><thead><tr><th>Thème</th><th>Question</th><th>Anticipation</th><th>Détail des contrats</th><th>Lecture</th></tr></thead><tbody>{trs}</tbody></table></div></section>'

PM = load('polymarket')
sec_pm = ''
if PM:
    trs = ''.join(f'<tr><td class="f">{E(r["theme"])}</td><td>' + (f'<a href="{E(r["url"])}" target="_blank" rel="noopener">{E(r["question"])}</a>' if str(r.get('url','')).startswith('https://polymarket.com/') else E(r['question'])) + f'</td><td class="lv">{E(r["probabilite"])}</td><td class="f">{E(r["detail"])}</td><td class="f r">{E(r["volume"])}</td></tr>' for r in PM)
    sec_pm = f'<h2 class="sec" id="polymarket">Polymarket</h2><section class="card wide" id="pm"><h2>Ce que parient les marchés</h2><div class="wkwrap"><table class="t pm"><colgroup><col style="width:11%"><col style="width:30%"><col style="width:17%"><col><col style="width:8%"></colgroup><thead><tr><th>Thème</th><th>Question</th><th>Probabilité</th><th>Autres issues</th><th class="r">Volume</th></tr></thead><tbody>{trs}</tbody></table></div></section>'

CSS = """
:root{--bg:#0b0b0c;--card:#121214;--card2:#18181b;--line:#26262a;--line2:#323238;--tx:#ececee;--mut:#9a9aa2;--dim:#66666e;--up:#4cc26a;--dn:#ef5b52;--blue:#5b9dff}
*{box-sizing:border-box}html{background:var(--bg)}body{margin:0;font:14.5px/1.55 -apple-system,"SF Pro Text","Segoe UI",Roboto,Helvetica,Arial,sans-serif;background:var(--bg);color:var(--tx);-webkit-font-smoothing:antialiased}
main{max-width:1200px;margin:0 auto;padding:28px 20px 48px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.wide,header,.bref,.grid2,h2.sec,.nav,footer,.note.wide{grid-column:1/-1}
header{display:flex;flex-direction:column;gap:6px;padding-bottom:14px;border-bottom:1px solid var(--line)}.lead{font-size:14px!important;color:var(--mut)!important;line-height:1.6}.lead b{font-weight:500}.kick{text-transform:none;letter-spacing:0;color:var(--dim);font-size:12px;margin-left:8px}
h1{font:300 30px/1.1 Georgia,"Times New Roman",serif;letter-spacing:-.01em;margin:0}h1 span{color:inherit}header p{margin:0;color:var(--mut);font-size:12.5px}header b{color:var(--tx);font-weight:500}
h2{font-size:11px;text-transform:uppercase;letter-spacing:.12em;color:var(--mut);margin:0 0 12px;font-weight:500}
h3{font-size:10.5px;text-transform:uppercase;letter-spacing:.1em;color:var(--dim);margin:12px 0 4px;font-weight:500}
h2.sec{font:300 22px/1.2 Georgia,"Times New Roman",serif;text-transform:none;letter-spacing:0;color:var(--tx);margin:22px 0 0;padding-top:16px;border-top:1px solid var(--line)}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;min-width:0}
.grid2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.u{color:var(--up)}.d{color:var(--dn)}.f{color:var(--mut)}
.nav{display:flex;flex-wrap:wrap;gap:4px 16px;position:sticky;top:0;z-index:5;background:rgba(11,11,12,.94);backdrop-filter:blur(6px);padding:10px 0;border-bottom:1px solid var(--line)}
.nav a{font-size:12.5px;color:var(--mut);text-decoration:none}.nav a:hover{color:var(--tx)}
/* En bref : le seul encadré bleu */
.bref{background:var(--card);border:1px solid rgba(91,157,255,.45);border-radius:10px;padding:18px 20px}
.bref h2{color:var(--blue)}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px}.chip{padding:5px 12px;border-radius:999px;font-size:13px;font-weight:500;border:1px solid var(--line2);color:var(--tx)}
.chip.n-bad,.chip.n-warn{border-color:rgba(91,157,255,.55)}
.wk{width:100%;table-layout:fixed;border-collapse:collapse;font-variant-numeric:tabular-nums}.wk th{font-size:10.5px;color:var(--dim);text-align:right;font-weight:500;padding:6px 4px;text-transform:uppercase;letter-spacing:.08em}
.wk td{padding:7px 4px;text-align:right;border-top:1px solid var(--line);font-weight:500}.wk th:first-child,.wk td:first-child{text-align:left;width:24%}.wk td.w{border-left:1px solid var(--line)}
.pts{list-style:none;margin:16px 0 0;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:4px 28px}
.pts li{padding:8px 0;border-top:1px solid var(--line);font-size:13.5px;color:#cfcfd4}
.pts b{display:block;font-size:10.5px;text-transform:uppercase;letter-spacing:.1em;color:var(--tx);font-weight:500;margin-bottom:2px}
/* Tuiles */
.kpis{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:1px;background:var(--line);border:1px solid var(--line);border-radius:8px;overflow:hidden;margin-top:16px}
.kpi{background:var(--card);padding:12px 14px;display:flex;flex-direction:column;gap:1px;min-width:0}
.kn{font-size:11.5px;color:var(--mut);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.kv{font:300 22px/1.25 Georgia,"Times New Roman",serif;font-variant-numeric:tabular-nums}
.kd{font-size:13.5px;font-weight:500;font-variant-numeric:tabular-nums}.ks{font-size:11.5px;color:var(--dim);font-variant-numeric:tabular-nums}
.kb{display:block;height:2px;background:var(--line2);margin-top:8px;overflow:hidden}.kb i{display:block;height:100%;background:var(--mut)}.kbl{font-size:10.5px;color:var(--dim);margin-top:3px}
/* Baromètre */
.baro{display:grid;grid-template-columns:1.1fr 1fr 1fr;gap:24px}.zs{display:flex;flex-direction:column;padding:4px 0 10px;border-bottom:1px solid var(--line);margin-bottom:10px}
.zn{font-size:10.5px;color:var(--mut);text-transform:uppercase;letter-spacing:.1em}.zv{font:300 26px/1.25 Georgia,"Times New Roman",serif;font-variant-numeric:tabular-nums}.zl{font-size:12px;color:var(--dim)}
.breadth{height:3px;background:var(--dn);overflow:hidden;margin-top:6px;opacity:.8}.breadth i{display:block;height:100%;background:var(--up)}
.mv{list-style:none;margin:0;padding:0}.mv li{display:flex;justify-content:space-between;gap:8px;padding:5px 0;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums;font-size:13.5px}
.mv small{color:var(--dim);margin-left:6px;font-size:11px}.mv li span:last-child{font-weight:500}
/* À retenir */
.faits{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 28px}
.faits li{border-top:1px solid var(--line)}.faits summary{list-style:none;cursor:pointer;padding:9px 0;display:grid;grid-template-columns:8px 1fr;gap:4px 10px;align-items:baseline}.faits summary::-webkit-details-marker{display:none}.sd{width:7px;height:7px;border-radius:50%;background:var(--dim);transform:translateY(-1px)}.s-hausse .sd{background:var(--up)}.s-baisse .sd{background:var(--dn)}.s-a_venir .sd{background:var(--blue)}.sc{grid-column:2;font-size:11.5px;color:var(--blue)}.faits details[open] summary b{color:var(--tx)}.faits .meta{margin:0 0 10px 18px}
.faits li b{font-size:14px;font-weight:500;color:var(--tx)}.faits li.i-haute b{font-weight:600}.meta{display:block;font-size:12.5px;color:var(--mut);margin-top:3px}.meta em{font-style:normal;color:var(--blue)}
/* Agenda */
.day{margin:14px 0 2px;font-size:10.5px;text-transform:uppercase;letter-spacing:.1em;color:var(--blue);font-weight:500}.day:first-of-type{margin-top:0}
.ev{display:grid;grid-template-columns:50px 10px 1fr;gap:6px;padding:7px 0;border-bottom:1px solid var(--line);font-size:13.5px}
.ev .h{font-variant-numeric:tabular-nums;color:var(--mut)}.dot{width:6px;height:6px;border-radius:50%;border:1px solid var(--dim);margin-top:8px}.dot.haute{background:var(--tx);border-color:var(--tx)}
.ev b{font-weight:500}.crt{font-size:12px;color:var(--mut);margin-left:4px}.ev small{color:var(--dim)}
/* Tableaux */
.t{width:100%;table-layout:fixed;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:13.5px}
.t th{font-size:10px;color:var(--dim);text-align:right;font-weight:500;text-transform:uppercase;letter-spacing:.08em;padding:4px 3px 6px}
.t td{padding:6px 4px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap;overflow:hidden}
.t td:first-child,.t th:first-child{text-align:left;white-space:normal}.t col.c1{width:34%}.t col.c2{width:15%}.t .lv{color:var(--tx)}
.t tr.g td{font-size:10px;text-transform:uppercase;letter-spacing:.1em;color:var(--mut);font-weight:500;padding-top:14px;border-bottom:1px solid var(--line2)}
.top col.c1{width:38%}.rk{display:inline-block;width:22px;color:var(--dim);font-size:11.5px}
/* Drawdowns */
.dds{display:grid;gap:6px}.dd{display:grid;grid-template-columns:118px 1fr 64px 60px;gap:10px;align-items:center;font-size:13px}.dd b{text-align:right;font-weight:500}.dd>span:last-child{text-align:right}
.bar{height:3px;background:var(--line2);display:flex;justify-content:flex-end;overflow:hidden}.bar i{background:var(--mut)}.bar i.mid{background:#c9c9cf}.bar i.deep{background:var(--tx)}
/* Volatilité */
.yvs{color:var(--mut,#999);font-size:13px;margin:4px 0 10px}.yvg{margin:16px 0 6px;font-size:15px}.yvd{border-top:1px solid rgba(128,128,128,.25);padding:8px 0}.yvd summary{cursor:pointer;list-style:none;display:flex;flex-direction:column;gap:2px}.yvd summary::-webkit-details-marker{display:none}.yvm{font-size:12px;opacity:.7}.yvb{padding:8px 0 4px;line-height:1.55;font-size:14px}.yvb a{display:inline-block;margin-top:6px}.yva{display:block;margin-top:6px;font-size:12px;opacity:.8}.vols{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:24px}.vol{display:flex;flex-direction:column;gap:2px}
.vn{font-size:10.5px;text-transform:uppercase;letter-spacing:.1em;color:var(--tx);font-weight:500}.vd{font-size:12px;color:var(--dim)}.vv{font:300 30px/1.2 Georgia,"Times New Roman",serif;font-variant-numeric:tabular-nums}.vc{font-size:12.5px}
/* Macro */
.mt td b{font-weight:500}.per{display:block;font-size:11px;color:var(--dim)}.pill{font-size:11px;color:var(--mut);margin-left:6px}
.c5 col.c1{width:28%}.cb tr.sub td{white-space:normal;text-align:left;border-bottom:1px solid var(--line2);padding:2px 3px 10px}.next{font-size:12.5px;margin-bottom:5px}.nl{color:var(--blue)}.np{color:var(--dim);font-size:11.5px}
.hist{display:flex;flex-wrap:wrap;gap:4px 12px}.hc{font-size:11.5px;font-weight:500}.hc small{font-weight:400;color:var(--dim);margin-right:4px}.hc.up{color:var(--dn)}.hc.dn{color:var(--up)}
.note{font-size:11.5px;color:var(--dim);margin:12px 0 0}footer{font-size:11.5px;color:var(--dim);border-top:1px solid var(--line);padding-top:12px}
.bmk{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:28px;margin-top:18px}.bt{width:100%;table-layout:fixed;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:13.5px}.bt th{font-size:10.5px;color:var(--dim);text-align:right;font-weight:500;text-transform:uppercase;letter-spacing:.08em;padding:4px 3px 6px;border-bottom:1px solid var(--line2)}.bt th:first-child{text-align:left;color:var(--blue);width:38%}.bt td{padding:6px 3px;text-align:right;border-bottom:1px solid var(--line);white-space:nowrap;overflow:hidden}.bt td:first-child{text-align:left;white-space:normal}.bt .lv{color:var(--tx)}.bnote{font-size:11.5px;color:var(--dim);margin:8px 0 0}
@media(max-width:520px){.wk2{min-width:600px}.wk2 th:first-child,.wk2 td:first-child{width:22%!important}.wk2 th{white-space:normal;line-height:1.2;vertical-align:bottom}.wk2 td{font-size:12px!important}.wk{font-size:12px}.wk th{font-size:9.5px;letter-spacing:.02em;padding:4px 1px}.wk td{padding:6px 1px}.wk th:first-child,.wk td:first-child{width:23%;font-size:12.5px}}
@media(max-width:820px){.bmk{grid-template-columns:1fr;gap:16px}.bt{font-size:12.5px}}
.bref{min-width:0}.rline{display:flex;flex-wrap:wrap;gap:4px 18px;align-items:baseline;margin:10px 0 0;padding:9px 4px;border-top:1px solid var(--line);border-bottom:1px solid var(--line);font-size:13px;color:var(--mut)}.rline b{font-weight:500;color:var(--tx);margin-right:4px}.rline em{font-style:normal;color:var(--tx);font-variant-numeric:tabular-nums}.lvl{color:var(--mut);font-size:12px;margin-left:6px;white-space:nowrap}.wkwrap{overflow-x:auto;max-width:100%;-webkit-overflow-scrolling:touch}.wk2 th:first-child,.wk2 td:first-child{position:sticky;left:0;background:var(--card);z-index:1}.wk2{min-width:640px}.wk2 th:first-child,.wk2 td:first-child{width:19%}.wk2 td.pm,.wk2 th.pm{border-left:1px solid var(--line2)}.wk2 td.w,.wk2 th.w{border-left:1px solid var(--line2)}.wk2 td.mj span,.wk2 td.py span,.wk2 td.pm span,.wk2 td.pw span{font-weight:400}.wk2 td{font-size:13.5px}
.ess2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:28px}.ess{font-size:14.5px}.ess td{padding:9px 6px}.ess tr.g td{padding-top:20px;text-align:right;white-space:nowrap}.ess tr.g td:first-child{text-align:left;color:var(--blue)}.ess tr:first-child.g td{padding-top:4px}.ess col.c1{width:22%}.ess1 col.c1{width:30%}.ess1 col.c2{width:14%}.ess col.c2{width:11%}.dds{grid-template-columns:repeat(2,minmax(0,1fr));column-gap:32px}.pts li.n-auto{color:#bdbdc4}.pts li.n-auto b{color:var(--blue)}.fh{display:grid;grid-template-columns:8px 1fr;gap:2px 10px;align-items:baseline}.faits li{padding:10px 0}.faits .meta{margin:4px 0 0 18px}
.wk3 td.pm,.wk3 th.pm{border-left:1px solid var(--line)}.wk4 th:first-child,.wk4 td:first-child{width:21%}.wk4{min-width:760px}
@media(max-width:640px){.esswrap .ess{min-width:720px;font-size:13px}.esswrap .ess1{min-width:480px}.ess td{padding:7px 4px}.esswrap .ess td:first-child,.esswrap .ess th:first-child{position:sticky;left:0;background:var(--card);z-index:1}}
.wk4 td:empty{background:transparent}
@media(max-width:520px){.wk4{min-width:640px!important}.wk3{min-width:500px;font-size:12.5px}.wk3 th:first-child,.wk3 td:first-child{width:18%;position:sticky;left:0;background:var(--card);z-index:1}}
.keys{list-style:none;margin:0 0 18px;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px 28px}.keys li{display:grid;grid-template-columns:8px 1fr;gap:10px;align-items:baseline;padding:7px 0;border-top:1px solid var(--line);font-size:14px;font-weight:500;color:var(--tx)}.kd2{width:7px;height:7px;border-radius:50%;background:var(--blue);transform:translateY(-1px)}.k-hausse .kd2{background:var(--up)}.k-baisse .kd2{background:var(--dn)}
@media(max-width:820px){.keys{grid-template-columns:1fr}}
.pts li.n-an{border-top:1px solid var(--line);padding:10px 0;font-size:14px;line-height:1.6;color:#d4d4d9}.pts li.n-an b{color:var(--blue);font-size:11px;letter-spacing:.1em;margin-bottom:4px}.pts:has(.n-an){grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 32px}
@media(max-width:820px){.pts:has(.n-an){grid-template-columns:1fr}}
.ngrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 32px}.ng h3{color:var(--blue);margin-top:6px}.nl{list-style:none;margin:0;padding:0}.nl li{padding:9px 0;border-top:1px solid var(--line)}.nl a{color:var(--tx);text-decoration:none}.nl a:hover b{text-decoration:underline}.nl b{display:block;font-weight:500;font-size:14.5px;margin:2px 0 4px;color:var(--tx)}.ns{display:block;font-size:10.5px;color:var(--blue);text-transform:uppercase;letter-spacing:.08em}.nsrc{display:flex;flex-wrap:wrap;gap:4px 12px;margin-top:5px}.nsrc a{font-size:11.5px;color:var(--mut);text-decoration:none}.nsrc a:hover{color:var(--tx)}.nl p{margin:0;font-size:13.5px;color:#cfcfd4;line-height:1.55}.yt{width:100%;border-collapse:collapse;font-size:13.5px}.yt td{padding:9px 6px;border-top:1px solid var(--line);vertical-align:top}.yt td:first-child{width:22%}.yv{display:block;font-size:12px;color:var(--blue);margin-top:2px}.yc{color:#cfcfd4;line-height:1.55}.yn td{white-space:normal!important;font-size:13px}.yn td:nth-child(3){text-align:left;padding-left:16px;color:var(--mut)}.ye{margin:0;padding-left:18px;color:#cfcfd4;font-size:13.5px;line-height:1.6}.ye li{margin:6px 0}.pm td{white-space:normal!important;font-size:13px;vertical-align:top}.pm td:nth-child(2),.pm td:nth-child(4),.pm th:nth-child(2),.pm th:nth-child(4){text-align:left;padding-left:12px}.pm td:nth-child(2) a{color:var(--tx);text-decoration:none}.pm td:nth-child(2) a:hover{text-decoration:underline}.pm td:nth-child(3){font-weight:500;color:var(--tx)}.pm td:nth-child(4){color:var(--mut)}.ft td:nth-child(5),.ft th:nth-child(5){text-align:left;padding-left:12px;color:var(--mut)}.ft td:nth-child(3){white-space:nowrap!important}@media(max-width:720px){.pm{min-width:640px}}@media(max-width:720px){.ft{min-width:760px}}
@media(max-width:820px){.ngrid{grid-template-columns:1fr}.yt td:first-child{width:34%}}
@media(max-width:900px){.ess2,.dds{grid-template-columns:1fr}}
@media(max-width:900px){.baro{grid-template-columns:1fr 1fr}.baro>div:first-child{grid-column:1/-1}}
@media(max-width:820px){main,.grid2{grid-template-columns:1fr}.faits{grid-template-columns:1fr}.t{font-size:12.5px}.dd{grid-template-columns:96px 1fr 56px 52px}.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.kv{font-size:20px}}
@media(max-width:520px){.baro{grid-template-columns:1fr}main{padding:16px 14px 32px}.nav{gap:4px 12px}}
"""
doc = f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Suivi marchés</title><style>{CSS}</style></head>
<body><main><header><h1>Suivi marchés</h1><p class="lead">{lead}</p><p>Mis à jour le <b>{E(stamp)}</b> (heure de Luxembourg)</p></header>
{parts[0].replace("@@KPI@@", "")}<nav class="nav"><a href="#en-bref">En bref</a><a href="#une">À la une</a><a href="#essentiel-eco">L'essentiel</a><a href="#a-retenir">À retenir</a><a href="#regle-dca">Drawdowns</a><a href="#news">News</a><a href="#futures">Futures</a><a href="#polymarket">Polymarket</a><a href="#top25">Top 35</a><a href="#courbe-taux">Taux</a><a href="#spreads">Spreads</a><a href="#devises">Devises</a><a href="#matieres-premieres">Matières</a><a href="#banques-centrales">Banques centrales</a><a href="#inflation">Inflation</a><a href="#pmi">PMI</a><a href="#croissance">Croissance</a><a href="#essentiel-bis">L'essentiel bis</a><a href="#youtube">Vidéos YT</a></nav><h2 class="sec" id="une">À la une</h2>{sec_vol}{sec_sent}{parts[3]}{parts[1]}{parts[4]}{parts[2]}{sec_news}{sec_fut}{sec_pm}<h2 class="sec" id="top-capis">Top 35 des capitalisations</h2>{sec_baro}{parts[5]}<p class="note wide">Actions uniquement, classées par capitalisation boursière en milliards de dollars. Europe et Asie classées ensemble, selon le découpage géographique MSCI (Europe développée ; Asie développée et émergente). Variations en %.</p>{sec_mkt}{sec_macro}{sec_bis}{sec_yt}
<footer>Page générée automatiquement. Variations en %, sauf taux (points de base). Les cours US sont intraday si la bourse américaine est ouverte au moment de la mise à jour. Information, pas un conseil en investissement.</footer></main></body></html>"""
os.makedirs(out, exist_ok=True)
import re as _re
doc = _re.sub(r'<p class="(?:note[^"]*|bnote)">.*?</p>', '', doc, flags=_re.S)  # pas de textes d'explication
open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(doc)
open(os.path.join(out, 'robots.txt'), 'w').write('User-agent: *\nDisallow: /\n')
print('ok', len(doc))
