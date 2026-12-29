import { isAttack, phase } from './combat.js';
export const LEVELS = {
  cirak: { name: 'Çırak', react: .34, defend: .28, parry: .05, dodge: .1, think: .62, aggro: .45, special: .35, learn: 0 },
  kalfa: { name: 'Kalfa', react: .24, defend: .52, parry: .15, dodge: .2, think: .38, aggro: .65, special: .7, learn: .035 },
  usta: { name: 'Usta', react: .16, defend: .7, parry: .32, dodge: .3, think: .22, aggro: .82, special: 1, learn: .05 },
};
// Rakibin tuşlarını değil, yalnızca başlamış hamlesini gecikmeyle görür. Dövüşçüsüne göre huyu değişir; huy kurallara dokunmaz.
const NATURE = {
  keloglan: { aggro: .8, defend: 1.05, dodge: 1.8, parry: 1.3, pace: 1, walk: 1, hover: .55, gap: 3.6, leave: .62, heavy: .15, punish: .4, s1: 2.6, s2: .8 },
  hoca: { aggro: 1.1, defend: 1.05, dodge: .6, parry: .75, pace: 1.05, walk: .9, hover: .28, gap: 2.9, leave: .15, heavy: .2, punish: .7, s1: .9, s2: 1.6 },
  battal: { aggro: 1.05, defend: .95, dodge: .3, parry: .8, pace: 1.05, walk: .77, hover: .1, gap: 2.8, leave: 0, heavy: .3, punish: .6, s1: 1.1, s2: .9 },
  attila: { aggro: .75, defend: .95, dodge: .7, parry: .8, pace: .85, walk: 1, hover: 0, gap: 2.6, leave: 0, heavy: .33, punish: .5, s1: 2.6, s2: 1 },
  yeniceri: { aggro: 1, defend: .9, dodge: 1, parry: 1.55, pace: 1, walk: .95, hover: .5, gap: 4.4, leave: .35, heavy: .25, punish: 1, s1: 2.8, s2: .7 },
};
export function makeAI(level, rnd = Math.random) {
  const L = LEVELS[level];
  let wait = .6, seen = '', act = null, actT = 0, blockT = 0, mx = 0, my = 0, combo = 0;
  let bActBlock = false, bWary = false, bLeave = false, bWasOpen = false, same = 0, habit = 'idle', back = 0;
  return (w, i, dt) => {
    const f = w.f[i], o = w.f[1 - i], dist = Math.hypot(o.x - f.x, o.z - f.z), n = NATURE[f.id] || NATURE.yeniceri;
    const out = { mx, my, block: false, press: null };
    wait -= dt; blockT -= dt; actT -= dt; back -= dt;
    let threat = '';
    if (isAttack(o) && phase(o) === 'windup') threat = `${o.st}:${o.combo}`;
    else if (o.st === 'call') threat = 'call';
    else if (w.shots.some(s => s.i !== i && !s.fall && Math.hypot(s.x - f.x, s.z - f.z) < 3)) threat = 'shot';
    else if (w.bus && w.bus.i !== i) threat = 'bus';
    else if (w.shots.some(s => s.i !== i && s.fall && s.set && s.t < .1 && Math.hypot(s.x - f.x, s.z - f.z) < s.rad)) threat = 'drop';
    else {
      for (const r of w.rings) {
        const edge = Math.hypot(r.x - f.x, r.z - f.z) - f.d.radius - r.r;
        if (r.i !== i && r.on && !r.done && edge > 0 && edge < 1.4) { threat = `ring${r.id}`; break; }
      }
    }
    const guarded = q => q.st === 'counter' && q.sk && q.t < q.sk.a;
    if (!threat && guarded(o) && o.t > L.react * .5) threat = 'guard';
    const big = threat === 'call' || threat === 'bus', area = threat === 'drop' || threat.startsWith('ring');
    if (threat && threat !== seen && dist < (big || area ? 99 : 3.6)) {
      if (isAttack(o) && o.combo === 0 && phase(o) === 'windup') { same = o.st === habit ? Math.min(same + 1, 6) : Math.max(0, same - 3); habit = o.st; }
      const r = rnd(), defend = Math.min(.95, L.defend * n.defend + L.learn * same);
      if (threat === 'guard') bWary = r < L.defend + .2;
      else if (big) { if (r < defend) { act = 'dodge'; bActBlock = false; actT = threat === 'bus' ? .05 : .5; mx = rnd() < .5 ? 1 : -1; my = 0; } }
      else if (threat === 'shot' || area) { if (r < defend) { bActBlock = r >= defend * .5; act = bActBlock ? null : 'dodge'; actT = .04; mx = rnd() < .5 ? 1 : -1; } }
      else if (r < defend && f.d.s1.type === 'counter' && f.en >= f.d.s1.cost && rnd() < L.special * .6 * n.s1) { act = 's1'; bActBlock = false; actT = L.react * .5; }
      else if (r < defend) {
        const heavy = o.st !== 'light', dodge = rnd() < (heavy ? .5 + n.dodge * .5 : L.dodge * n.dodge);
        act = dodge ? 'dodge' : null; bActBlock = !dodge; actT = L.react * (heavy ? 1.3 : .7);
        if (rnd() < L.parry * n.parry + L.learn * same * .5) { act = null; bActBlock = true; actT = Math.max(.02, o.mv.w - o.t - .08); }
      }
    }
    seen = threat;
    if ((bActBlock || act) && actT <= 0) {
      if (act === 's1') { act = null; out.press = 's1'; return out; }
      const dodge = !bActBlock; bActBlock = false; act = null;
      if (dodge) { out.press = 'dodge'; if (mx === 0) mx = rnd() < .5 ? 1 : -1; out.mx = mx; }
      else blockT = .3 + rnd() * .25;
      wait = Math.max(wait, .15);
      if (dodge) return out;
    }
    if (blockT > 0) { out.block = true; return out; }
    const shut = guarded(o) && bWary;
    if (combo > 0 && f.st === 'light' && phase(f) === 'recover' && f.hit) {
      if (shut) combo = 0;
      else { combo--; out.press = 'light'; return out; }
    }
    if (bLeave && f.st === 'idle') {
      bLeave = false; combo = 0; back = .4 + rnd() * .3;
      if (dist < 2.4 && rnd() < n.leave) { out.press = 'dodge'; out.mx = 0; out.my = -1; return out; }
    }
    if (back > 0) { out.mx = 0; out.my = -1; return out; }
    const open = o.st === 'stun' || (isAttack(o) && phase(o) === 'recover') || (o.st === 'counter' && !guarded(o));
    if (open && !bWasOpen && dist < 3 && rnd() < n.punish * L.special) wait = Math.min(wait, L.react);
    bWasOpen = open;
    if (shut && dist < 2.4 && f.st === 'idle' && o.t + f.d.heavy.w > o.sk.a + .03) {
      bWary = false;
      if (rnd() < n.punish * L.special) { out.press = 'heavy'; out.mx = 0; out.my = .4; return out; }
    }
    if (wait > 0) return out;
    wait = L.think * n.pace * (.6 + rnd() * .8);
    if (shut && dist < 3) { mx = rnd() < .5 ? 1 : -1; my = dist < 2.3 ? -.7 : 0; out.mx = mx; out.my = my; return out; }
    const u = f.d.special;
    if (f.en >= 100 && rnd() < L.special && dist < (u.type === 'melee' ? u.range + u.lunge * u.a * .7 : 5) && o.st !== 'dodge' && (open || rnd() > n.punish * .6)) { out.press = 'special'; return out; }
    for (const k of ['s1', 's2']) {
      const q = f.d[k];
      if (f.en < q.cost || rnd() > L.special * .3 * (k === 's1' ? n.s1 : n.s2)) continue;
      let fits = false;
      if (q.type === 'shot') fits = dist > 2.2;
      else if (q.type === 'melee') fits = dist < q.range + q.lunge * q.a * .7;
      else if (q.type === 'ring') fits = dist < q.max * .75;
      else if (q.type === 'trap') fits = dist > 1.8 && !w.traps.some(t => t.i === i);
      if (fits) { out.press = k; return out; }
    }
    if (dist < 2.3) {
      if (open || rnd() < L.aggro * n.aggro) {
        if (rnd() < (o.st === 'stun' || o.st === 'block' ? .75 : n.heavy)) out.press = 'heavy';
        else { out.press = 'light'; combo = rnd() < L.aggro ? f.d.light.length - 1 : 1; }
        bLeave = rnd() < n.leave; mx = 0; my = .4;
      } else { mx = rnd() < .5 ? 1 : -1; my = rnd() < .5 ? -.7 : 0; }
    } else if (dist < n.gap + .8 && rnd() < n.hover) { mx = rnd() < .5 ? .8 : -.8; my = dist < n.gap ? -.4 : 0; }
    else {
      my = rnd() < .85 ? n.walk : 0; mx = 0; if (rnd() < .4) mx = rnd() < .5 ? .8 : -.8;
      if (dist < 3.4) wait *= .5;
    }
    out.mx = mx; out.my = my; return out;
  };
}
