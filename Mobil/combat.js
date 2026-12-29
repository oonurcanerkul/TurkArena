// Saf dövüş mantığı: çizim, ses ya da DOM bilmez. Node altında test edilir.
export const LIMIT = 7.6;
export const ROUND_TIME = 75;

// w: hazırlık, a: isabet penceresi (siperde kapalı kaldığı süre), r: toparlanma (saniye)
const mv = (w, a, r, dmg, range, lunge, push, stun, x) => ({ w, a, r, dmg, range, lunge, push, stun, ...x });
// type: melee | shot | drop | ring | trap | counter | buff | copy | bus
export const FIGHTERS = {
  keloglan: {
    name: 'Keloğlan', role: 'Kurnaz masal kahramanı', trait: 'Değneğiyle uzaktan yetişir.', plus: 'Hız, kopyalama', minus: 'Düşük taban hasar',
    hp: 156, speed: 4.4, radius: .45,
    light: [mv(.13, .09, .17, 5, 2.0, 3.2, 1.6, .28), mv(.12, .09, .18, 5, 2.0, 3.2, 1.6, .28), mv(.19, .10, .32, 9, 2.2, 4.2, 5.5, .45)],
    heavy: mv(.42, .12, .38, 14, 2.4, 5, 6, .55),
    s1: { name: 'Sapan taşı', type: 'shot', cost: 25, w: .26, r: .26, shot: 'stone', dmg: 9, v: 14, rad: .3, push: 2, stun: .4 },
    s2: { name: 'Fırıldak', type: 'melee', cost: 35, w: .2, a: .5, r: .3, dmg: 5, hits: 3, range: 2.2, lunge: 5, push: 1.5, stun: .45, spin: true },
    special: { name: 'Al, aynısından!', type: 'copy', cost: 100 },
  },
  hoca: {
    name: 'Nasreddin Hoca', role: 'Hazırcevap bilge', trait: 'Saldırıyı sahibine geri yollar.', plus: 'Karşı saldırı, yavaşlatma', minus: 'Ağır adımlar',
    hp: 168, speed: 3.9, radius: .46, parry: .22,
    light: [mv(.16, .1, .2, 6, 2, 3, 1.8, .3), mv(.15, .1, .2, 6, 2, 3, 1.8, .3), mv(.24, .12, .36, 10, 2.2, 4, 6, .5)],
    heavy: mv(.48, .13, .42, 16, 2.3, 5, 7, .6),
    s1: { name: 'Kazan doğurdu', type: 'counter', cost: 25, w: .04, a: .62, r: .3, dmg: 15, push: 6, stun: .9, v: 18, rad: .3 },
    s2: { name: 'Parayı veren düdüğü çalar', type: 'ring', cost: 35, w: .3, r: .32, n: 1, max: 3, v: 9, dmg: 9, push: 3, stun: .75 },
    special: { name: 'Göle maya', type: 'ring', cost: 100, w: .5, r: .55, n: 3, gap: .32, max: 7, v: 8, dmg: 10, push: 2, stun: .55, slow: 3 },
  },
  battal: {
    name: 'Battal Gazi', hp: 176, speed: 3.5, radius: .52, parry: .2,
    light: [mv(.17, .1, .2, 6, 2, 3, 1.8, .3), mv(.17, .1, .21, 6, 2, 3, 1.8, .3), mv(.25, .11, .38, 10, 2.2, 4, 6, .5)],
    heavy: mv(.52, .13, .44, 17, 2.4, 5, 7.5, .6),
    s1: { type: 'counter', cost: 25, w: .04, a: .5, r: .35, dmg: 10, push: 3, stun: 1.2 },
    s2: { type: 'melee', cost: 35, w: .28, a: .3, r: .4, dmg: 14, range: 1.9, lunge: 11, push: 7, stun: .65 },
    special: { type: 'bus', cost: 100 },
  },
  attila: {
    name: 'Attila', hp: 156, speed: 4.1, radius: .5, parry: .13,
    light: [mv(.14, .1, .2, 6, 2.3, 3.4, 1.4, .3), mv(.14, .1, .21, 6, 2.3, 3.4, 1.4, .3), mv(.22, .12, .42, 11, 2.5, 4.5, 5, .5)],
    heavy: mv(.46, .14, .52, 17, 2.8, 5, 6.5, .6),
    s1: { type: 'shot', cost: 30, w: .24, r: .34, shot: 'whip', dmg: 8, v: 16, rad: .35, push: -11, stun: .7 },
    s2: { type: 'melee', cost: 35, w: .22, a: .55, r: .42, dmg: 5, hits: 3, range: 2.5, lunge: 4, push: 1.5, stun: .45 },
    special: { type: 'drop', cost: 100, w: .5, r: .4, n: 9, dmg: 8, stun: .5, push: 2 },
  },
  yeniceri: {
    name: 'Yeniçeri', hp: 158, speed: 4, radius: .48, parry: .16,
    light: [mv(.15, .1, .19, 6, 2.1, 3.4, 1.6, .3), mv(.14, .1, .2, 6, 2.1, 3.4, 1.6, .3), mv(.23, .11, .37, 10, 2.3, 4.4, 5.5, .5)],
    heavy: mv(.47, .13, .43, 16, 2.4, 5, 7, .6),
    s1: { type: 'shot', cost: 30, w: .42, r: .42, shot: 'plain', dmg: 11, v: 24, rad: .25, push: 4, stun: .5 },
    s2: { type: 'melee', cost: 35, w: .24, a: .32, r: .36, dmg: 7, hits: 2, range: 2.2, lunge: 7, push: 3, stun: .5 },
    special: { type: 'melee', cost: 100, w: .44, a: .15, r: .5, dmg: 26, range: 2.2, lunge: 8, push: 11, stun: 1 },
  },
};
// Keloğlan'ın gücü: rakibin son hamlesini daha sert geri verir.
const COPY = {
  light: { w: .30, a: .14, r: .35, dmg: 20, range: 3.0, lunge: 9, push: 7, stun: .7 },
  heavy: { w: .38, a: .16, r: .40, dmg: 27, range: 3.2, lunge: 9, push: 9, stun: .8 },
};
const PARRY_REST = .7, DODGE = .36, DODGE_SAFE = .27, PARRY = .17, BUS_CALL = .55, BUS_SPEED = 15;

