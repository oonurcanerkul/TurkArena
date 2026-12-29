// Arayüz malzemesi: yükseklik haritasından ışıklı kabartma hesaplar (oyma ahşap, altın, sırlı çini). Tarayıcıda çalışır; Art/Menu/cek.ps1 resme çevirir.
const W = 2560, H = 1600;
/** Resimler sayfayla birlikte yüklenir: ekran görüntüsü, sayfa hazır olunca alınır. */
const need = list => list.forEach(s => document.write('<img style="display:none" src="' + s + '">'));
const load = s => { const i = [...document.images].find(i => i.getAttribute('src') === s); if (!i || !i.naturalWidth) throw new Error('yok: ' + s); return i; };
const cv = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const ct = c => c.getContext('2d', { willReadFrequently: true });
const clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v;
const rr = (c, x, y, w, h, r) => { c.beginPath(); c.roundRect(x, y, w, h, r); };
/** n kollu yıldız; k = .765 iki karenin üst üste gelmesi. */
const star = (c, x, y, R, n = 8, k = .765, rot = 0) => { c.beginPath(); for (let i = 0; i < 2 * n; i++) { const a = rot + i * Math.PI / n - Math.PI / 2, r = i % 2 ? R * k : R; c[i ? 'lineTo' : 'moveTo'](x + r * Math.cos(a), y + r * Math.sin(a)); } c.closePath(); };
const text = (c, s, x, y, font, o = {}) => { c.font = font; c.textAlign = o.align || 'left'; c.textBaseline = o.base || 'alphabetic'; c.letterSpacing = (o.space || 0) + 'px'; const dx = o.align === 'center' ? (o.space || 0) / 2 : 0; if (o.stroke) { c.lineWidth = o.stroke; c.strokeText(s, x + dx, y); } else c.fillText(s, x + dx, y); return c.measureText(s).width; };
const lin = Float32Array.from({ length: 256 }, (_, i) => Math.pow(i / 255, 2.2)), RND = Float32Array.from({ length: 65536 }, (_, i) => { const v = Math.sin(i * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); });
const noise = (x, y) => { const a = Math.floor(x), b = Math.floor(y), u = x - a, v = y - b, s = u * u * (3 - 2 * u), t = v * v * (3 - 2 * v), g = (i, j) => RND[((j & 255) << 8) | (i & 255)]; return (g(a, b) * (1 - s) + g(a + 1, b) * s) * (1 - t) + (g(a, b + 1) * (1 - s) + g(a + 1, b + 1) * s) * t; };

function boxBlur(src, w, h, r) {
	let a = src, b = new Float32Array(w * h); const n = 2 * r + 1;
	for (let pass = 0; pass < 2; pass++) {
		const t = new Float32Array(w * h);
		for (let y = 0; y < h; y++) { let s = 0; const o = y * w; for (let x = -r; x <= r; x++) s += a[o + clamp(x, 0, w - 1)]; for (let x = 0; x < w; x++) { t[o + x] = s / n; s += a[o + Math.min(w - 1, x + r + 1)] - a[o + Math.max(0, x - r)]; } }
		b = new Float32Array(w * h);
		for (let x = 0; x < w; x++) { let s = 0; for (let y = -r; y <= r; y++) s += t[clamp(y, 0, h - 1) * w + x]; for (let y = 0; y < h; y++) { b[y * w + x] = s / n; s += t[Math.min(h - 1, y + r + 1) * w + x] - t[Math.max(0, y - r) * w + x]; } }
		a = b;
	}
	return b;
}

