// Takes the reader out of the finished page, gives it the Gerber file, and plays: node test_page.mjs ../docs
import { readFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url)), docs = process.argv[2], page = readFileSync(docs + '/index.html', 'utf8');
const { parseGerber, findCard } = new Function(page.match(/\/\/<gerber>([\s\S]*?)\/\/<\/gerber>/)[1] + '; return { parseGerber, findCard };')();
const game = new Uint8Array(240); game.set(readFileSync(here + '/../../game/bricks.bin'));
const k = findCard(parseGerber(readFileSync(docs + '/retro-copper-240-GAME.gbl', 'utf8'))), got = new Uint8Array(240);
for (let i = 0; i < 1920; i++) if (k.card[i]) got[Math.floor(i / 640) * 80 + i % 80] |= 128 >> Math.floor(i / 80) % 8;
const same = Buffer.compare(Buffer.from(got), Buffer.from(game)) === 0; console.log('240 bytes out of the Gerber file:', same ? 'the same as game/bricks.bin' : 'WRONG');
const wasm = Buffer.from(page.match(/WASM = '([^']+)'/)[1], 'base64'), X = new WebAssembly.Instance(new WebAssembly.Module(wasm), {}).exports;
console.log('the program of the page contains the game:', wasm.includes(Buffer.from(game.subarray(0, 12))), ' the page:', page.includes(Buffer.from(game).toString('base64').slice(0, 40)) || page.toLowerCase().includes(Buffer.from(game).toString('hex').slice(0, 40)));
new Uint8Array(X.memory.buffer, X.card(), 2000).set(k.card); X.power(); let best = 0;
for (let f = 0; f < 60 * 90; f++) {
  const l = new Uint16Array(X.memory.buffer, X.lights(), 16), dots = []; for (let y = 9; y < 15; y++) for (let x = 0; x < 16; x++) if (l[y] >> (15 - x) & 1) dots.push(x);
  let p = f % 24 < 6 ? 4 : 0; if (dots.length === 1 && l[15]) { const a = [...Array(16).keys()].filter(x => l[15] >> (15 - x) & 1), m = (a[0] + a.at(-1)) / 2; if (dots[0] < m - .6) p |= 1; if (dots[0] > m + .6) p |= 2; }
  X.frame(p); if (X.stage() === 81) best = Math.max(best, X.register(7));
}
console.log('stage', X.stage(), 'bricks after 90 seconds', best); process.exit(same && X.stage() === 81 && best > 10 ? 0 : 1);