export function makeFighter(id, x) {
  const d = FIGHTERS[id];
  return { id, d, x, z: 0, face: x < 0 ? Math.PI / 2 : -Math.PI / 2, hp: d.hp, en: 0, st: 'idle', t: 0,
    dur: 0, mv: null, combo: 0, chain: 0, hit: false, vx: 0, vz: 0, buf: null, bufT: 0, blockT: 9,
    last: 'light', copy: null, sk: null, slow: 0, buff: 0, tempo: 0, edge: 0, hitN: 0, dx: 0, dz: 0, mx: 0, my: 0, tap: 9 };
}
export function makeWorld(a, b, rnd = Math.random) {
  return { f: [makeFighter(a, -2.6), makeFighter(b, 2.6)], bus: null, rnd, shots: [], rings: [], traps: [], nextId: 1, time: ROUND_TIME, freeze: 0, over: null, ev: [] };
}
const set = (f, st, dur = 0) => { f.st = st; f.t = 0; f.dur = dur; f.hit = false; };
export const isAttack = f => f.st === 'light' || f.st === 'heavy' || f.st === 'copy' || f.st === 'skill';
export const phase = f => !f.mv ? '' : f.t < f.mv.w ? 'windup' : f.t < f.mv.w + f.mv.a ? 'strike' : 'recover';

