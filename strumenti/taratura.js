// Taratura di "Pioggia in arrivo": rifà le stime di ieri con il radar salvato e le
// confronta con quello che è successo davvero. Uso: node strumenti/taratura.js sito
// Scrive sito/archivio/taratura.json, che la pagina usa per correggere le percentuali.
const fs = require('fs'), path = require('path'), zlib = require('zlib');
const sito = process.argv[2] || 'sito', arch = path.join(sito, 'archivio'), dove = path.join(arch, 'taratura.json');
const pagina = fs.readFileSync(path.join(sito, 'index.html'), 'utf8'), i0 = pagina.indexOf('const ARRIVO=`') + 14;
// lo stesso calcolo della pagina, preso dalla pagina
const F = new Function(pagina.slice(i0, pagina.indexOf('onmessage=', i0)) + ';return{RW,RH,radRid,moto,campo,avanti,prob,andamento,rinforza};')();
const { RW, RH } = F, n = RW * RH;

function png(f) { // PNG a 8 bit in scala di grigi
  const b = fs.readFileSync(f), D = []; let p = 8, w, h;
  while (p < b.length) { const l = b.readUInt32BE(p), t = b.toString('latin1', p + 4, p + 8); if (t === 'IHDR') { w = b.readUInt32BE(p + 8); h = b.readUInt32BE(p + 12); if (b[p + 16] !== 8 || b[p + 17] !== 0 || b[p + 20] !== 0) throw Error('PNG inatteso'); } if (t === 'IDAT') D.push(b.subarray(p + 8, p + 8 + l)); p += 12 + l; }
  if (w !== RW || h !== RH) throw Error('misura inattesa');
  const r = zlib.inflateSync(Buffer.concat(D)), o = new Uint8Array(n);
  for (let y = 0, q = 0; y < h; y++) { const t = r[q++]; for (let x = 0; x < w; x++, q++) { const k = y * w + x, a = x ? o[k - 1] : 0, u = y ? o[k - w] : 0, c = x && y ? o[k - w - 1] : 0; let v = r[q]; if (t === 1) v += a; else if (t === 2) v += u; else if (t === 3) v += (a + u) >> 1; else if (t === 4) { const g = a + u - c, A = Math.abs(g - a), B = Math.abs(g - u), C = Math.abs(g - c); v += A <= B && A <= C ? a : B <= C ? u : c; } o[k] = v; } }
  const d = new Uint8Array(n * 4); for (let k = 0; k < n; k++) if (o[k] === 255) d[k * 4 + 1] = 255; else d[k * 4] = Math.min(255, o[k] * 6);
  return d;
}

function giorno(g) {
  const T = JSON.parse(fs.readFileSync(path.join(arch, g, 'radar.json'))), M = new Map();
  if (T.length < 40) return null;
  const im = t => { if (!T.includes(t)) return null; if (!M.has(t)) { const d = png(path.join(arch, g, 'radar', t + '.png')); M.set(t, { d, r: F.radRid(d) }); if (M.size > 8) M.delete(M.keys().next().value); } return M.get(t); };
  const R = [0, 1].map(() => ({ h: 0, m: 0, f: 0, ph: 0, pm: 0, pf: 0, z: Array.from({ length: 11 }, () => [0, 0]) }));
  for (let i = 2; i < T.length - 2; i += 2) {
    const t = T[i], a = im(t - 3600), b = im(t - 1800), c = im(t); if (!a || !b || !c) continue;
    const V = F.campo([F.moto(b.r, c.r, 30), F.moto(a.r, b.r, 30)]); if (!V) continue;
    const G = F.andamento(c.d, b.d, V, 30);
    [30, 60].forEach((l, k) => {
      const O = im(t + l * 60); if (!O) return; const d = F.rinforza(c.d, G, l), P = F.avanti(d, V, l), s = R[k];
      for (let q = 0; q < n * 4; q += 4) { if (O.d[q + 1] || P[q + 1]) continue; const o = O.d[q] >= 36, p = P[q] >= 30, e = c.d[q] >= 36; if (o) { p ? s.h++ : s.m++; e ? s.ph++ : s.pm++; } else { if (p) s.f++; if (e) s.pf++; } }
      for (let y = 15; y < RH; y += 12) for (let x = 15; x < RW; x += 12) { const q = (y * RW + x) * 4; if (O.d[q + 1]) continue; const p = F.prob(d, V, x, y, l); if (p === null) continue; const z = s.z[Math.round(p * 10)]; z[0]++; if (O.d[q] >= 36) z[1]++; }
    });
  }
  return R;
}

const E = fs.existsSync(dove) ? JSON.parse(fs.readFileSync(dove)) : {}, oggi = new Date().toLocaleDateString('sv', { timeZone: 'Europe/Rome' });
const da = fs.readdirSync(arch).filter(g => /^\d{4}-\d\d-\d\d$/.test(g) && g < oggi && !E[g]).sort().slice(-3);
for (const g of da) { const t = Date.now(); let r = null; try { r = giorno(g); } catch (e) { console.log(`  ${g}: ${e.message}`); } if (r) { E[g] = r; const c = (s, k) => (100 * s[k + 'h'] / Math.max(1, s[k + 'h'] + s[k + 'm'] + s[k + 'f'])).toFixed(0); console.log(`  ${g}: accordo a 30 min ${c(r[0], '')}% (ferma ${c(r[0], 'p')}%), a 60 min ${c(r[1], '')}% (ferma ${c(r[1], 'p')}%), ${Math.round((Date.now() - t) / 1000)} s`); } }
const K = Object.keys(E).sort().slice(-90), S = {}; for (const k of K) S[k] = E[k]; // ultimi 90 giorni
fs.writeFileSync(dove, JSON.stringify(S)); console.log(`Taratura: ${K.length} giorni`);
