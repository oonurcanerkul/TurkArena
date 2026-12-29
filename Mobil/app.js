import { FIGHTERS, makeWorld, step } from './combat.js';
import { makeAI } from './ai.js';
import { loadAssets, createRenderer } from './render.js';
import { createTransport, makeCode } from './net.js';

const $ = id => document.getElementById(id);
const menu = $('menu'), game = $('game'), canvas = $('arena');
const heroIds = ['keloglan', 'hoca', 'battal', 'attila'];
const heroNames = { keloglan: 'Keloğlan', hoca: 'Nasreddin Hoca', battal: 'Battal Gazi', attila: 'Attila' };

let selected = 'keloglan', renderer, assetsReady = false, raf = 0, lastFrame = 0;
let mode = 'menu', me = 0, world = null, transport = null, code = '', role = '';
let ai = null, aiLevel = 'cirak';
let local = { mx: 0, my: 0, block: false, press: null };
let seq = 0, sentPresses = [], seenPress = 0, eventSeq = 0, remoteEventSeq = 0;
let scores = [0, 0], round = 1, roundPause = 0, matchDone = false;
let toastTimer = 0, muted = false, audio = null, sounds = new Map(), prevOver = false;
let guestState = null, guestInput = { mx: 0, my: 0, block: false, press: null };
let peerSeen = 0, inviteTimer = 0, lastSent = 0, accumulator = 0;
let guestPeer = null, guestLost = false, joinTimer = 0, roomSeq = 0;
let rematchSeq = 0, seenRematch = 0;
let eventQueue = [], guestQueue = [], guestFrom = '';
let smooth = null, guestWasOver = false;

const assetsProgress = loadAssets(() => {}).then(() => { assetsReady = true; }).catch(() => { assetsReady = true; });

function makeHeroCards() {
  const root = $('heroes');
  root.replaceChildren();
  for (const id of heroIds) {
    const b = document.createElement('button');
    b.className = 'hero-card' + (id === selected ? ' selected' : '');
    b.type = 'button';
    b.dataset.hero = id;
    const img = document.createElement('img');
    img.alt = '';
    img.src = `./img/yuz_${id}.webp`;
    img.onerror = () => { img.removeAttribute('src'); img.classList.add('no-portrait'); };
    const label = document.createElement('span');
    label.textContent = heroNames[id];
    b.append(img, label);
    b.addEventListener('click', () => { selected = id; makeHeroCards(); });
    root.append(b);
  }
}
makeHeroCards();

function status(text) { $('menuStatus').textContent = text || ''; }
function toast(text, duration = 2200) {
  const el = $('toast');
  el.textContent = text;
  el.classList.remove('hidden');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.add('hidden'), duration);
}
function showGame() { menu.classList.add('hidden'); game.classList.remove('hidden'); resize(); }
function clearMatchState() {
  seq = seenPress = eventSeq = remoteEventSeq = 0;
  sentPresses = [];
  eventQueue = [];
  guestState = null;
  smooth = null; guestWasOver = false;
  guestInput = { mx: 0, my: 0, block: false, press: null };
  guestQueue = []; guestFrom = '';
  guestPeer = null;
  guestLost = false;
  rematchSeq = seenRematch = 0;
  peerSeen = 0;
  accumulator = 0;
  prevOver = false;
  roundPause = 0;
}
function backToMenu() {
  if (joinTimer) clearTimeout(joinTimer);
  if (transport) transport.leave();
  transport = null;
  clearMatchState();
  mode = 'menu'; code = ''; role = ''; world = null; ai = null;
  $('rematch').classList.add('hidden');
  $('backMenu').classList.add('hidden');
  $('connection').textContent = 'Bağlantı bekleniyor';
  game.classList.add('hidden');
  menu.classList.remove('hidden');
  status('');
}
const turned = () => innerHeight > innerWidth;
function resize() {
  game.classList.toggle('turned', turned()); // dik tutulan ya da dönmesi kilitli telefonda oyun yan çizilir
  if (!renderer) renderer = createRenderer(canvas);
  renderer.resize();
}
window.addEventListener('resize', resize, { passive: true });
window.addEventListener('orientationchange', resize, { passive: true });

