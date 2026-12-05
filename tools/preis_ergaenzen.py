#!/usr/bin/env python3
"""Ergänzt 'Preis (oz)' (= Saga max aus preise/preise.json) in data/01_kap1_ausruestung.json:
 - Eigenschaft 'Preis (oz)' an allen Waffen/Rüstungen/Schilden und in den Kits
 - Spalte 'Preis (oz)' in den Item-Tabellen und in der Notiz n.waffentabelle
   (hängt sich als LETZTE Spalte an, auch wenn andere Spalten wie 'Reichweite' dazugekommen sind).
Idempotent: mehrfaches Ausführen aktualisiert nur. Aufruf:  python tools\\preis_ergaenzen.py [--data PFAD] [--dry]
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[1:]
path = args[args.index('--data') + 1] if '--data' in args else os.path.join(HERE, 'data', '01_kap1_ausruestung.json')
dry = '--dry' in args
COL = 'Preis (oz)'
prices = {k: v['saga_max'] for k, v in json.load(open(os.path.join(HERE, 'preise', 'preise.json'), encoding='utf-8')).items()}
doc = json.load(open(path, encoding='utf-8'))
ents = doc['entities']
byname = {e['key']: e['name'] for e in ents if e['key'].startswith(('item.w.', 'item.a.', 'item.s.'))}
fmt = lambda v: str(int(v)) if float(v) == int(v) else str(v).replace('.', ',')

def add_col(html, price_of_row):
    """Fügt/aktualisiert die Spalte in jeder Tabelle. price_of_row(zeile_html) -> Text."""
    def tbl(m):
        t = m.group(0)
        hdrs = re.findall(r'<th>(.*?)</th>', t)
        has = COL in hdrs
        rows = re.findall(r'<tr>.*?</tr>', t, re.S)
        new = []
        for r in rows:
            if '<th>' in r:
                if has: new.append(r)
                else: new.append(r.replace('</tr>', f'<th>{COL}</th></tr>'))
                continue
            cells = re.findall(r'<td>.*?</td>', r, re.S)
            val = price_of_row(r)
            if has:
                idx = hdrs.index(COL)
                if idx < len(cells): cells[idx] = f'<td>{val}</td>'
                new.append('<tr>' + ''.join(cells) + '</tr>')
            else:
                new.append(r.replace('</tr>', f'<td>{val}</td></tr>'))
        return '<table>' + ''.join(new) + '</table>'
    return re.sub(r'<table>.*?</table>', tbl, html, flags=re.S)

n_items = 0
for e in ents:
    if e['key'] in byname:
        p = prices.get(byname[e['key']])
        txt = '–' if p is None else fmt(p)
        e['entry'] = add_col(e['entry'], lambda r: txt)
        props = [x for x in e.get('properties', []) if x['name'] != COL]
        if p is not None:
            props.append({'name': COL, 'value': str(p), 'type_id': 6})
            n_items += 1
        e['properties'] = props
    elif e['kind'] == 'property_kit' and e['key'] in ('pk.waffe', 'pk.ruestung'):
        props = [x for x in e['properties'] if x['name'] != COL]
        props.append({'name': COL, 'value': '0', 'type_id': 6})
        e['properties'] = props
    elif e['key'] == 'n.waffentabelle':
        def price(r):
            m = re.search(r'\{\{ref:(item\.[wsa]\.[^}|]+)', r)
            p = prices.get(byname.get(m.group(1))) if m else None
            return '–' if p is None else fmt(p)
        e['entry'] = add_col(e['entry'], price)
print(f'{n_items} Einträge mit Preis; Notiz und Item-Tabellen ergänzt.' + ('  (Trockenlauf – nichts geschrieben)' if dry else ''))
if not dry:
    json.dump(doc, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