function begin(w, i, kind) {
  const f = w.f[i], o = w.f[1 - i];
  if (kind === 'light') {
    f.combo = f.chain > 0 ? (f.combo + 1) % f.d.light.length : 0;
    f.mv = f.d.light[f.combo]; f.last = 'light'; set(f, 'light');
  } else if (kind === 'heavy') {
    f.mv = f.d.heavy; f.last = 'heavy'; f.combo = 0; set(f, 'heavy');
  } else if (kind === 'dodge') {
    const fx = Math.sin(f.face), fz = Math.cos(f.face);
    let { mx, my } = f; const l = Math.hypot(mx, my);
    if (l < .2) { mx = 0; my = -1; } else { mx /= l; my /= l; }
    f.dx = fx * my - fz * mx; f.dz = fz * my + fx * mx;
    f.mv = null; set(f, 'dodge', DODGE);
  } else {
    let sk = f.d[kind]; f.copy = null;
    if (f.en < sk.cost) { w.ev.push({ k: 'empty', i }); return false; }
    f.en -= sk.cost;
    if (sk.type === 'copy') { // son hamle vuruşsa güçlendirilir, özel hareketse aynen yapılır
      f.copy = o.last; sk = o.last === 'light' || o.last === 'heavy' ? null : o.d[o.last];
      if (sk && (sk.type === 'copy' || o.st === 'counter')) sk = null;
      if (!sk) { if (!COPY[f.copy]) f.copy = 'heavy'; f.mv = COPY[f.copy]; set(f, 'copy'); }
    }
    if (sk) {
      f.sk = sk;
      if (sk.type === 'bus') { f.mv = null; set(f, 'call', BUS_CALL + .35); }
      else if (sk.type === 'melee') { f.mv = sk; f.hitN = 0; set(f, 'skill'); }
      else if (sk.type === 'counter') { f.mv = null; f.hitN = 0; set(f, 'counter', sk.a + sk.r); }
      else { f.mv = null; set(f, 'cast', sk.w + sk.r); }
    }
    f.last = kind; w.ev.push({ k: 'skill', i, key: kind, sk: sk || f.d[kind], copy: f.copy }); return true;
  }
  w.ev.push({ k: kind, i, copy: f.copy, combo: f.combo });
  return true;
}
const FAR = { shot: 1, ring: 1, drop: 1, trap: 1 };
function cast(w, i) {
  const f = w.f[i], o = w.f[1 - i], k = f.sk, fx = Math.sin(f.face), fz = Math.cos(f.face);
  w.ev.push({ k: 'cast', i, sk: k });
  if (k.type === 'shot') {
    const s = { ...k, i, id: w.nextId++, x: f.x + fx * .7, z: f.z + fz * .7, dx: fx, dz: fz, t: 0 };
    if (k.shot === 'fruit') { const r = w.rnd() * 3 | 0; s.shot = ['melon', 'tomato', 'lemon'][r]; if (r === 0) { s.dmg = 15; s.push = 7; } if (r === 1) { s.dmg = 8; s.slow = 2; } if (r === 2) { s.dmg = 6; s.stun = 1; } }
    if (k.shot === 'dice') { const a = 1 + (w.rnd() * 6 | 0), b = 1 + (w.rnd() * 6 | 0); s.dmg = (a + b) * k.dmg * (a === b ? 1.7 : 1); s.roll = [a, b]; if (a === b) s.stun = .9; }
    w.shots.push(s);
  } else if (k.type === 'drop') for (let n = 0; n < k.n; n++) w.shots.push({ ...k, i, id: w.nextId++, shot: ['melon', 'tomato', 'lemon'][n % 3], fall: true, t: -.35 - n * .24, x: 0, z: 0, rad: .85 });
  else if (k.type === 'ring') for (let n = 0; n < k.n; n++) w.rings.push({ ...k, i, id: w.nextId++, x: f.x, z: f.z, r: .3, t: -n * (k.gap || 0) });
  else if (k.type === 'trap') { w.traps = w.traps.filter(t => t.i !== i); const d = Math.min(2.4, Math.hypot(o.x - f.x, o.z - f.z) * .6); w.traps.push({ ...k, i, id: w.nextId++, x: f.x + fx * d, z: f.z + fz * d, t: 0 }); }
  else if (k.type === 'buff') f.buff = k.time;
}
const gain = (f, n) => { f.en = Math.min(100, f.en + n); };