function audioStart() {
  if (muted) return;
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx) return;
  if (!audio) {
    try {
      audio = new Ctx();
      for (const name of ['hit','hithv','kesik','kalkan','block','parry','aci','cheer','davul','zafer']) {
        fetch(`./snd/${name}.mp3`).then(r => r.ok ? r.arrayBuffer() : null).then(b => b && audio.decodeAudioData(b)).then(buf => { if (buf) sounds.set(name, buf); }).catch(() => {});
      }
    } catch { audio = null; }
  }
  if (audio && audio.state !== 'running') audio.resume().catch(() => {});
}
function sound(name) {
  if (muted || !audio || !sounds.has(name)) return;
  try { const s = audio.createBufferSource(); s.buffer = sounds.get(name); s.connect(audio.destination); s.start(); } catch {}
}
$('soundToggle').addEventListener('click', () => {
  muted = !muted;
  $('soundToggle').textContent = muted ? 'Ses kapalı' : 'Ses açık';
  $('soundToggle').setAttribute('aria-label', muted ? 'Sesi aç' : 'Sesi kapat');
  if (!muted) audioStart();
});
const soundMap = { hit: 'hit', break: 'hithv', whiff: 'kesik', block: 'block', parry: 'parry', counter: 'parry', skill: 'davul', cast: 'davul', splat: 'aci', crash: 'hithv', over: 'zafer', miss: 'kesik', bus: 'davul' };
function handleEvents(events, view) {
  for (const ev of events || []) {
    renderer?.onEvent(ev, view);
    const snd = soundMap[ev.k];
    if (snd) sound(snd);
  }
}
const skillNames = { battal: { s1: 'Kalkan duvarı', s2: 'Kale yaran', special: 'Aşkar hücumu' }, attila: { s1: 'Kırbaç', s2: 'Bozkır fırtınası', special: "Tanrı'nın gazabı" } }; // combat.js'te adı olmayanlar
function heroCostLabels(id) {
  for (const k of ['s1','s2','special']) {
    const node = $(`cost-${k}`);
    const name = FIGHTERS[id][k].name || skillNames[id]?.[k];
    if (node?.previousElementSibling && name) node.previousElementSibling.textContent = name;
    if (node) node.textContent = `${FIGHTERS[id][k].cost} takat`;
  }
}
function setupWorld(a, b) {
  world = makeWorld(a, b);
  prevOver = false;
  roundPause = 0;
  heroCostLabels(a);
  handleEvents([{ k: 'roundStart', round }], getView(world));
  renderHud();
}
function startAI(id, level) {
  resetTransport();
  clearMatchState();
  mode = 'ai'; me = 0; role = ''; code = ''; aiLevel = level;
  scores = [0, 0]; round = 1; matchDone = false; ai = makeAI(level);
  setupWorld(id, heroIds.filter(x => x !== id)[Math.random() * 3 | 0]);
  showGame();
  $('backMenu').classList.remove('hidden');
  toast(turned() ? 'Telefonu yan çevir' : 'Er meydanı hazır', 1800);
  startLoop();
}
function resetTransport() {
  if (joinTimer) clearTimeout(joinTimer);
  if (transport) transport.leave();
  transport = null;
}
function startOnline(id, newRole, roomCode) {
  resetTransport();
  clearMatchState();
  mode = 'online'; role = newRole; me = newRole === 'host' ? 0 : 1; code = roomCode;
  scores = [0, 0]; round = 1; matchDone = false;
  inviteTimer = performance.now();
  roomSeq++;
  if (newRole === 'host') world = null;
  transport = createTransport({ code, role, id: `${Math.random().toString(36).slice(2)}-${Date.now()}` });
  transport.onPeer(onNetwork);
  showGame();
  $('backMenu').classList.remove('hidden');
  $('rematch').classList.add('hidden');
  $('connection').textContent = newRole === 'host' ? `Oda ${code} · rakip bekleniyor` : `Oda ${code} · bağlanıyor`;
  if (newRole === 'host') toast(`Oda kodu: ${code}`, 600000);
  if (newRole === 'guest') {
    toast(turned() ? 'Telefonu yan çevir' : 'Odaya bağlanılıyor', 4000);
    publishGuest();
    joinTimer = setTimeout(() => {
      if (mode === 'online' && role === 'guest' && !guestState) {
        toast('Bu kodda oda bulunamadı', 6000);
        $('connection').textContent = 'Bu kodda oda bulunamadı';
      }
    }, 8000);
  }
  startLoop();
}
function publishGuest() {
  if (mode !== 'online' || role !== 'guest' || !transport) return;
  transport.send({
    hero: selected,
    input: { mx: local.mx, my: local.my, block: local.block },
    presses: sentPresses,
    rematch: rematchSeq
  });
}
function onNetwork(m) {
  if (!m) return;
  if (m.kind === 'unavailable') {
    toast(m.text || 'Oda bağlantısı kullanılamıyor.', 6000);
    $('connection').textContent = 'Eş zamanlı oda yok';
    return;
  }
  if (m.kind === 'error') { toast(m.text || 'Bağlantı kurulamadı.', 4000); return; }

  if (m.kind === 'peers') {
    const list = m.peers || [];
    if (role === 'host') {
      const p = guestPeer ? list.find(x => x.peer === guestPeer) : list.find(x => !x.presence?.full && !x.presence?.lock);
      if (p) {
        if (!guestPeer) guestPeer = p.peer;
        peerSeen = performance.now();
        guestLost = false;
        acceptGuestInput(p.presence);
      } else if (guestPeer) handlePeerGone();
    } else {
      const p = list.find(x => x.presence?.role === 'host');
      if (p) {
        peerSeen = performance.now();
        acceptState(p.presence);
      }
    }
    return;
  }
  if (m.kind === 'message') {
    const p = m.presence || {};
    if (role === 'host') {
      if (guestPeer && m.peer !== guestPeer) return;
      if (!guestPeer) guestPeer = m.peer;
      peerSeen = performance.now();
      guestLost = false;
      acceptGuestInput(p);
    } else if (p.role === 'host') {
      peerSeen = performance.now();
      acceptState(p);
    }
  }
}
function handlePeerGone() {
  if (guestLost) return;
  guestLost = true;
  guestPeer = null;
  guestInput = { mx: 0, my: 0, block: false, press: null };
  if (role === 'host') {
    guestQueue = []; // maç durur; aynı rakip dönerse kaldığı yerden sürer
    $('connection').textContent = `Rakip ayrıldı · ${code}`;
    toast(`Rakip ayrıldı · oda kodu ${code}`, 600000);
  } else {
    $('connection').textContent = 'Rakip ayrıldı';
    toast('Rakip ayrıldı', 3500);
  }
}
function acceptGuestInput(p) {
  if (!p || !FIGHTERS[p.hero]) return;
  if (role !== 'host') return;
  if (p.from !== guestFrom) { world = null; $('rematch').classList.add('hidden'); guestFrom = p.from; seenPress = seenRematch = 0; guestQueue = []; }
  if (!world) {
    scores = [0, 0]; round = 1; matchDone = false;
    setupWorld(selected, p.hero);
    toast('Hazırlan', 1800);
    $('connection').textContent = `Rakip bağlandı · ${code}`;
  } else if (world.f[1].id !== p.hero && !matchDone) {
    world = makeWorld(world.f[0].id, p.hero);
    renderHud();
  }
  if ($('connection').textContent.startsWith('Rakip ayrıldı')) { $('connection').textContent = `Rakip bağlandı · ${code}`; toast('Rakip döndü', 1500); }
  const i = p.input || {};
  guestInput = {
    mx: clamp(Number(i.mx) || 0, -1, 1),
    my: clamp(Number(i.my) || 0, -1, 1),
    block: !!i.block,
    press: null
  };
  if (Array.isArray(p.presses)) {
    for (const item of p.presses) {
      if (!Array.isArray(item) || !Number.isInteger(item[0]) || item[0] <= seenPress || !validPress(item[1])) continue;
      seenPress = item[0];
      guestQueue.push(item[1]);
    }
  }
  if (Number.isInteger(p.rematch) && p.rematch > seenRematch) {
    seenRematch = p.rematch;
    if (matchDone) startHostRematch();
  }
}
function acceptState(p) {
  const s = p?.state;
  if (!s || !Array.isArray(s.f) || s.f.length !== 2) return;
  if (p.to && transport && p.to !== transport.id) {
    if (!guestState) $('connection').textContent = `Oda ${code} dolu`;
    return;
  }
  guestState = s;
  guestLost = false;
  $('connection').textContent = `Bağlandı · ${code}`;
  if (joinTimer) { clearTimeout(joinTimer); joinTimer = 0; }
  if (Array.isArray(p.events)) {
    const fresh = [];
    for (const pair of p.events) {
      if (Array.isArray(pair) && Number.isInteger(pair[0]) && pair[0] > remoteEventSeq && pair[1]) {
        remoteEventSeq = pair[0];
        fresh.push(pair[1]);
      }
    }
    if (fresh.length) handleEvents(fresh, s.view);
  }
  scores = Array.isArray(s.scores) ? s.scores.slice(0, 2) : scores;
  round = Number.isInteger(s.round) ? s.round : round;
  matchDone = !!s.done;
  if (s.notice) toast(s.notice, 1800);
  if (matchDone) {
    $('rematch').classList.remove('hidden');
    $('backMenu').classList.remove('hidden');
  }
  if (s.f[1]) heroCostLabels(s.f[1][0]);
  const over = s.view?.over;
  if (over && !guestWasOver) { sound('zafer'); toast(matchDone ? setOverText(scores[0] === scores[1] ? -1 : scores[0] > scores[1] ? 0 : 1) : setOverText(over.win) + ' · ' + round + '. tur bitti', matchDone ? 8000 : 2800); }
  guestWasOver = !!over;
  if (!matchDone) $('rematch').classList.add('hidden');
  renderHud();
}
function validPress(p) { return ['light','heavy','dodge','s1','s2','special'].includes(p); }
function clamp(n, a, b) { return Math.max(a, Math.min(b, n)); }
function press(key) {
  audioStart();
  if (!validPress(key)) return;
  local.press = key;
  if (mode === 'online' && role === 'guest') {
    seq++;
    sentPresses.push([seq, key]);
    sentPresses = sentPresses.slice(-8);
  }
}
function getView(w = world) {
  if (!w) return guestState?.view || null;
  return {
    me,
    f: w.f.map(f => ({
      id: f.id, x: f.x, z: f.z, face: f.face, hp: f.hp, maxhp: f.d.hp,
      en: f.en, st: f.st, t: f.t, dur: f.dur, mv: f.mv, combo: f.combo,
      skKey: f.last, skType: f.sk?.type || null
    })),
    shots: w.shots || [], rings: w.rings || [], bus: w.bus || null, over: w.over || null
  };
}
function compactState() {
  if (!world) return null;
  const f = world.f.map(q => [
    q.id, +q.x.toFixed(2), +q.z.toFixed(2), +q.face.toFixed(2), +q.hp.toFixed(1),
    q.d.hp, +q.en.toFixed(1), q.st, +q.t.toFixed(2), +q.dur.toFixed(2),
    q.mv, q.combo, q.last, q.sk?.type || null
  ]);
  const shots = (world.shots || []).slice(-10).map(q => [q.x, q.z, q.vx, q.vz, q.life, q.kind, q.owner]);
  const rings = (world.rings || []).slice(-10).map(q => [q.x, q.z, q.r, q.life, q.owner]);
  const view = {
    me: 1,
    f: f.map(q => ({ id:q[0], x:q[1], z:q[2], face:q[3], hp:q[4], maxhp:q[5], en:q[6], st:q[7], t:q[8], dur:q[9], mv:q[10], combo:q[11], skKey:q[12], skType:q[13] })),
    shots: (world.shots || []).slice(-10), rings: (world.rings || []).slice(-10),
    bus: world.bus || null, over: world.over || null
  };
  return {
    state: { round, scores: scores.slice(), time: +world.time.toFixed(2), done: matchDone, f, view },
    events: eventQueue.slice(-8)
  };
}
function renderHud() {
  let f, time;
  if (mode === 'online' && role === 'guest' && guestState) { f = guestState.f; time = guestState.time; }
  else if (world) { f = world.f; time = world.time; }
  if (!f) return;
  for (let i = 0; i < 2; i++) {
    const id = Array.isArray(f[i]) ? f[i][0] : f[i].id;
    const hp = Array.isArray(f[i]) ? f[i][4] : f[i].hp;
    const maxhp = Array.isArray(f[i]) ? f[i][5] : f[i].maxhp;
    const en = Array.isArray(f[i]) ? f[i][6] : f[i].en;
    const d = FIGHTERS[id] || FIGHTERS.keloglan;
    $(`name${i}`).textContent = d.name;
    $(`hpText${i}`).textContent = `${Math.max(0, Math.ceil(hp))}`;
    $(`hp${i}`).style.width = `${clamp(hp / (maxhp || d.hp) * 100, 0, 100)}%`;
    $(`en${i}`).style.width = `${clamp(en, 0, 100)}%`;
  }
  $('timer').textContent = String(Math.ceil(time || 0));
  $('pip00').classList.toggle('won', scores[0] > 0);
  $('pip01').classList.toggle('won', scores[0] > 1);
  $('pip10').classList.toggle('won', scores[1] > 0);
  $('pip11').classList.toggle('won', scores[1] > 1);
  const ownIndex = me;
  const ownId = Array.isArray(f[ownIndex]) ? f[ownIndex][0] : f[ownIndex]?.id;
  const ownEn = Array.isArray(f[ownIndex]) ? f[ownIndex][6] : f[ownIndex]?.en;
  if (ownId) for (const key of ['s1','s2','special']) {
    const b = document.querySelector(`[data-press="${key}"]`);
    if (b) b.disabled = ownEn < FIGHTERS[ownId][key].cost;
  }
}
function setOverText(winner) {
  if (winner < 0) return 'Berabere kaldınız';
  return winner === me ? 'Er meydanı senin' : 'Sırtı yere geldi';
}
function applyRoundEnd() {
  if (!world?.over || prevOver || roundPause > 0) return;
  prevOver = true;
  const winner = world.over.win;
  if (winner >= 0) scores[winner]++;
  sound('zafer');
  if (scores[0] >= 2 || scores[1] >= 2 || round >= 3) {
    matchDone = true;
    toast(scores[0] === scores[1] ? 'Maç berabere bitti' : setOverText(scores[0] > scores[1] ? 0 : 1), 10000);
    $('rematch').classList.remove('hidden');
    $('backMenu').classList.remove('hidden');
    if (mode === 'online' && role === 'host') sendSnapshot('Maç bitti');
  } else {
    roundPause = 3.2;
    toast(`${setOverText(winner)} · ${round}. tur bitti`, 2800);
  }
}
function nextRound() {
  round++;
  prevOver = false;
  roundPause = 0;
  world = makeWorld(world.f[0].id, world.f[1].id);
  renderHud();
  toast(`${round}. tur`, 1400);
}
function startHostRematch() {
  if (role !== 'host' || !guestPeer) return;
  scores = [0, 0]; round = 1; matchDone = false; prevOver = false;
  setupWorld(world?.f[0]?.id || selected, world?.f[1]?.id || 'hoca');
  $('rematch').classList.add('hidden');
  toast('Yeni maç başladı', 1400);
  sendSnapshot('Yeni maç başladı');
}
function sendSnapshot(notice = '') {
  if (!transport || role !== 'host' || !world) return;
  const packet = compactState();
  if (!packet) return;
  packet.state.notice = notice;
  transport.send({ state: packet.state, events: packet.events, to: guestFrom });
}
function frame(now) {
  raf = requestAnimationFrame(frame);
  if (!assetsReady) return;
  if (!renderer) renderer = createRenderer(canvas);
  const elapsed = Math.min(.12, (now - (lastFrame || now)) / 1000);
  lastFrame = now;
  if (mode === 'online' && role === 'host' && document.hidden) {
    $('connection').textContent = 'Sekme gizli · maç durakladı';
    return;
  }
  if (mode === 'online' && peerSeen && now - peerSeen > 5000) handlePeerGone();

  if (mode === 'online' && role === 'guest') {
    if (transport && now - lastSent > 35) {
      publishGuest();
      lastSent = now;
    }
    if (guestState) {
      const view = smoothGuestView(now);
      renderer.draw(view, elapsed);
      renderHud();
    }
    local.press = null;
    return;
  }

  if (mode === 'online' && role === 'host' && now - lastSent > 40) {
    sendSnapshot();
    lastSent = now;
  }

  if (world && (mode !== 'online' || role === 'host')) {
    if (role !== 'host' || guestPeer) {
      accumulator += elapsed;
      const dt = 1 / 60;
      let count = 0;
      while (accumulator >= dt && count++ < 8) {
        accumulator -= dt;
        if (roundPause > 0 || matchDone) for (const f of world.f) f.t += dt; // düşüş ve zafer hareketi sürsün
        if (roundPause > 0) {
          roundPause -= dt;
          if (roundPause <= 0 && !matchDone) nextRound();
        } else if (!matchDone) {
          const side = world.f[1].x >= world.f[0].x ? 1 : -1;
          const guest = { ...guestInput, my: guestInput.my * side, press: guestQueue.shift() || null };
          const inputs = [{ ...local, my: local.my * side }, mode === 'ai' ? { ...ai(world, 1, dt), mx: 0 } : guest];
          step(world, inputs, dt);
          local.press = null; // basış yalnız işlenince silinir: 120 Hz ekranda her karede adım yok
          const events = world.ev.splice(0);
          for (const ev of events) {
            eventSeq++;
            eventQueue.push([eventSeq, compactEvent(ev)]);
          }
          eventQueue = eventQueue.slice(-8);
          if (events.length) handleEvents(events, getView());
          applyRoundEnd();
        }
      }
    }
    if (roundPause > 0 || matchDone) local.press = null;
    renderer.draw(getView(), elapsed);
    renderHud();
  }
}
function compactEvent(ev) {
  return { k: ev.k, i: ev.i, kind: ev.kind, dmg: ev.dmg, x: ev.x, z: ev.z, shot: ev.shot };
}
function smoothGuestView(now) {
  const s = guestState;
  let v = s.view;
  if (!v) return { me: 1, f: s.f.map(q => ({ id:q[0], x:q[1], z:q[2], face:q[3], hp:q[4], maxhp:q[5], en:q[6], st:q[7], t:q[8], dur:q[9], mv:q[10], combo:q[11], skKey:q[12], skType:q[13] })), shots:[], rings:[], bus:null, over:null };
  const target = v.f;
  const alpha = 0.3;
  if (!smooth || smooth[0].id !== target[0].id || smooth[1].id !== target[1].id) smooth = target.map(f => ({ ...f }));
  const sm = smooth;
  for (let i = 0; i < 2; i++) {
    const t = target[i], q = sm[i];
    if (!t || !q) continue;
    q.x += (t.x - q.x) * alpha;
    q.z += (t.z - q.z) * alpha;
    q.face = t.face; q.hp = t.hp; q.maxhp = t.maxhp; q.en = t.en;
    q.st = t.st; q.t = t.t; q.dur = t.dur; q.mv = t.mv; q.combo = t.combo;
    q.skKey = t.skKey; q.skType = t.skType; q.id = t.id;
  }
  return { ...v, me: 1, f: sm, shots: v.shots || [], rings: v.rings || [], bus: v.bus || null, over: v.over || null };
}
function startLoop() { cancelAnimationFrame(raf); lastFrame = 0; raf = requestAnimationFrame(frame); }
document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    local = { mx: 0, my: 0, block: false, press: null };
    guestInput = { mx: 0, my: 0, block: false, press: null };
    guestQueue = [];
    stickPointer = null; stickX = 0; knob.style.transform = '';
    if (mode === 'online' && role === 'guest') publishGuest();
  }
  if (mode === 'online' && role === 'host' && document.hidden) $('connection').textContent = 'Sekme gizli · maç durakladı';
});