class Relief {
	constructor(w, h) { this.w = w; this.h = h; this.H = new Float32Array(w * h); this.col = cv(w, h); this.c = ct(this.col); this.mat = cv(w, h); this.m = ct(this.mat); this.m.fillStyle = '#000'; this.m.fillRect(0, 0, w, h); this.grain = 0; this.wobble = 0; }
	/** Çizilen biçimi kenarından içeri bevel piksel boyunca yükseltir; eksi yükseklik oyar. box: hızlansın diye sınırı. */
	raise(draw, amount, bevel = 6, box = [0, 0, this.w, this.h], curve = 1) {
		const [bx, by, bw, bh] = box.map(Math.round), pad = Math.ceil(bevel * 2 + 2), w = bw + 2 * pad, h = bh + 2 * pad, a = cv(w, h), c = ct(a);
		c.fillStyle = c.strokeStyle = '#fff'; c.translate(pad - bx, pad - by); draw(c);
		const b = cv(w, h), d = ct(b); d.filter = `blur(${bevel / 2}px)`; d.drawImage(a, 0, 0);
		const A = c.getImageData(0, 0, w, h).data, B = d.getImageData(0, 0, w, h).data;
		for (let y = 0; y < h; y++) { const Y = y + by - pad; if (Y < 0 || Y >= this.h) continue; for (let x = 0; x < w; x++) { const X = x + bx - pad; if (X < 0 || X >= this.w) continue; const i = (y * w + x) * 4 + 3; if (!A[i]) continue; let v = clamp((B[i] / 255 - .5) * 2) * A[i] / 255; if (curve !== 1) v = Math.pow(v, curve); this.H[Y * this.w + X] += amount * v; } }
		return this;
	}
	/** Altındaki kabartmayı siler: tuşun altından karo derzi geçmesin. */
	flat(draw, level, box) { const [x0, y0, w, h] = box.map(Math.round), a = cv(w, h), c = ct(a); c.fillStyle = '#fff'; c.translate(-x0, -y0); draw(c); const A = c.getImageData(0, 0, w, h).data; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const X = x + x0, Y = y + y0; if (X < 0 || Y < 0 || X >= this.w || Y >= this.h) continue; const v = A[(y * w + x) * 4 + 3] / 255, i = Y * this.w + X; this.H[i] += (level - this.H[i]) * v; } return this; }
	/** Aynı biçimi hem boyar hem malzemesini verir. metal 0-1, gloss 0-1, glow: kendi ışığı. */
	paint(draw, color, metal = 0, gloss = .35, glow = 0) { this.c.fillStyle = this.c.strokeStyle = color; draw(this.c); this.m.fillStyle = this.m.strokeStyle = `rgb(${metal * 255 | 0},${gloss * 255 | 0},${glow * 255 | 0})`; draw(this.m); return this; }
	shade(o = {}) {
		const { w, h } = this, img = this.c.getImageData(0, 0, w, h), P = img.data, M = this.m.getImageData(0, 0, w, h).data, warm = o.warm || [1.0, .80, .56], amb = o.amb ?? .42, key = o.key ?? 1.5, coat = o.coat ?? .05;
		let S = this.H; if (this.grain) { S = Float32Array.from(S); for (let i = 0; i < S.length; i++) if (!M[i * 4]) S[i] += this.grain * (P[i * 4] + P[i * 4 + 1]) / 510; }
		if (this.wobble) { for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x; S[i] += this.wobble * (noise(x / 46, y / 46) + .35 * noise(x / 15, y / 15)); } }
		S = boxBlur(S, w, h, 1); const Wide = boxBlur(S, w, h, 11), steps = [2, 4, 7, 11, 16, 23, 32];
		for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
			const i = y * w + x, j = i * 4; if (!P[j + 3]) continue;
			const xl = x ? i - 1 : i, xr = x < w - 1 ? i + 1 : i, yu = y ? i - w : i, yd = y < h - 1 ? i + w : i;
			let nx = -(S[xr] - S[xl]) * .5, ny = -(S[yd] - S[yu]) * .5; const metal = M[j] / 255, gloss = M[j + 1] / 255, glow = M[j + 2] / 255;
			if (metal > .1) { nx += (noise(x / 3, y / 26) - .5) * .05 * (1.2 - gloss); ny += (noise(x / 61, y / 47) - .5) * .13; } // dövme ve ince çizik
			let L = 1 / Math.sqrt(nx * nx + ny * ny + 1); nx *= L; ny *= L; const nz = L;
			let sh = 0; for (const k of steps) { const X = x - .6 * k | 0, Y = y - .8 * k | 0; if (X >= 0 && Y >= 0) { const d = S[Y * w + X] - S[i] - k * .62; if (d > sh) sh = d; } } sh = clamp(sh / 3.2);
			const ao = clamp(1 - (Wide[i] - S[i]) * .085, .35, 1.12), nl = Math.max(0, -.42 * nx - .56 * ny + .714 * nz), fall = 1.16 - .30 * (x / w * .35 + y / h * .65);
			const rx = 2 * nz * nx, ry = 2 * nz * ny, rz = 2 * nz * nz - 1, e = -ry, hz = Math.exp(-(((e - .04) / (.26 + .2 * (1 - gloss))) ** 2)), up = clamp(e * 1.3 + .5);
			const kd = -.50 * rx - .62 * ry + .605 * rz, lo = .80 - .34 * (1 - gloss), kb = clamp((kd - lo) / (.985 - lo)), box = kb * kb * (3 - 2 * kb) * (1.0 + 2.6 * gloss);
			const cool = clamp((.74 * rx - .1 * ry + .5 * rz - .72) / .28);
			const E = [.07 + .20 * up + .86 * hz * warm[0] + box * 1.0 + cool * .20, .055 + .20 * up + .80 * hz * warm[1] + box * .90 + cool * .27, .045 + .22 * up + .74 * hz * warm[2] + box * .74 + cool * .40];
			const spec = Math.pow(clamp(-.227 * nx - .302 * ny + .926 * nz), 20 + 260 * gloss * gloss) * (.05 + .55 * gloss) * (1 - sh), fr = coat * gloss + .5 * gloss * Math.pow(1 - nz, 3);
			for (let k = 0; k < 3; k++) {
				const b = lin[P[j + k]], lit = b * (amb * ao * (k === 2 ? 1.12 : 1) + key * nl * (1 - .85 * sh) * warm[k] * 1.12) + (spec * warm[k] + fr * (E[k] - .72 * hz * warm[k]) * 2.2) * ao;
				const met = b * E[k] * 1.32 * ao * (1 - .55 * sh); let v = (lit * (1 - metal) + met * metal) * fall + b * glow * 1.6; v = 1 - Math.exp(-v * 1.35); P[j + k] = Math.pow(v, 1 / 2.2) * 255;
			}
		}
		const out = cv(w, h); ct(out).putImageData(img, 0, 0); return out;
	}
}