function hurt(w, i, dmg, push, stun, dirx, dirz, kind, src) {
  const f = w.f[i], a = w.f[1 - i];
  if (kind !== 'back') {
    if (a.d.luck) dmg *= .65 + w.rnd() * .8;
    if (a.d.tempo) dmg *= 1 + a.tempo * .06; if (a.buff > 0) dmg *= 1.2;
    if (a.edge > 0 && kind === 'light') { dmg *= 1.5; a.edge = 0; }
  }
  if (f.st === 'counter' && f.sk && f.t < f.sk.a && kind !== 'bus' && kind !== 'back') {
    if (FAR[kind]) { f.hit = true; gain(f, 12); w.ev.push({ k: 'block', i, dmg: 0 }); return 'block'; }
    const k = f.sk; set(f, 'idle'); f.sk = null; w.ev.push({ k: 'counter', i }); hurt(w, 1 - i, k.dmg, k.push, k.stun, -dirx, -dirz, 'back'); return 'parry';
  }
  if (f.st === 'dodge' && f.t < DODGE_SAFE) { if (kind !== 'bus') { gain(f, 8); w.ev.push({ k: 'miss', i }); } return 'miss'; }
  if (f.st === 'block') {
    if (f.blockT <= (f.d.parry || PARRY) && kind !== 'bus' && kind !== 'back') {
      f.tap = 9;
      if (FAR[kind]) gain(f, 15);
      else { set(a, 'stun', 1.05); a.mv = null; gain(f, 22); w.freeze = .11; }
      w.ev.push({ k: 'parry', i }); return 'parry';
    }
    const soft = kind === 'light' || FAR[kind], part = kind === 'light' ? .1 : FAR[kind] ? .25 : .45; a.tempo = 0;
    f.hp = Math.max(0, f.hp - dmg * part); f.vx = dirx * push * .8; f.vz = dirz * push * .8;
    gain(f, 5); gain(a, 3); w.freeze = .03;
    // Ağır saldırı blok kırar.
    if (!soft) { set(f, 'hit', .5); f.mv = null; }
    w.ev.push({ k: soft ? 'block' : 'break', i, dmg: dmg * part });
    return 'block';
  }
  f.hp = Math.max(0, f.hp - dmg); gain(f, dmg * .75); if (kind === 'light' || kind === 'heavy') gain(a, dmg * 1.15);
  if (a.d.leech) a.hp = Math.min(a.d.hp, a.hp + dmg * a.d.leech); if (a.d.tempo) a.tempo = Math.min(5, a.tempo + 1); f.tempo = 0;
  if (src && src.slow) f.slow = src.slow; if (src && src.steal) { const n = Math.min(f.en, src.steal); f.en -= n; gain(a, n); }
  const armored = f.d.armor && f.st === 'heavy' && phase(f) === 'windup' && kind === 'light';
  if (!armored) { f.vx = dirx * push; f.vz = dirz * push; f.mv = null; f.sk = null; f.chain = 0; set(f, 'hit', stun); }
  w.freeze = kind === 'light' || (src && src.hits) || FAR[kind] ? .07 : .13;
  w.ev.push({ k: 'hit', i, dmg, kind, armored, shot: src && src.shot });
  return 'hit';
}