$('makeRoom').addEventListener('click', () => {
  audioStart();
  const c = makeCode();
  status(`Oda kuruluyor: ${c}`);
  startOnline(selected, 'host', c);
  status('');
});
$('joinRoom').addEventListener('click', () => {
  audioStart();
  const c = $('roomCode').value.trim().toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 4);
  if (c.length !== 4) { status('Dört harfli oda kodunu yaz.'); return; }
  status('Odaya bağlanılıyor…');
  startOnline(selected, 'guest', c);
  status('');
});
$('roomCode').addEventListener('input', e => { e.target.value = e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 4); });
$('vsAI').addEventListener('click', () => { audioStart(); startAI(selected, $('aiLevel').value); });
$('backMenu').addEventListener('click', backToMenu);
$('rematch').addEventListener('click', () => {
  if (mode === 'online' && role === 'guest') {
    rematchSeq++;
    publishGuest();
    toast('Yeni maç isteği gönderildi', 1800);
    return;
  }
  if (mode === 'ai') {
    scores = [0, 0]; round = 1; matchDone = false;
    setupWorld(selected, heroIds.find(x => x !== selected) || 'hoca');
  } else if (mode === 'online' && role === 'host') startHostRematch();
  $('rematch').classList.add('hidden');
});

document.querySelectorAll('[data-press]').forEach(b => {
  const key = b.dataset.press;
  b.addEventListener('pointerdown', e => { e.preventDefault(); b.setPointerCapture(e.pointerId); press(key); });
});
const blockButton = document.querySelector('[data-block]');
blockButton.addEventListener('pointerdown', e => { e.preventDefault(); audioStart(); blockButton.setPointerCapture(e.pointerId); local.block = true; });
for (const ev of ['pointerup','pointercancel','lostpointercapture']) blockButton.addEventListener(ev, () => { local.block = false; });