/** Fotoğraf dokusunu boya rengine çeker, alanı doldurur. */
function fillTexture(c, img, w, h, tint, scale = 1, dark = 0, turn = false) {
	const p = c.createPattern(img, 'repeat'); p.setTransform(turn ? new DOMMatrix([0, scale, -scale, 0, 0, 0]) : new DOMMatrix([scale, 0, 0, scale, 0, 0]));
	c.save(); c.filter = 'saturate(.8) contrast(1.6)'; c.fillStyle = p; c.fillRect(0, 0, w, h); c.filter = 'none'; c.globalCompositeOperation = 'multiply'; c.fillStyle = tint; c.fillRect(0, 0, w, h); if (dark) { c.globalCompositeOperation = 'source-over'; c.fillStyle = `rgba(12,6,3,${dark})`; c.fillRect(0, 0, w, h); } c.restore();
}
/** Selçuklu yıldız geçmesi: sekiz kollu yıldızlar ve aralarını bağlayan şeritler. */
function girih(c, x0, y0, cols, rows, s, line) {
	c.lineWidth = line; c.lineJoin = 'miter';
	for (let r = 0; r < rows; r++) for (let q = 0; q < cols; q++) {
		const x = x0 + (q + .5) * s, y = y0 + (r + .5) * s; star(c, x, y, s * .36); c.stroke(); star(c, x, y, s * .16); c.fill();
		c.beginPath(); for (const [dx, dy] of [[1, 0], [0, 1], [-1, 0], [0, -1]]) { const a = s * .36, b = s * .5, px = -dy, py = dx, k = s * .14; c.moveTo(x + dx * a, y + dy * a); c.lineTo(x + dx * b + px * k, y + dy * b + py * k); c.moveTo(x + dx * a, y + dy * a); c.lineTo(x + dx * b - px * k, y + dy * b - py * k); } c.stroke();
	}
}
/** Kabartmayı gölgesiyle sahneye koyar. */
function place(c, img, x, y, blur = 40, drop = 22, dark = .65) { c.save(); c.shadowColor = `rgba(10,4,2,${dark})`; c.shadowBlur = blur; c.shadowOffsetY = drop; c.shadowOffsetX = drop * .5; c.drawImage(img, x, y); c.restore(); }
const HEROES = ['Keloğlan', 'Nasreddin Hoca', 'Battal Gazi', 'Attila', 'Yeniçeri'], FILES = ['Keloglan', 'Hoca', 'Battal', 'Attila', 'Yeniceri'];
const SKILLS = [['U', 'Kalkan duvarı', 'Vuruşu karşılar, sersemletir'], ['O', 'Kale yaran', 'Atılıp kalkanla çarpar'], ['I', 'Aşkar hücumu', 'Atı rakibi önüne katar']];
const Q = new URLSearchParams(location.search), DIR = Q.get('d') + '/', WOOD = Q.get('m');
function boot(run) { window.addEventListener('load', () => { try { run(); document.title = 'HAZIR'; } catch (e) { document.body.innerHTML = '<pre style="font-size:40px;color:red;background:#fff">' + (e.stack || e) + '</pre>'; } }); }
