import { SPRITES } from './sprites.js';

const HERO_IDS = ['keloglan', 'hoca', 'battal', 'attila'];
const ARENA_HALF = 7.6;
const FIGHTER_HEIGHT_M = 1.85;
const MAX_DPR = 2;

const HERO_THEME = {
  keloglan: { main: '#f3c65f', glow: 'rgba(243, 198, 95, 0.45)' },
  hoca:     { main: '#4fd1b5', glow: 'rgba(79, 209, 181, 0.45)' },
  battal:   { main: '#f08a4b', glow: 'rgba(240, 138, 75, 0.45)' },
  attila:   { main: '#e24c4b', glow: 'rgba(226, 76, 75, 0.45)' },
};

const ASSETS = {
  loaded: false,
  bg: null,
  sheets: Object.create(null),
};

function clamp(v, lo, hi) {
  return v < lo ? lo : v > hi ? hi : v;
}

function normHeroId(id) {
  if (typeof id === 'number') return HERO_IDS[id] || 'keloglan';
  const k = String(id || 'keloglan').toLowerCase();
  return SPRITES[k] ? k : 'keloglan';
}

function loadImage(src) {
  return new Promise((resolve) => {
    const img = new Image();
    img.decoding = 'async';
    img.onload = () => {
      if (typeof img.decode === 'function') {
        img.decode().then(() => resolve(img), () => resolve(img));
      } else {
        resolve(img);
      }
    };
    img.onerror = () => resolve(null);
    img.src = src;
  });
}

export async function loadAssets(onProgress) {
  if (ASSETS.loaded) {
    if (typeof onProgress === 'function') onProgress(1);
    return ASSETS;
  }

  const jobs = [{ key: '__bg__', src: 'img/bg.webp' }];
  const keys = Object.keys(SPRITES || {});
  for (let i = 0; i < keys.length; i++) {
    const k = keys[i];
    if (SPRITES[k] && SPRITES[k].sheet) {
      jobs.push({ key: k, src: SPRITES[k].sheet });
    }
  }

  let done = 0;
  const total = Math.max(1, jobs.length);
  if (typeof onProgress === 'function') onProgress(0);

  await Promise.all(
    jobs.map(async (job) => {
      const img = await loadImage(job.src);
      if (job.key === '__bg__') ASSETS.bg = img;
      else ASSETS.sheets[job.key] = img;
      done += 1;
      if (typeof onProgress === 'function') onProgress(done / total);
    })
  );

  ASSETS.loaded = true;
  if (typeof onProgress === 'function') onProgress(1);
  return ASSETS;
}

function selectAnimAndFrame(f, heroData, animState, clock) {
  const anims = heroData.anims;
  const st = f.st || 'idle';
  let name = 'idle';

  if (st === 'idle') {
    name = animState.walking ? 'walk' : 'idle';
  } else if (st === 'block') {
    name = 'block';
  } else if (st === 'light') {
    const c = clamp((f.combo | 0) + 1, 1, 3);
    name = 'light' + c;
  } else if (st === 'heavy') {
    name = 'heavy';
  } else if (st === 'dodge') {
    name = 'dodge';
  } else if (st === 'hit' || st === 'stun') {
    name = 'hit';
  } else if (st === 'ko') {
    name = 'fall';
  } else if (st === 'win') {
    name = 'win';
  } else if (st === 'skill' || st === 'cast' || st === 'counter' || st === 'call' || st === 'copy') {
    if (f.skKey && anims[f.skKey]) {
      name = f.skKey;
    } else if (st === 'call') {
      name = 'special';
    } else if (st === 'counter') {
      name = 's2';
    } else {
      name = 's1';
    }
  }

  const frames = (anims[name] && anims[name].length) ? anims[name] : (anims.idle || []);
  const N = frames.length;
  if (N === 0) return null;
  if (N === 1) return frames[0];

  const t = Math.max(0, f.t || 0);
  let idx = 0;

  if (name === 'idle') {
    idx = Math.floor(clock * 6.5) % N;
  } else if (name === 'walk') {
    const raw = Math.floor(animState.walkPhase) % N;
    idx = (raw + N) % N;
  } else if (st === 'stun') {
    const lo = Math.min(N - 1, Math.floor(N * 0.35));
    const hi = Math.min(N - 1, Math.floor(N * 0.7));
    idx = (Math.floor(clock * 7) % 2 === 0) ? lo : hi;
  } else if (f.mv && (f.mv.w > 0 || f.mv.a > 0 || f.mv.r > 0)) {
    // mv.w (hazirlik), mv.a (vurus), mv.r (toparlanma) fazlarini karelere esle
    const w = Math.max(0, f.mv.w || 0);
    const a = Math.max(0, f.mv.a || 0);
    const r = Math.max(0, f.mv.r || 0);
    let wCount = Math.max(1, Math.round(N * 0.36));
    let aCount = Math.max(1, Math.round(N * 0.28));
    if (wCount + aCount >= N) {
      wCount = Math.max(1, Math.floor((N - 1) * 0.55));
      aCount = Math.max(1, N - 1 - wCount);
    }
    const rCount = Math.max(1, N - wCount - aCount);

    if (t < w) {
      const u = w > 1e-4 ? clamp(t / w, 0, 0.999) : 0;
      idx = Math.floor(u * wCount);
    } else if (t < w + a) {
      const u = a > 1e-4 ? clamp((t - w) / a, 0, 0.999) : 0;
      idx = wCount + Math.floor(u * aCount);
    } else {
      const u = r > 1e-4 ? clamp((t - w - a) / r, 0, 0.999) : 0.999;
      idx = wCount + aCount + Math.floor(u * rCount);
    }
  } else if (st === 'ko') {
    const dur = f.dur > 0 ? f.dur : 0.78;
    const u = clamp(t / dur, 0, 1);
    idx = Math.min(N - 1, Math.floor(u * N));
  } else if (st === 'win') {
    const dur = f.dur > 0 ? f.dur : 1.35;
    const u = clamp(t / dur, 0, 1);
    idx = Math.min(N - 1, Math.floor(u * N));
  } else {
    const dur = f.dur > 0 ? f.dur : 0.45;
    const u = clamp(t / dur, 0, 0.999);
    idx = Math.floor(u * N);
  }

  return frames[clamp(idx, 0, N - 1)];
}