const stick = $('stick'), knob = stick.querySelector('i');
let stickPointer = null, stickX = 0;
function setStick(e) {
  const r = stick.getBoundingClientRect();
  const off = turned() ? e.clientY - (r.top + r.height / 2) : e.clientX - (r.left + r.width / 2);
  stickX = clamp(off / (stick.offsetWidth * .38), -1, 1);
  knob.style.transform = `translateX(${stickX * Math.min(34, stick.offsetWidth * .24)}px)`;
  local.mx = 0;
  local.my = stickX;
}
stick.addEventListener('pointerdown', e => { e.preventDefault(); audioStart(); stickPointer = e.pointerId; stick.setPointerCapture(e.pointerId); setStick(e); });
stick.addEventListener('pointermove', e => { if (e.pointerId === stickPointer) setStick(e); });
function resetStick(e) {
  if (e.pointerId !== stickPointer) return;
  stickPointer = null; stickX = 0; local.mx = 0; local.my = 0; knob.style.transform = '';
}
stick.addEventListener('pointerup', resetStick);
stick.addEventListener('pointercancel', resetStick);
stick.addEventListener('lostpointercapture', resetStick);

window.addEventListener('keydown', e => {
  const k = e.key.toLowerCase();
  const map = { j:'light', k:'heavy', l:'block', ' ':'dodge', u:'s1', i:'s2', o:'special' };
  if (map[k]) { e.preventDefault(); if (k === 'l') local.block = true; else press(map[k]); }
  if (k === 'a' || k === 'arrowleft') local.my = -1;
  if (k === 'd' || k === 'arrowright') local.my = 1;
});
window.addEventListener('keyup', e => {
  const k = e.key.toLowerCase();
  if (k === 'l') local.block = false;
  if (['a','d','arrowleft','arrowright'].includes(k)) local.my = 0;
});

window.__ta = {
  async create(heroId = selected) { selected = heroId; const c = makeCode(); startOnline(heroId, 'host', c); return c; },
  joinCode(c, heroId = selected) { selected = heroId; startOnline(heroId, 'guest', String(c).toUpperCase().slice(0, 4)); },
  vsAI(heroId = selected, level = 'cirak') { startAI(heroId, level); },
  press(key) { press(key); },
  stick(x) { local.my = clamp(Number(x) || 0, -1, 1); },
  state() {
    const f = mode === 'online' && role === 'guest' ? guestState?.f : world?.f;
    return { screen: mode === 'menu' ? 'menu' : 'game', me, hp: f ? f.map(q => Array.isArray(q) ? q[4] : q.hp) : [], time: guestState?.time ?? world?.time ?? 0, round, code };
  }
};
