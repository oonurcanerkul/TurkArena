import { makeWorld, step } from './reference/combat.js'; import { makeAI } from './reference/ai.js';
let s = 7; const rnd = () => (s = s * 16807 % 2147483647) / 2147483647, ids = ['keloglan', 'hoca', 'battal', 'attila', 'yeniceri'], lv = ['cirak', 'kalfa', 'usta'], o = []; const z = v => { const t = v.toFixed(5); return t; };
for (let g = 0; g < 600; g++) { const a = g % 5, b = (a + 1 + (g / 5 | 0) % 4) % 5, w = makeWorld(ids[a], ids[b], rnd), p = makeAI(lv[(g / 20 | 0) % 3], rnd), q = makeAI(lv[(g / 60 | 0) % 3], rnd); let n = 0;
  while (!w.over && n++ < 9000) { const x = p(w, 0, 1 / 60), y = q(w, 1, 1 / 60); if (g >= 480) x.turn = 3 * Math.sin(n / 50); step(w, [x, y], 1 / 60); w.ev.length = 0; if (n % 30 === 0 || w.over) o.push([g, n, ...[w.f[0].x, w.f[0].z, w.f[0].hp, w.f[1].x, w.f[1].hp, w.f[1].en].map(z), w.over ? w.over.win : 9].join(' ')); } }
console.log(o.join('\n'));
