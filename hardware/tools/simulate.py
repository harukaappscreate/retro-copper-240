#!/usr/bin/env python3
"""Reads one column of copper in ngspice: 24 rows and two reference rows, a CD74HC4067, a TLV9062 as charge amplifier.
Every capacitor comes from the drawing. Copyright (c) 2026 haruka_apps. MIT License."""
import subprocess, sys, re
E0 = 8.854e-15                                    # F / mm
def cap(a, h, er=4.2): return er * E0 * a / h
def deck(bits, h=.2, er=4.2, ron=120, off=5e-12, com=225e-12, gbw=10e6, rf=2.2e6, cf=10e-12, leak=0, row=0, trace=15e-12):
    one, zero = cap(1.36 * 1.85 + 1.36 * .25, h, er), cap(1.36 * .25, h, er)
    # what hangs on the strip: every other row (held by its driver), the ground above, the switch
    s = ['* one column', f'VDD vdd 0 3.3', 'RA vdd mid0 10k', 'RB mid0 0 10k', 'CM mid0 0 100n', 'EM mid 0 mid0 0 1']
    for i, b in enumerate(bits):
        s.append(f'CB{i} r{i} strip {one if b else zero:.4g}')
        # the driver: 330 ohm and the line on the back with its 80 squares
        s.append(f'RD{i} d{i} r{i} 390'); s.append(f'CR{i} r{i} 0 {40 * (one + zero):.4g}')
        s.append(f'VD{i} d{i} 0 ' + ('PULSE(0 3.3 20u 5n 5n 40u 80u)' if i == row else 'DC 0'))
    s += [f'CG strip 0 {cap(1.36 * 70, 1.04, er) * 1.3:.4g}', f'CP strip 0 {off + 3e-12:.4g}', f'RS strip bus {ron}', f'CC bus 0 {com + trace:.4g}', f'IL bus 0 {leak}']
    # op amp: open loop 1e5, one pole for the gain-bandwidth, output 100 ohm, stays inside the supply
    s += ['EA a 0 mid bus 1e5', f'RP a p 1k', f'CPO p 0 {1e5 / (2 * 3.14159 * 1e3 * gbw):.6g}', 'BO o1 0 V=min(3.28,max(0.02,V(p)))', 'RO o1 out 100', f'CF out bus {cf}', f'RF out bus {rf}', 'CL out 0 20p']
    s += ['.tran 20n 80u 0 20n', '.control', 'run', 'meas tran a FIND v(out) AT=23u', 'meas tran b FIND v(out) AT=63u', 'meas tran q FIND v(out) AT=19u', 'meas tran lo MIN v(out)', 'meas tran hi MAX v(out)', '.endc', '.end']
    return '\n'.join(s) + '\n'
def run(**k):
    o = subprocess.run(['ngspice', '-b'], input=deck(**k), capture_output=True, text=True).stdout
    v = {m[1]: float(m[2]) for m in re.finditer(r'^(a|b|q|lo|hi)\s+=\s+(\S+)', o, re.M)}
    return (v['b'] - v['a']) * 1000, v['q'], v['lo'], v['hi']
if __name__ == '__main__':
    import random; r = random.Random(1); half = [r.randrange(2) for _ in range(26)]
    print('case                                      1 (mV)   0 (mV)   rest (V)  output (V)')
    for name, k in (('as drawn', {}), ('prepreg 0.24 mm', dict(h=.24)), ('prepreg 0.17 mm', dict(h=.17)), ('switch 300 ohm', dict(ron=300)), ('bus 400 pF', dict(com=400e-12)), ('amplifier 5 MHz', dict(gbw=5e6)), ('leak 100 nA', dict(leak=1e-7)), ('leak 400 nA', dict(leak=4e-7)), ('Cf 12 pF', dict(cf=12e-12))):
        v = [run(bits=[b] + half[1:], **k) for b in (1, 0)]
        print(f'{name:40} {v[0][0]:7.1f}  {v[1][0]:7.1f}   {v[0][1]:6.2f}   {v[0][2]:.2f} to {v[0][3]:.2f}')
    for name, h in (('all other rows 1', [1] * 26), ('all other rows 0', [0] * 26)):
        v = [run(bits=[b] + h[1:]) for b in (1, 0)]; print(f'{name:40} {v[0][0]:7.1f}  {v[1][0]:7.1f}   {v[0][1]:6.2f}   {v[0][2]:.2f} to {v[0][3]:.2f}')
