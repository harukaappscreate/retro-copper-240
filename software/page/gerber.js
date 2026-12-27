// Reads the copper of the back out of the file for the factory (RS-274X, as KiCad writes it),
// or out of the zip with all of them. No game in here either: it only says where there is copper.
// Copyright (c) 2026 haruka_apps. MIT License.
function parseGerber(text) {
  const ap = {}, flash = [], line = []; let x = 0, y = 0, cur = null, unit = 1, fx = 1e6, fy = 1e6;
  for (const m of text.matchAll(/%([^%]*)%|([^*%\r\n]+)\*/g)) {
    if (m[1] !== undefined) for (const c of m[1].split('*')) {
      let q;
      if (q = c.match(/^FSLAX\d(\d)Y\d(\d)/)) { fx = 10 ** q[1]; fy = 10 ** q[2]; }
      else if (/^MOIN/.test(c)) unit = 25.4;
      else if (q = c.match(/^ADD(\d+)([A-Za-z_]\w*),?(.*)$/)) ap[q[1]] = { kind: q[2], n: q[3].split('X').map(Number) };
    } else {
      const c = m[2]; let q;
      if (q = c.match(/^(?:G54)?D(\d+)$/)) { if (+q[1] >= 10) cur = ap[q[1]]; continue; }
      if (!(q = c.match(/^(?:G0?1)?(?:X(-?\d+))?(?:Y(-?\d+))?(?:I-?\d+)?(?:J-?\d+)?D0?([123])$/))) continue;
      const nx = q[1] === undefined ? x : q[1] / fx * unit, ny = q[2] === undefined ? y : q[2] / fy * unit;
      if (q[3] === '3' && cur) flash.push({ x: nx, y: ny, w: cur.n[0] * unit, h: (cur.kind === 'R' ? cur.n[1] : cur.n[0]) * unit, round: cur.kind !== 'R' });
      if (q[3] === '1' && cur) line.push({ x0: x, y0: y, x1: nx, y1: ny, w: cur.n[0] * unit });
      x = nx; y = ny;
    }
  }
  return { flash, line };
}
// The 80 squares of the sample row show where the card lies in the file. Then: is there copper in the middle of a square?
function findCard(g) {
  const rows = new Map();
  for (const f of g.flash) if (!f.round) { const k = Math.round(f.y * 100); rows.set(k, [...(rows.get(k) || []), f]); }
  const full = [...rows.values()].filter(r => r.length === 80).sort((a, b) => a[0].y - b[0].y)[0];
  if (!full) return null;
  const xs = full.map(f => f.x).sort((a, b) => b - a), pitch = (xs[0] - xs[79]) / 79, one = full[0];
  const up = [...Array(24).keys()].map(r => one.y + 64.8 - 22 * (r >> 3) - 2.6 * (r & 7));       // seen from the back, column 1 is on the left: the largest x
  const squares = g.flash.filter(f => !f.round), card = new Uint8Array(25 * 80);
  for (const f of squares) {
    const c = Math.round((xs[0] - f.x) / pitch); if (c < 0 || c > 79) continue;
    const r = [...up, one.y].findIndex(v => Math.abs(v - f.y) < f.h / 2); if (r >= 0) card[r * 80 + c] = 1;
  }
  return { card, x0: xs[0], pitch, up, one: one.y, w: one.w, h: one.h };
}
// The file of the back in a zip: its name ends with .gbl
async function fromZip(buf) {
  const v = new DataView(buf), b = new Uint8Array(buf); let e = b.length - 22; while (e > 0 && v.getUint32(e, true) !== 0x06054b50) e--;
  for (let n = v.getUint16(e + 10, true), p = v.getUint32(e + 16, true); n--; p += 46 + v.getUint16(p + 28, true) + v.getUint16(p + 30, true) + v.getUint16(p + 32, true)) {
    const name = new TextDecoder().decode(b.subarray(p + 46, p + 46 + v.getUint16(p + 28, true))); if (!/\.gbl$/i.test(name)) continue;
    const o = v.getUint32(p + 42, true), d = o + 30 + v.getUint16(o + 26, true) + v.getUint16(o + 28, true), part = b.subarray(d, d + v.getUint32(p + 20, true));
    if (v.getUint16(p + 10, true) === 0) return new TextDecoder().decode(part);
    return new Response(new Blob([part]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).text();
  }
  return '';
}