// input: { mx: sağ+, my: rakibe doğru+, block, press }
export function step(w, inputs, dt) {
  if (w.freeze > 0) { w.freeze -= dt; inputs.forEach((n, i) => { if (n.press) { w.f[i].buf = n.press; w.f[i].bufT = .25; } }); return; }
  if (!w.over) w.time = Math.max(0, w.time - dt);
  for (let i = 0; i < 2; i++) {
    const f = w.f[i], o = w.f[1 - i], n = inputs[i];
    f.t += dt; f.bufT -= dt; f.chain -= dt; f.blockT += dt; f.tap += dt; f.slow -= dt; f.buff -= dt; f.edge -= dt;
    if (isAttack(f)) f.t += dt * ((f.buff > 0 ? .28 : 0) + f.tempo * .03);
    f.mx = n.mx; f.my = n.my;
    if (n.press) { f.buf = n.press; f.bufT = .25; }
    if (f.bufT <= 0) f.buf = null;
    const ox = o.x - f.x, oz = o.z - f.z, dist = Math.hypot(ox, oz) || 1e-4;
    const turnable = f.st === 'idle' || f.st === 'block' || (isAttack(f) && phase(f) === 'windup') || (f.st === 'cast' && !f.hit) || (f.st === 'call' && f.t < BUS_CALL * .7);
    if (turnable) {
      let d = Math.atan2(ox, oz) + (f.st === 'idle' ? n.turn || 0 : 0) - f.face; d = Math.atan2(Math.sin(d), Math.cos(d));
      f.face += d * Math.min(1, dt * 14);
    }
    const fx = Math.sin(f.face), fz = Math.cos(f.face);
    if (w.over) { if (f.st !== 'ko' && f.st !== 'win') f.buf = null; }

    if (isAttack(f)) {
      const m = f.mv, p = phase(f);
      if (p === 'strike') {
        if (m.hits && f.hit && f.hitN < m.hits && f.t >= f.next) f.hit = false;
        if (dist > 1.25) { f.x += fx * m.lunge * dt; f.z += fz * m.lunge * dt; }
        if (!f.hit && reaches(f, o, m.range) && o.st !== 'ko' && !w.over) {
          f.hitN++; f.hit = !m.hits || f.hitN >= m.hits; const st = f.st === 'skill' ? 'skill' : f.st;
          if (hurt(w, 1 - i, m.dmg, m.push, m.stun, fx, fz, st, m) === 'miss') f.hit = true;
          if (f.mv && m.hits && !f.hit) { f.hit = true; f.next = f.t + m.a / m.hits * .9; }
        }
      } else if (p === 'recover') {
        if (!f.hit) { f.hit = true; f.tempo = 0; w.ev.push({ k: 'whiff', i }); }
        if (f.st === 'light' && f.combo < f.d.light.length - 1 && f.buf === 'light' && f.t > m.w + m.a + m.r * .45) { f.chain = .3; f.buf = null; begin(w, i, 'light'); }
        else if (f.t >= m.w + m.a + m.r) { f.chain = f.st === 'light' ? .25 : 0; f.mv = null; set(f, 'idle'); }
      }
    } else if (f.st === 'dodge') {
      const s = 9.5 * (1 - f.t / DODGE * .7); f.x += f.dx * s * dt; f.z += f.dz * s * dt;
      if (f.t >= f.dur) { set(f, 'idle'); if (f.id === 'sungur') f.edge = .5; }
    } else if (f.st === 'cast') {
      if (!f.hit && f.t >= f.sk.w) { f.hit = true; cast(w, i); }
      if (f.t >= f.dur) set(f, 'idle');
    } else if (f.st === 'counter') {
      if (f.hit && f.hitN === 0 && f.sk.v > 0) { f.hitN = 1; const dx = ox / dist, dz = oz / dist; w.shots.push({ ...f.sk, i, x: f.x + dx * .7, z: f.z + dz * .7, dx, dz, t: 0 }); w.ev.push({ k: 'counter', i }); }
      else if (f.t >= f.dur) set(f, 'idle');
    } else if (f.st === 'call') {
      if (!f.hit && f.t >= BUS_CALL) { f.hit = true; w.bus = { i, id: w.nextId++, x: f.x + fx, z: f.z + fz, dx: fx, dz: fz, face: f.face, t: 0, done: false, tried: false, carry: false, along: 0, side: 0, lane: 0, ghost: f.id === 'keloglan' }; w.ev.push({ k: 'bus', i }); }
      if (f.t >= f.dur) set(f, 'idle');
    } else if (f.st === 'hit' || f.st === 'stun') {
      if (f.t >= f.dur) set(f, 'idle');
    }
    if ((f.st === 'idle' || f.st === 'block') && !w.over) {
      if (f.buf) { const b = f.buf; f.buf = null; begin(w, i, b); }
      if (f.st === 'idle' || f.st === 'block') {
        if (n.block && f.st !== 'block') { set(f, 'block'); f.blockT = f.tap > PARRY_REST ? 0 : 1; f.tap = 0; }
        if (!n.block && f.st === 'block') set(f, 'idle');
        const l = Math.max(1, Math.hypot(n.mx, n.my)), s = f.d.speed * (f.slow > 0 ? .55 : 1) * (f.buff > 0 ? 1.25 : 1) * (f.st === 'block' ? .4 : n.my < -.3 ? .8 : 1) / l;
        f.x += (fx * n.my - fz * n.mx) * s * dt; f.z += (fz * n.my + fx * n.mx) * s * dt;
      }
    }
    f.x += f.vx * dt; f.z += f.vz * dt; const k = Math.exp(-dt * 7); f.vx *= k; f.vz *= k;
  }
  if (w.shots.length || w.rings.length || w.traps.length) fly(w, dt);
  const b = w.bus;
  if (b) {
    b.t += dt; const o = w.f[1 - b.i];
    if (!b.done) { b.x += b.dx * BUS_SPEED * dt; b.z += b.dz * BUS_SPEED * dt; }
    const rx = o.x - b.x, rz = o.z - b.z, along = rx * b.dx + rz * b.dz, side = Math.abs(rx * b.dz - rz * b.dx);
    if (!b.tried && !b.done && along < 1.5 && along > -1.5 && side < 1.25 && !w.over && !(o.st === 'dodge' && o.t < DODGE_SAFE)) {
      b.along = along; b.side = rx * b.dz - rz * b.dx; b.lane = b.side > .35 ? .62 : -.62;
      b.tried = true; b.carry = hurt(w, 1 - b.i, 14, 5, 1.2, b.dx, b.dz, 'bus') === 'hit' && o.hp > 0;
    }
    if (b.carry) {
      const left = LIMIT - Math.hypot(b.x + b.dx * 1.6, b.z + b.dz * 1.6), k = 1 - Math.exp(-dt * 14);
      b.along += ((left < 2.2 ? 1.6 : 1.05) - b.along) * k; b.side += (b.lane - b.side) * k;
      o.x = b.x + b.dx * b.along + b.dz * b.side; o.z = b.z + b.dz * b.along - b.dx * b.side;
    }
    if (!b.done && Math.hypot(b.x + b.dx * 1.6, b.z + b.dz * 1.6) >= LIMIT && b.x * b.dx + b.z * b.dz > 0) {
      b.done = true; b.t = 0; w.ev.push({ k: 'crash', i: b.i, hit: b.carry });
      if (b.carry && !w.over) hurt(w, 1 - b.i, 15, -3, .8, b.dx, b.dz, 'bus');
      b.carry = false;
    }
    if (b.done && b.t > .5) w.bus = null;
  }
  const [p, q] = w.f, sx = q.x - p.x, sz = q.z - p.z, sd = Math.hypot(sx, sz) || 1e-4, min = p.d.radius + q.d.radius;
  if (sd < min && p.st !== 'dodge' && q.st !== 'dodge') {
    const c = (min - sd) / 2 / sd; p.x -= sx * c; p.z -= sz * c; q.x += sx * c; q.z += sz * c;
  }
  for (const f of w.f) { const r = Math.hypot(f.x, f.z); if (r > LIMIT) { f.x *= LIMIT / r; f.z *= LIMIT / r; } }
  if (!w.over) {
    const dead = w.f.findIndex(f => f.hp <= 0);
    if (dead >= 0) finish(w, 1 - dead, 'ko');
    else if (w.time <= 0) {
      const r = p.hp / p.d.hp - q.hp / q.d.hp;
      finish(w, r === 0 ? -1 : r > 0 ? 0 : 1, 'time');
    }
  }
}
// Hurtbox gövde yarıçapıdır; hitbox önde uzanan, yarım genişliği .3 olan şerittir.
function reaches(f, o, range) {
  const fx = Math.sin(f.face), fz = Math.cos(f.face), x = o.x - f.x, z = o.z - f.z, along = x * fx + z * fz, side = Math.abs(x * fz - z * fx);
  return along > -.2 && along <= range && side <= .3 + o.d.radius;
}
function fly(w, dt) {
  for (const s of w.shots) {
    const o = w.f[1 - s.i], was = s.t; s.t += dt;
    if (s.fall) {
      if (was < -.35 && s.t >= -.35 || !s.set) { if (s.t < -.36) continue; s.set = true; s.x = o.x + (w.rnd() - .5) * 1.5; s.z = o.z + (w.rnd() - .5) * 1.5; s.t = Math.max(s.t, -.35); }
      if (s.t >= .15) { s.dead = true; w.ev.push({ k: 'splat', x: s.x, z: s.z, shot: s.shot }); const d = Math.hypot(o.x - s.x, o.z - s.z); if (d < s.rad && !w.over) hurt(w, 1 - s.i, s.dmg, s.push, s.stun, (o.x - s.x) / (d || 1), (o.z - s.z) / (d || 1), 'drop', s); }
      continue;
    }
    if (s.home) { const d = Math.hypot(o.x - s.x, o.z - s.z) || 1, k = Math.min(1, s.home * dt); s.dx += ((o.x - s.x) / d - s.dx) * k; s.dz += ((o.z - s.z) / d - s.dz) * k; const l = Math.hypot(s.dx, s.dz) || 1; s.dx /= l; s.dz /= l; }
    s.x += s.dx * s.v * dt; s.z += s.dz * s.v * dt;
    if (!w.over && !s.passed && Math.hypot(o.x - s.x, o.z - s.z) < s.rad + o.d.radius) {
      const r = hurt(w, 1 - s.i, s.dmg, s.push, s.stun, s.dx, s.dz, 'shot', s); if (r === 'miss') s.passed = true; else { s.dead = true; w.ev.push({ k: 'splat', x: s.x, z: s.z, shot: s.shot }); }
    }
    if (Math.hypot(s.x, s.z) > LIMIT + 1.5 || s.t > 3) s.dead = true;
  }
  for (const r of w.rings) {
    r.t += dt; if (r.t < 0) continue; if (!r.on) { r.on = true; w.ev.push({ k: 'pulse', i: r.i, dark: r.dark }); } r.r += r.v * dt; const o = w.f[1 - r.i], x = o.x - r.x, z = o.z - r.z, d = Math.hypot(x, z) || 1;
    if (!r.done && !w.over && d < r.r + o.d.radius) { r.done = true; hurt(w, 1 - r.i, r.dmg, r.push, r.stun, x / d, z / d, 'ring', r); }
    if (r.r >= r.max) r.dead = true;
  }
  for (const t of w.traps) { t.t += dt; const o = w.f[1 - t.i]; if (t.t > .4 && !w.over && o.st !== 'dodge' && Math.hypot(o.x - t.x, o.z - t.z) < .55) { t.dead = true; w.ev.push({ k: 'slip', i: 1 - t.i }); hurt(w, 1 - t.i, t.dmg, 2, t.stun, Math.sin(o.face), Math.cos(o.face), 'trap', t); } if (t.t > 9) t.dead = true; }
  for (const k of ['shots', 'rings', 'traps']) w[k] = w[k].filter(q => !q.dead);
}
function finish(w, win, why) {
  w.over = { win, why };
  w.f.forEach((f, i) => { f.mv = null; if (win < 0) set(f, 'idle'); else set(f, i === win ? 'win' : 'ko'); });
  w.ev.push({ k: 'over', win, why });
}