function shotPalette(shotName, ownerId) {
  const s = String(shotName || '').toLowerCase();
  if (s.includes('fire') || s.includes('ates') || s.includes('flame')) {
    return { core: '#fff2cc', mid: '#ff7b29', glow: 'rgba(255, 100, 30, 0.42)' };
  }
  if (s.includes('magic') || s.includes('tilsim') || s.includes('hoca') || s.includes('dua')) {
    return { core: '#e6fff9', mid: '#3de0be', glow: 'rgba(61, 224, 190, 0.42)' };
  }
  if (s.includes('stone') || s.includes('tas') || s.includes('pot') || s.includes('kazan')) {
    return { core: '#f4e4c8', mid: '#b68b52', glow: 'rgba(182, 139, 82, 0.36)' };
  }
  const theme = HERO_THEME[normHeroId(ownerId)] || HERO_THEME.keloglan;
  return { core: '#fff9e6', mid: theme.main, glow: theme.glow };
}

export function createRenderer(canvas) {
  const ctx = canvas.getContext('2d', { alpha: false });

  let W = 960;
  let H = 540;
  let dpr = 1;
  let clock = 0;

  const cam = { x: 0, span: 9.2, snapped: false };
  const shake = { mag: 0, time: 0, dur: 0.15, x: 0, y: 0 };

  // Dovuscu hareket/vurus takip durumu (2 dovuscu)
  const fState = [
    { prevX: null, walkPhase: 0, walkHold: 0, walking: false, recoilT: 0, recoilDir: 1, recoilAmp: 0, prevSt: 'idle' },
    { prevX: null, walkPhase: 0, walkHold: 0, walking: false, recoilT: 0, recoilDir: 1, recoilAmp: 0, prevSt: 'idle' },
  ];

  // Efekt havuzlari (dunya koordinatinda: x metre, y yerden yukseklik metre)
  let sparks = [];
  let blood = [];
  let stains = [];
  let dusts = [];
  let flashes = [];

  function resize() {
    const rect = canvas.getBoundingClientRect();
    const cw = canvas.clientWidth || rect.width || window.innerWidth || 960;
    const ch = canvas.clientHeight || rect.height || window.innerHeight || 540;
    dpr = Math.min(window.devicePixelRatio || 1, MAX_DPR);
    W = Math.max(1, cw);
    H = Math.max(1, ch);
    const pw = Math.max(1, Math.round(W * dpr));
    const ph = Math.max(1, Math.round(H * dpr));
    if (canvas.width !== pw || canvas.height !== ph) {
      canvas.width = pw;
      canvas.height = ph;
    }
  }

  let shade = {};
  function reset() {
    clock = 0;
    cam.x = 0;
    cam.span = 9.2;
    cam.snapped = false;
    shake.mag = 0;
    shake.time = 0;
    shake.x = 0;
    shake.y = 0;
    for (let i = 0; i < 2; i++) {
      fState[i].prevX = null;
      fState[i].walkPhase = 0;
      fState[i].walkHold = 0;
      fState[i].walking = false;
      fState[i].recoilT = 0;
      fState[i].recoilAmp = 0;
      fState[i].prevSt = 'idle';
    }
    sparks = [];
    blood = [];
    stains = [];
    dusts = [];
    flashes = [];
  }

  function addShake(mag, dur) {
    if (mag >= shake.mag * 0.7 || shake.time <= 0) {
      shake.mag = Math.max(shake.mag, mag);
      shake.dur = Math.max(0.08, dur);
      shake.time = shake.dur;
    }
  }

  function spawnSparks(wx, wy, dir, count, colorA, colorB, speedScale = 1) {
    for (let k = 0; k < count; k++) {
      if (sparks.length >= 90) sparks.shift();
      const spread = (Math.random() - 0.5) * 2.1;
      const spd = (3.2 + Math.random() * 6.5) * speedScale;
      const ang = (dir >= 0 ? 0 : Math.PI) + spread * 0.65 - 0.15;
      const life = 0.12 + Math.random() * 0.16;
      sparks.push({
        x: wx,
        y: wy,
        vx: Math.cos(ang) * spd,
        vy: Math.sin(ang) * spd + (Math.random() * 1.6),
        life,
        maxLife: life,
        color: k % 2 === 0 ? colorA : colorB,
        w: 1.4 + Math.random() * 1.4,
      });
    }
  }

  function spawnBlood(wx, wy, dir, count, heavy) {
    // Olculu, gercekci koyu kirmizi kan damlalari
    const palette = ['#8f0e16', '#b5151e', '#63080e'];
    for (let k = 0; k < count; k++) {
      if (blood.length >= 48) blood.shift();
      const spd = (heavy ? 2.4 : 1.7) + Math.random() * (heavy ? 3.8 : 2.6);
      const lift = 1.4 + Math.random() * (heavy ? 2.8 : 1.9);
      const life = 0.36 + Math.random() * 0.34;
      blood.push({
        x: wx + (Math.random() - 0.5) * 0.12,
        y: wy + (Math.random() - 0.5) * 0.18,
        vx: dir * spd + (Math.random() - 0.5) * 1.3,
        vy: lift,
        r: (heavy ? 2.1 : 1.6) + Math.random() * 1.8,
        life,
        maxLife: life,
        color: palette[k % palette.length],
      });
    }
  }

  function spawnDust(wx, dir, count) {
    for (let k = 0; k < count; k++) {
      if (dusts.length >= 36) dusts.shift();
      const life = 0.25 + Math.random() * 0.25;
      dusts.push({
        x: wx + (Math.random() - 0.5) * 0.25,
        y: 0.06 + Math.random() * 0.12,
        vx: -dir * (0.6 + Math.random() * 1.4) + (Math.random() - 0.5) * 0.5,
        vy: 0.4 + Math.random() * 0.9,
        r: 4 + Math.random() * 7,
        life,
        maxLife: life,
      });
    }
  }

  function spawnFlash(wx, wy, maxR, color, dur = 0.16, arcDir = 0) {
    if (flashes.length >= 16) flashes.shift();
    flashes.push({ x: wx, y: wy, maxR, color, t: 0, dur, arcDir });
  }

  function onEvent(ev, view) {
    if (!ev) return;
    const type = String(ev.type || ev.t || ev.k || ev.kind || ev.ev || ev.name || '').toLowerCase();
    const fArr = view && view.f;
    const vi = (ev.i === 0 || ev.i === 1) ? ev.i : 0;
    const ai = 1 - vi;
    const vf = fArr && fArr[vi];
    const af = fArr && fArr[ai];

    const vx = vf ? vf.x : 0;
    const dir = (vf && af && vf.x !== af.x)
      ? Math.sign(vf.x - af.x)
      : (vf ? -Math.sign(vf.face || 1) : 1);
    const hx = typeof ev.x === 'number' ? ev.x : (vx - dir * 0.22);
    const hy = 1.12 + (Math.random() - 0.5) * 0.22;

    if (type === 'hit' || type === 'hurt' || type === 'damage' || type === 'strike' || type === 'stun' || type === 'ko') {
      const dmg = Number(ev.dmg || ev.damage || 0);
      const isKo = type === 'ko';
      const isHeavy = isKo || type === 'stun' || !!ev.heavy || !!ev.special || dmg >= 14;

      addShake(isKo ? 14 : isHeavy ? 10 : 5.5, isKo ? 0.34 : isHeavy ? 0.22 : 0.13);
      fState[vi].recoilT = isHeavy ? 0.16 : 0.11;
      fState[vi].recoilDir = dir;
      fState[vi].recoilAmp = isHeavy ? 9 : 4.5;

      spawnSparks(hx, hy, dir, isKo ? 15 : isHeavy ? 11 : 7, '#fff6d6', '#ff9b3d', isHeavy ? 1.2 : 0.95);
      spawnBlood(hx, hy, dir, isKo ? 12 : isHeavy ? 9 : 5, isHeavy);
      spawnFlash(hx, hy, isKo ? 0.95 : isHeavy ? 0.72 : 0.48, '#ffd27d', isHeavy ? 0.18 : 0.13, 0);
    } else if (type === 'block' || type === 'guard') {
      addShake(3.6, 0.1);
      fState[vi].recoilT = 0.09;
      fState[vi].recoilDir = dir;
      fState[vi].recoilAmp = 3.5;

      spawnSparks(hx, hy, -dir, 7, '#e6f5ff', '#8bc8ff', 0.85);
      spawnFlash(hx, hy, 0.52, '#8ed0ff', 0.14, -dir);
    } else if (type === 'parry' || type === 'counter' || type === 'clash') {
      addShake(7.5, 0.18);
      spawnSparks(hx, hy, -dir, 14, '#ffffff', '#ffd966', 1.25);
      spawnFlash(hx, hy, 0.85, '#ffe07a', 0.2, 0);
    } else if (type === 'dodge' || type === 'dash') {
      const dDir = vf ? Math.sign(vf.face || 1) : 1;
      spawnDust(vx, dDir, 5);
    } else if (type === 'skill' || type === 'special' || type === 'cast' || type === 'call') {
      const theme = HERO_THEME[normHeroId(vf && vf.id)] || HERO_THEME.keloglan;
      spawnFlash(vx, 0.95, 0.85, theme.main, 0.24, 0);
      spawnDust(vx, vf ? Math.sign(vf.face || 1) : 1, 4);
    }
  }

  function updateParticles(dt) {
    // Sarsinti
    if (shake.time > 0) {
      shake.time = Math.max(0, shake.time - dt);
      const ratio = shake.dur > 0 ? (shake.time / shake.dur) : 0;
      const amp = shake.mag * ratio * ratio;
      shake.x = (Math.random() * 2 - 1) * amp;
      shake.y = (Math.random() * 2 - 1) * amp * 0.7;
      if (shake.time <= 0) {
        shake.mag = 0;
        shake.x = 0;
        shake.y = 0;
      }
    }

    // Kivilcimlar
    for (let i = sparks.length - 1; i >= 0; i--) {
      const p = sparks[i];
      p.life -= dt;
      if (p.life <= 0) {
        sparks.splice(i, 1);
        continue;
      }
      const drag = Math.exp(-5.5 * dt);
      p.vx *= drag;
      p.vy = p.vy * drag - 6.0 * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      if (p.y < 0.02) {
        p.y = 0.02;
        p.vy = Math.abs(p.vy) * 0.35;
      }
    }

    // Kan damlalari
    for (let i = blood.length - 1; i >= 0; i--) {
      const p = blood[i];
      p.life -= dt;
      if (p.life <= 0) {
        blood.splice(i, 1);
        continue;
      }
      p.vy -= 12.5 * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      if (p.y <= 0.01) {
        if (stains.length >= 18) stains.shift();
        stains.push({
          x: p.x,
          rx: 0.06 + Math.random() * 0.09,
          life: 4.0,
          maxLife: 4.0,
        });
        blood.splice(i, 1);
      }
    }

    // Yer lekeleri (kisa sureli, olculu)
    for (let i = stains.length - 1; i >= 0; i--) {
      stains[i].life -= dt;
      if (stains[i].life <= 0) stains.splice(i, 1);
    }

    // Toz bulutlari
    for (let i = dusts.length - 1; i >= 0; i--) {
      const p = dusts[i];
      p.life -= dt;
      if (p.life <= 0) {
        dusts.splice(i, 1);
        continue;
      }
      p.vx *= Math.exp(-3.5 * dt);
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.r += 16 * dt;
    }

    // Vurus halkalari
    for (let i = flashes.length - 1; i >= 0; i--) {
      flashes[i].t += dt;
      if (flashes[i].t >= flashes[i].dur) flashes.splice(i, 1);
    }
  }

  function updateFighters(view, dt) {
    if (!view || !view.f) return;
    for (let i = 0; i < 2; i++) {
      const f = view.f[i];
      const fs = fState[i];
      if (!f) continue;

      if (fs.recoilT > 0) fs.recoilT = Math.max(0, fs.recoilT - dt);

      if (fs.prevX !== null && dt > 1e-4) {
        const dx = f.x - fs.prevX;
        const speed = Math.abs(dx) / dt;
        if (f.st === 'idle' && speed > 0.28) {
          fs.walkHold = 0.08;
          const dir = (dx * (f.face || 1) >= 0) ? 1 : -1;
          fs.walkPhase += Math.abs(dx) * 3.1 * dir;
        } else {
          fs.walkHold = Math.max(0, fs.walkHold - dt);
        }
        fs.walking = f.st === 'idle' && fs.walkHold > 0;
      } else {
        fs.walking = false;
      }

      // Dodge girisinde hafif ayak tozu
      if (f.st === 'dodge' && fs.prevSt !== 'dodge') {
        spawnDust(f.x, Math.sign(f.face || 1), 4);
      }

      fs.prevX = f.x;
      fs.prevSt = f.st || 'idle';
    }
  }

  function drawBackground(camX, camSpan, groundY) {
    const bg = ASSETS.bg;
    if (bg && bg.naturalWidth > 0) {
      // Yakinlasmaya ve kamera kaymasina bagli yumusak Galata paralaksi
      const zoomNorm = clamp((13.5 - camSpan) / 6.3, 0, 1);
      const extraZoom = 1.07 + zoomNorm * 0.11;
      const baseScale = Math.max(W / bg.naturalWidth, H / bg.naturalHeight) * extraZoom;
      const dw = bg.naturalWidth * baseScale;
      const dh = bg.naturalHeight * baseScale;

      const maxPanPx = Math.max(0, (dw - W) * 0.5);
      const panRatio = clamp(camX / ARENA_HALF, -1, 1);
      const panX = -panRatio * Math.min(maxPanPx, W * 0.16);

      const dx = (W - dw) * 0.5 + panX + shake.x * 0.45;
      const dy = (H - dh) * 0.48 + shake.y * 0.45;
      ctx.drawImage(bg, dx, dy, dw, dh);
    } else {
      // Yedek duz gece/gunbatimi Galata gecisi (bg.webp yuklenemezse)
      const grad = ctx.createLinearGradient(0, 0, 0, H);
      grad.addColorStop(0, '#1e2738');
      grad.addColorStop(0.58, '#4a3a45');
      grad.addColorStop(0.8, '#2d262b');
      grad.addColorStop(1, '#181519');
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, W, H);
    }

    // Zemin derinligi ve dovusculeri one cikaran hafif alt golgelendirme
    const key = W + 'x' + H;
    if (shade.key !== key) {
    const floorGrad = ctx.createLinearGradient(0, groundY - H * 0.08, 0, H);
    floorGrad.addColorStop(0, 'rgba(14, 10, 12, 0)');
    floorGrad.addColorStop(0.45, 'rgba(14, 10, 12, 0.24)');
    floorGrad.addColorStop(1, 'rgba(10, 8, 10, 0.58)');

    // Hafif sinematik kenar vinyeti
    const vig = ctx.createRadialGradient(W * 0.5, H * 0.48, Math.min(W, H) * 0.34, W * 0.5, H * 0.5, Math.max(W, H) * 0.72);
    vig.addColorStop(0, 'rgba(0,0,0,0)');
    vig.addColorStop(1, 'rgba(0,0,0,0.34)');
    shade = { key, floorGrad, vig }; // her karede yeniden yaratılmasın
    }
    ctx.fillStyle = shade.floorGrad;
    ctx.fillRect(0, groundY - H * 0.08, W, H - (groundY - H * 0.08));
    ctx.fillStyle = shade.vig;
    ctx.fillRect(0, 0, W, H);
  }

  function drawArenaBounds(worldToX, groundY, ppm) {
    // Kose sinirlarina (±7.6 m) yaklasinca ince sicak sinir isigi
    const edges = [-ARENA_HALF, ARENA_HALF];
    for (let i = 0; i < 2; i++) {
      const sx = worldToX(edges[i]);
      if (sx < -40 || sx > W + 40) continue;
      const g = ctx.createLinearGradient(sx, groundY - ppm * 2.1, sx, groundY + 14);
      g.addColorStop(0, 'rgba(255, 200, 120, 0)');
      g.addColorStop(0.75, 'rgba(255, 200, 120, 0.16)');
      g.addColorStop(1, 'rgba(255, 200, 120, 0)');
      ctx.strokeStyle = g;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(sx, groundY - ppm * 2.1);
      ctx.lineTo(sx, groundY + 14);
      ctx.stroke();
    }
  }

  function drawGroundShadow(sx, sy, rx, ry, alpha = 0.46) {
    ctx.save();
    ctx.translate(sx, sy);
    ctx.scale(1, ry / Math.max(1, rx));
    const g = ctx.createRadialGradient(0, 0, rx * 0.12, 0, 0, rx);
    g.addColorStop(0, `rgba(8, 5, 6, ${alpha})`);
    g.addColorStop(0.62, `rgba(8, 5, 6, ${alpha * 0.55})`);
    g.addColorStop(1, 'rgba(8, 5, 6, 0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(0, 0, rx, 0, Math.PI * 2);
    ctx.fill();
    ctx.restore();
  }

  function drawRings(rings, worldToX, groundY, ppm, view) {
    if (!rings || !rings.length) return;
    for (let k = 0; k < rings.length; k++) {
      const ring = rings[k];
      const sx = worldToX(ring.x);
      const rx = Math.max(8, (ring.r || 0.5) * ppm);
      const ry = rx * 0.24;
      const owner = view && view.f && view.f[ring.i];
      const theme = HERO_THEME[normHeroId(owner && owner.id)] || HERO_THEME.keloglan;

      ctx.save();
      ctx.translate(sx, groundY + shake.y);

      // Yumusak zemin isiltisi
      ctx.save();
      ctx.scale(1, ry / rx);
      const fillG = ctx.createRadialGradient(0, 0, rx * 0.58, 0, 0, rx);
      fillG.addColorStop(0, 'rgba(255, 255, 255, 0)');
      fillG.addColorStop(0.84, theme.glow);
      fillG.addColorStop(1, 'rgba(255, 255, 255, 0)');
      ctx.fillStyle = fillG;
      ctx.beginPath();
      ctx.arc(0, 0, rx, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      // Keskin dis halka
      ctx.strokeStyle = theme.main;
      ctx.globalAlpha = 0.85;
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
      ctx.stroke();

      // Ince ic halka
      ctx.strokeStyle = '#ffffff';
      ctx.globalAlpha = 0.45;
      ctx.lineWidth = 1.2;
      ctx.beginPath();
      ctx.ellipse(0, 0, rx * 0.88, ry * 0.88, 0, 0, Math.PI * 2);
      ctx.stroke();

      ctx.restore();
    }
  }

  function drawFighter(f, idx, view, mirror, worldToX, groundY, ppm) {
    const heroId = normHeroId(f.id);
    const heroData = SPRITES[heroId];
    const sheet = ASSETS.sheets[heroId];
    const fs = fState[idx];

    const sx = worldToX(f.x);
    const sy = groundY + shake.y;
    const standPx = FIGHTER_HEIGHT_M * ppm;

    // Golge (yerde)
    const isKo = f.st === 'ko';
    const isDodge = f.st === 'dodge';
    const shadowRx = standPx * (isKo ? 0.38 : isDodge ? 0.28 : 0.22);
    const shadowRy = standPx * 0.052;
    drawGroundShadow(sx, sy + 2, shadowRx, shadowRy, isKo ? 0.38 : 0.5);

    // Ayni kahraman secildiyse ayaklarin altinda cok ince ayirt edici zemin halkasi
    if (view.f[0] && view.f[1] && normHeroId(view.f[0].id) === normHeroId(view.f[1].id)) {
      const isMe = idx === (view.me || 0);
      ctx.save();
      ctx.strokeStyle = isMe ? 'rgba(255, 218, 120, 0.55)' : 'rgba(235, 92, 92, 0.5)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.ellipse(sx, sy + 2, shadowRx * 1.05, shadowRy * 1.12, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // Ozel hamle / karsi saldiri alt isiltisi
    if (f.st === 'counter' || ((f.st === 'skill' || f.st === 'call' || f.st === 'cast') && f.skKey === 'special')) {
      const theme = HERO_THEME[heroId] || HERO_THEME.keloglan;
      ctx.save();
      ctx.strokeStyle = theme.main;
      ctx.globalAlpha = 0.5 + 0.25 * Math.sin(clock * 18);
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.ellipse(sx, sy + 2, shadowRx * 1.35, shadowRy * 1.4, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // Karakter cizimi: YALNIZCA sprite sayfasindan (kodla karakter cizilmez)
    if (!heroData || !sheet || !sheet.naturalWidth) return;
    const frame = selectAnimAndFrame(f, heroData, fs, clock);
    if (!frame) return;

    const [fx, fy, fw, fh, ax, ay] = frame;
    const scale = standPx / Math.max(1, heroData.h || 300);
    const visFace = ((f.face >= 0 ? 1 : -1) * mirror) >= 0 ? 1 : -1;

    // Vurus tepmesi ve sersemlik hafif titresimi
    let jx = 0;
    if (fs.recoilT > 0) {
      const decay = fs.recoilT / 0.16;
      jx += fs.recoilDir * mirror * fs.recoilAmp * decay + (Math.random() - 0.5) * 4 * decay;
    }
    if (f.st === 'stun') {
      jx += Math.sin(clock * 32) * 2.5;
    }

    ctx.save();
    ctx.translate(sx + jx, sy);
    if (visFace < 0) ctx.scale(-1, 1);
    if (isDodge) ctx.globalAlpha = 0.88;
    ctx.drawImage(
      sheet,
      fx, fy, fw, fh,
      -ax * scale, -ay * scale,
      fw * scale, fh * scale
    );
    ctx.restore();

    // Blok kalkan pariltisi
    if (f.st === 'block') {
      ctx.save();
      ctx.translate(sx + visFace * standPx * 0.22, sy - standPx * 0.56);
      ctx.strokeStyle = 'rgba(160, 218, 255, 0.58)';
      ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.arc(0, 0, standPx * 0.22, visFace > 0 ? -0.9 : Math.PI - 0.9, visFace > 0 ? 0.9 : Math.PI + 0.9);
      ctx.stroke();
      ctx.restore();
    }

    // Sersemlik (stun) bas ustu ince yildiz halkasi
    if (f.st === 'stun') {
      const cy = sy - standPx * 1.06;
      ctx.save();
      for (let s = 0; s < 3; s++) {
        const ang = clock * 5.2 + (s * Math.PI * 2) / 3;
        const px = sx + Math.cos(ang) * standPx * 0.14;
        const py = cy + Math.sin(ang) * standPx * 0.035;
        ctx.fillStyle = '#ffe57f';
        ctx.beginPath();
        ctx.arc(px, py, 2.8, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }
  }

  function drawShots(shots, view, mirror, worldToX, worldToY, groundY, ppm) {
    if (!shots || !shots.length) return;
    for (let k = 0; k < shots.length; k++) {
      const s = shots[k];
      const owner = view && view.f && view.f[s.i];
      const pal = shotPalette(s.shot, owner && owner.id);

      // Yukseklik hesabi (yatay mermi veya yukaridan dusen cisim)
      let wy = 1.12;
      if (typeof s.fall === 'boolean') {
        wy = s.fall ? Math.max(0.22, 3.6 - (s.t || 0) * 4.8) : 1.12;
      } else if (typeof s.fall === 'number' && s.fall > 0) {
        wy = clamp(0.28 + s.fall, 0.25, 4.4);
      }

      const sx = worldToX(s.x);
      const sy = worldToY(wy);
      const radius = clamp(ppm * 0.16, 7, 18);
      const dir = owner ? Math.sign(owner.face || 1) * mirror : mirror;

      // Yer golgesi
      drawGroundShadow(sx, groundY + shake.y, radius * 1.05, radius * 0.28, 0.3);

      ctx.save();
      ctx.translate(sx, sy);

      // Hareket izi
      const trailLen = radius * 3.1;
      const trailG = s.fall
        ? ctx.createLinearGradient(0, -trailLen, 0, 0)
        : ctx.createLinearGradient(-dir * trailLen, 0, 0, 0);
      trailG.addColorStop(0, 'rgba(255,255,255,0)');
      trailG.addColorStop(1, pal.glow);
      ctx.strokeStyle = trailG;
      ctx.lineWidth = radius * 1.05;
      ctx.lineCap = 'round';
      ctx.beginPath();
      if (s.fall) {
        ctx.moveTo(0, -trailLen);
        ctx.lineTo(0, 0);
      } else {
        ctx.moveTo(-dir * trailLen, 0);
        ctx.lineTo(0, 0);
      }
      ctx.stroke();

      // Dis hale
      const glowG = ctx.createRadialGradient(0, 0, radius * 0.15, 0, 0, radius * 1.8);
      glowG.addColorStop(0, pal.core);
      glowG.addColorStop(0.45, pal.mid);
      glowG.addColorStop(1, 'rgba(0,0,0,0)');
      ctx.fillStyle = glowG;
      ctx.beginPath();
      ctx.arc(0, 0, radius * 1.8, 0, Math.PI * 2);
      ctx.fill();

      // Parlak cekirdek + donen cizgi
      ctx.fillStyle = pal.core;
      ctx.beginPath();
      ctx.arc(0, 0, radius * 0.55, 0, Math.PI * 2);
      ctx.fill();

      ctx.rotate(clock * 12 * (dir || 1));
      ctx.strokeStyle = pal.core;
      ctx.globalAlpha = 0.7;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(0, 0, radius * 0.95, 0, Math.PI * 1.25);
      ctx.stroke();

      ctx.restore();
    }
  }

  function drawBus(bus, mirror, worldToX, groundY, ppm) {
    if (!bus) return;
    const sx = worldToX(bus.x);
    const sy = groundY + shake.y;
    const visDir = ((bus.dx || 1) * mirror) >= 0 ? 1 : -1;

    const bw = ppm * 4.2;
    const bh = ppm * 2.05;
    const wheelR = bh * 0.16;

    // Genis zemin golgesi
    drawGroundShadow(sx, sy + 4, bw * 0.56, bh * 0.11, 0.52);

    ctx.save();
    ctx.translate(sx, sy);
    if (visDir < 0) ctx.scale(-1, 1);

    // Far isik huzmesi
    const beamG = ctx.createLinearGradient(bw * 0.48, -bh * 0.25, bw * 1.15, -bh * 0.15);
    beamG.addColorStop(0, 'rgba(255, 240, 170, 0.52)');
    beamG.addColorStop(1, 'rgba(255, 240, 170, 0)');
    ctx.fillStyle = beamG;
    ctx.beginPath();
    ctx.moveTo(bw * 0.48, -bh * 0.34);
    ctx.lineTo(bw * 1.15, -bh * 0.55);
    ctx.lineTo(bw * 1.15, 0);
    ctx.lineTo(bw * 0.48, -bh * 0.14);
    ctx.closePath();
    ctx.fill();

    // Arka hiz cizgileri
    ctx.strokeStyle = 'rgba(255, 232, 185, 0.36)';
    ctx.lineWidth = 2.2;
    for (let l = 0; l < 4; l++) {
      const ly = -bh * (0.24 + l * 0.21);
      const lx = -bw * (0.54 + ((clock * 8 + l * 0.37) % 0.45));
      ctx.beginPath();
      ctx.moveTo(lx, ly);
      ctx.lineTo(lx - bw * 0.28, ly);
      ctx.stroke();
    }

    // Govde (sade stilize Istanbul otobusu efekti)
    const bodyY = -bh - wheelR * 0.35;
    const r = Math.max(4, bh * 0.1);
    ctx.fillStyle = '#d93829';
    ctx.beginPath();
    ctx.roundRect(-bw * 0.5, bodyY, bw, bh, [r, r * 1.3, r * 0.5, r * 0.5]);
    ctx.fill();

    // Alt krem/sari serit
    ctx.fillStyle = '#f2c14e';
    ctx.fillRect(-bw * 0.49, bodyY + bh * 0.62, bw * 0.98, bh * 0.14);

    // Pencereler
    ctx.fillStyle = 'rgba(245, 238, 210, 0.85)';
    const winW = bw * 0.15;
    const winH = bh * 0.33;
    const winY = bodyY + bh * 0.16;
    for (let w = 0; w < 4; w++) {
      ctx.fillRect(-bw * 0.44 + w * (winW + bw * 0.03), winY, winW, winH);
    }
    // On cam
    ctx.fillStyle = 'rgba(210, 238, 255, 0.88)';
    ctx.fillRect(bw * 0.3, winY, bw * 0.18, winH * 1.15);

    // Far
    ctx.fillStyle = '#fff9cc';
    ctx.beginPath();
    ctx.arc(bw * 0.47, bodyY + bh * 0.78, Math.max(3, bh * 0.065), 0, Math.PI * 2);
    ctx.fill();

    // Tekerlekler
    const wxList = [-bw * 0.3, bw * 0.3];
    for (let t = 0; t < 2; t++) {
      const wx = wxList[t];
      ctx.fillStyle = '#1b1a1e';
      ctx.beginPath();
      ctx.arc(wx, -wheelR, wheelR, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#8b8a94';
      ctx.beginPath();
      ctx.arc(wx, -wheelR, wheelR * 0.45, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.restore();
  }

  function drawEffects(mirror, worldToX, worldToY, groundY, ppm) {
    // 1) Olculu yer kan lekeleri
    for (let i = 0; i < stains.length; i++) {
      const s = stains[i];
      const a = clamp(s.life / s.maxLife, 0, 1) * 0.55;
      const sx = worldToX(s.x);
      const rx = Math.max(2.5, s.rx * ppm);
      ctx.fillStyle = `rgba(110, 10, 16, ${a})`;
      ctx.beginPath();
      ctx.ellipse(sx, groundY + shake.y + 1, rx, rx * 0.28, 0, 0, Math.PI * 2);
      ctx.fill();
    }

    // 2) Ayak tozlari
    for (let i = 0; i < dusts.length; i++) {
      const p = dusts[i];
      const a = clamp(p.life / p.maxLife, 0, 1) * 0.34;
      ctx.fillStyle = `rgba(218, 202, 178, ${a})`;
      ctx.beginPath();
      ctx.arc(worldToX(p.x), worldToY(p.y), p.r, 0, Math.PI * 2);
      ctx.fill();
    }

    // 3) Vurus parilti halkalari
    for (let i = 0; i < flashes.length; i++) {
      const f = flashes[i];
      const u = clamp(f.t / f.dur, 0, 1);
      const r = (0.14 + f.maxR * (1 - (1 - u) * (1 - u))) * ppm;
      const sx = worldToX(f.x);
      const sy = worldToY(f.y);
      ctx.save();
      ctx.globalAlpha = (1 - u) * 0.82;
      ctx.strokeStyle = f.color;
      ctx.lineWidth = Math.max(1.2, (1 - u) * 4.5);
      ctx.beginPath();
      if (f.arcDir) {
        const d = f.arcDir * mirror;
        const base = d > 0 ? 0 : Math.PI;
        ctx.arc(sx, sy, r, base - 0.95, base + 0.95);
      } else {
        ctx.arc(sx, sy, r, 0, Math.PI * 2);
      }
      ctx.stroke();
      ctx.restore();
    }

    // 4) Kan damlalari
    for (let i = 0; i < blood.length; i++) {
      const p = blood[i];
      const a = clamp(p.life / p.maxLife, 0, 1);
      const sx = worldToX(p.x);
      const sy = worldToY(p.y);
      ctx.save();
      ctx.globalAlpha = a * 0.92;
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(sx, sy, p.r, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // 5) Kivilcimlar
    ctx.save();
    ctx.lineCap = 'round';
    for (let i = 0; i < sparks.length; i++) {
      const p = sparks[i];
      const a = clamp(p.life / p.maxLife, 0, 1);
      const sx = worldToX(p.x);
      const sy = worldToY(p.y);
      const tx = sx - p.vx * mirror * ppm * 0.026;
      const ty = sy + p.vy * ppm * 0.026;
      ctx.globalAlpha = a;
      ctx.strokeStyle = p.color;
      ctx.lineWidth = p.w * (0.4 + 0.6 * a);
      ctx.beginPath();
      ctx.moveTo(tx, ty);
      ctx.lineTo(sx, sy);
      ctx.stroke();
    }
    ctx.restore();
  }

  function draw(view, dtRaw) {
    const dt = clamp(Number.isFinite(dtRaw) ? dtRaw : 1 / 60, 0, 0.05);
    clock += dt;

    if (W <= 1 || H <= 1) resize();

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';

    if (!view || !view.f || view.f.length < 2 || !Number.isFinite(view.f[0]?.x) || !Number.isFinite(view.f[1]?.x)) {
      reset();
      drawBackground(0, 9.2, H * 0.84);
      return;
    }

    updateFighters(view, dt);
    updateParticles(dt);

    const mirror = view.me === 1 ? -1 : 1;
    const f0 = view.f[0];
    const f1 = view.f[1];
    const mx0 = f0.x * mirror;
    const mx1 = f1.x * mirror;

    // Yandan kamera: iki dovuscuyu ortalar, yakinken hafif yakinlasir
    const dist = Math.abs(mx1 - mx0);
    const targetSpan = clamp(Math.max(7.2, dist + 4.3), 7.2, 14.4);
    const maxPan = Math.max(0, ARENA_HALF + 0.7 - targetSpan * 0.5);
    const targetX = clamp((mx0 + mx1) * 0.5, -maxPan, maxPan);

    if (!cam.snapped) {
      cam.x = targetX;
      cam.span = targetSpan;
      cam.snapped = true;
    } else {
      const k = 1 - Math.exp(-8.5 * dt);
      cam.x += (targetX - cam.x) * k;
      cam.span += (targetSpan - cam.span) * k;
    }

    const small = H < 520; // telefon: ayaklar alttaki düğmelerin üstünde kalsın
    const maxPpmByHeight = (H * (small ? 0.52 : 0.56)) / FIGHTER_HEIGHT_M;
    const ppm = Math.min(W / cam.span, maxPpmByHeight);
    const groundY = H * (small ? 0.74 : 0.84);

    const worldToX = (wx) => W * 0.5 + (wx * mirror - cam.x) * ppm + shake.x;
    const worldToY = (wy) => groundY - wy * ppm + shake.y;

    // 1) Galata arka plani
    drawBackground(cam.x, cam.span, groundY);
    drawArenaBounds(worldToX, groundY, ppm);

    // 2) Zemin halkalari (rings)
    drawRings(view.rings, worldToX, groundY, ppm, view);

    // 3) Dovusculer (saldiran/hareketli olan one gelsin, KO olan arkada kalsin)
    const order = (f0.st === 'ko' && f1.st !== 'ko')
      ? [0, 1]
      : (f1.st === 'ko' && f0.st !== 'ko')
        ? [1, 0]
        : (f0.st === 'light' || f0.st === 'heavy' || f0.st === 'skill' || f0.st === 'special')
          ? [1, 0]
          : [0, 1];

    for (let i = 0; i < 2; i++) {
      const idx = order[i];
      drawFighter(view.f[idx], idx, view, mirror, worldToX, groundY, ppm);
    }

    // 4) Mermiler (shots)
    drawShots(view.shots, view, mirror, worldToX, worldToY, groundY, ppm);

    // 5) Otobus (bus)
    if (view.bus) {
      drawBus(view.bus, mirror, worldToX, groundY, ppm);
    }

    // 6) Vurus efektleri (kivilcim, olculu kan, toz, parilti)
    drawEffects(mirror, worldToX, worldToY, groundY, ppm);
  }

  resize();

  return {
    resize,
    draw,
    onEvent,
    reset,
  };
}
