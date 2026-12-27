#!/usr/bin/env python3
"""A small CHIP-8 assembler: asm.py bricks.asm bricks.bin
It also writes a listing: address, bytes, line. Copyright (c) 2026 haruka_apps. MIT License."""
import re, sys
def assemble(src):
    names, out, rows = {}, [], []
    for step in (0, 1):
        pc, out, rows = 0x200, [], []
        def val(t):
            t = t.strip()
            if t in names: return names[t]
            if re.fullmatch(r'-?\d+', t): return int(t)
            if re.fullmatch(r'0x[0-9a-fA-F]+|0b[01_]+', t): return int(t, 0)
            if m := re.fullmatch(r'(\w+)\+(\d+)', t): return val(m[1]) + int(m[2])
            if step == 0: return 0x200
            raise SystemExit(f'unknown: {t}')
        reg = lambda t: int(names.get(t, t)[1:], 16) if isinstance(names.get(t, t), str) and re.fullmatch(r'v[0-9a-f]', names.get(t, t)) else None
        for line in src.splitlines():
            code = line.split(';')[0].strip()
            if m := re.fullmatch(r'(\w+)\s*=\s*(.+)', code):
                names[m[1]] = m[2].strip() if m[2].strip().startswith('v') else val(m[2]); rows.append((pc, [], line)); continue
            if m := re.match(r'(\w+):\s*(.*)', code):
                names[m[1]] = pc; code = m[2]
            b = []
            if code:
                op, _, rest = code.partition(' '); a = [x.strip() for x in rest.split(',')] if rest else []
                R = [reg(x) for x in a]; n = lambda k: val(a[k])
                w = None
                if op == 'byte': b = [val(x) & 255 for x in a]
                elif op == 'cls': w = 0x00E0
                elif op == 'ret': w = 0x00EE
                elif op in ('jp', 'call'): w = {'jp': 0x1000, 'call': 0x2000}[op] | n(0)
                elif op in ('se', 'sne'):   # skips the next one if (not) equal
                    k = op == 'sne'; w = (0x9000 if k else 0x5000) | R[0] << 8 | R[1] << 4 if R[1] is not None else (0x4000 if k else 0x3000) | R[0] << 8 | n(1) & 255
                elif op == 'ld':
                    if a[0] == 'i': w = 0xF029 | reg(a[1][5:]) << 8 if a[1].startswith('font ') else 0xA000 | n(1)
                    elif a[0] == 'delay': w = 0xF015 | R[1] << 8
                    elif a[0] == 'sound': w = 0xF018 | R[1] << 8
                    elif a[1] == 'delay': w = 0xF007 | R[0] << 8
                    elif a[1] == 'key': w = 0xF00A | R[0] << 8
                    elif R[1] is not None: w = 0x8000 | R[0] << 8 | R[1] << 4
                    else: w = 0x6000 | R[0] << 8 | n(1) & 255
                elif op == 'add': w = 0x8004 | R[0] << 8 | R[1] << 4 if R[1] is not None else 0x7000 | R[0] << 8 | n(1) & 255
                elif op in ('or', 'and', 'xor', 'sub'): w = 0x8000 | R[0] << 8 | R[1] << 4 | {'or': 1, 'and': 2, 'xor': 3, 'sub': 5}[op]
                elif op == 'rnd': w = 0xC000 | R[0] << 8 | n(1)
                elif op == 'drw': w = 0xD000 | R[0] << 8 | R[1] << 4 | n(2)
                elif op == 'skp': w = 0xE09E | R[0] << 8
                elif op == 'sknp': w = 0xE0A1 | R[0] << 8
                elif op == 'bcd': w = 0xF033 | R[0] << 8
                elif op == 'load': w = 0xF065 | R[0] << 8
                else: raise SystemExit(f'what is this: {line}')
                if w is not None: b = [w >> 8, w & 255]
            rows.append((pc, b, line)); out += b; pc += len(b)
    return bytes(out), rows, names
if __name__ == '__main__':
    code, rows, _ = assemble(open(sys.argv[1]).read())
    open(sys.argv[2], 'wb').write(code)
    if len(sys.argv) > 3: open(sys.argv[3], 'w').write(''.join(f'{pc:03X}  {bytes(b).hex(" ").upper():<12} {l}\n' if b else f'{"":18}{l}\n' for pc, b, l in rows))
    print(len(code), 'bytes')
