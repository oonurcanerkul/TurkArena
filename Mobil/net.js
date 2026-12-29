const alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';

export function makeCode() {
  let out = '';
  const bytes = new Uint8Array(4);
  if (globalThis.crypto?.getRandomValues) crypto.getRandomValues(bytes);
  else for (let i = 0; i < bytes.length; i++) bytes[i] = Math.random() * 256;
  for (const n of bytes) out += alphabet[n % alphabet.length];
  return out;
}

export function createTransport(options = {}) {
  const forcedBC = new URLSearchParams(location.search).get('ag') === 'bc';
  const callbacks = new Set();
  const peers = new Map();
  let closed = false;
  let room = null;
  let channel = null;
  let lastPresence = {};
  let peerTimer = 0;
  let resolving = false;
  let kind = 'bekleniyor';
  let unsubscribe = null;

  const emit = value => { for (const cb of callbacks) cb(value); };
  function validPeer(p) {
    const pr = p?.presence;
    if (!pr || pr.g !== 'ta' || pr.code !== options.code || pr.role === options.role) return null;
    const id = String(p.peer ?? '');
    return id ? [id, { peer: p.peer, presence: pr, sameTab: !!p.sameTab }] : null;
  }
  function publishPeers(list) {
    const next = new Map();
    for (const p of list || []) {
      const pair = validPeer(p);
      if (pair) next.set(pair[0], pair[1]);
    }
    peers.clear();
    for (const [id, p] of next) peers.set(id, p);
    emit({ kind: 'peers', peers: [...peers.values()], connected: !!room?.connected?.() });
  }
  function scanRoom() {
    if (!room || closed) return;
    try {
      const list = room.peers?.();
      if (Array.isArray(list)) publishPeers(list);
    } catch {}
  }
  function subscribeRoom() {
    if (!room || closed || typeof room.onPeers !== 'function' || unsubscribe) return;
    try {
      const result = room.onPeers(change => {
        if (closed) return;
        publishPeers(Array.isArray(change?.peers) ? change.peers : []);
      });
      if (typeof result === 'function') unsubscribe = result;
      else unsubscribe = () => {};
    } catch { unsubscribe = () => {}; }
  }

  if (forcedBC || !globalThis.window?.claude) {
    kind = 'bc';
    try {
      channel = new BroadcastChannel('ta-' + (options.code || 'lobi'));
      channel.onmessage = e => {
        const d = e.data;
        if (!d || d.g !== 'ta' || d.from === options.id || d.code !== options.code || d.role === options.role) return;
        emit({ kind: 'message', peer: d.from, presence: d });
      };
      emit({ kind: 'ready', kindName: kind });
    } catch { emit({ kind: 'error', text: 'Bu tarayıcıda oda bağlantısı açılamadı.' }); }
  } else if (window.claude && typeof window.claude.use === 'function') {
    kind = 'oda';
    resolving = true;
    Promise.resolve().then(() => window.claude.use('room')).then(r => {
      resolving = false;
      if (closed) return;
      if (!r) {
        emit({ kind: 'unavailable', text: 'Bu görünümde eş zamanlı oda yok: oyun sahibi seni e-posta ile davet etmeli; bilgisayara karşı oynayabilirsin.' });
        return;
      }
      room = r;
      subscribeRoom();
      scanRoom();
      emit({ kind: 'ready', kindName: kind });
      if (Object.keys(lastPresence).length) {
        room.presence(lastPresence).catch(() => {});
      }
      peerTimer = setInterval(scanRoom, 1200);
    }).catch(() => {
      resolving = false;
      if (!closed) emit({ kind: 'unavailable', text: 'Oda bağlantısı kurulamadı. Bilgisayara karşı oynayabilirsin.' });
    });
  } else {
    emit({ kind: 'unavailable', text: 'Oda bağlantısı yok. Bilgisayara karşı oynayabilirsin.' });
  }

  return {
    get kind() { return kind; },
    onPeer(cb) { callbacks.add(cb); return () => callbacks.delete(cb); },
    send(obj) {
      if (closed || !obj || typeof obj !== 'object') return;
      const patch = { ...lastPresence, ...obj, g: 'ta', code: options.code, role: options.role, from: options.id };
      const encoded = JSON.stringify(patch);
      if (encoded.length > 3600) {
        patch.events = [];
        if (patch.state?.view) {
          patch.state.view.shots = (patch.state.view.shots || []).slice(-4);
          patch.state.view.rings = (patch.state.view.rings || []).slice(-4);
        }
      }
      const text = JSON.stringify(patch);
      if (new TextEncoder().encode(text).length > 4000) return;
      lastPresence = JSON.parse(text); // tanımsız alan kalmasın, oda geri çevirir
      if (channel) channel.postMessage(lastPresence);
      else if (room) room.presence(lastPresence).catch(() => {});
    },
    leave() {
      closed = true;
      if (peerTimer) clearInterval(peerTimer);
      try { unsubscribe?.(); } catch {}
      unsubscribe = null;
      if (channel) { channel.close(); channel = null; }
      callbacks.clear();
      peers.clear();
      if (room) room.presence(Object.fromEntries(Object.keys(lastPresence).map(k => [k, null]))).catch(() => {}); // odadan çıkan listede kalmasın
      room = null;
    },
    get id() { return options.id; },
    get resolving() { return resolving; }
  };
}
