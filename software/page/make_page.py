#!/usr/bin/env python3
"""Puts the program into the page, and the Gerber file of the back beside it: make_page.py copper_web.wasm ../docs
Copyright (c) 2026 haruka_apps. MIT License."""
import base64, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE + '/../../hardware/tools')
import design as d
s = open(HERE + '/page.src.html', encoding='utf-8').read(); pos = {p['ref']: p['pos'] for p in d.PARTS}
for k, v in (('@WASM@', base64.b64encode(open(sys.argv[1], 'rb').read()).decode()), ('@GERBER@', open(HERE + '/gerber.js').read().strip()), ('@CUTS@', json.dumps([[b, q] for _, b, q in d.CUTS])),
             ('@LEDS@', json.dumps([round(d.MX, 4), d.MY, round(d.MPX, 4)])), ('@KEYS@', json.dumps([[round(v, 2) for v in pos[r]] for r in ('SW1', 'SW3', 'SW2')]))):
    assert s.count(k) == 1, k; s = s.replace(k, v)
out = sys.argv[2]; os.makedirs(out, exist_ok=True); open(out + '/index.html', 'w', encoding='utf-8').write(s); open(out + '/.nojekyll', 'w')
shutil.copy(f'{HERE}/../../hardware/manufacturing/gerber/{d.NAME}-GAME.gbl', f'{out}/{d.NAME}-GAME.gbl'); print('index.html', len(s) // 1024, 'KB')
