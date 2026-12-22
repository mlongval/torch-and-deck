// Beam-search solver for the classic rules, used to pick fair daily
// deals. Mirrors the game's deck code exactly.
const hashStr = t => { let h = 2166136261; for (const ch of t){ h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619); } return h >>> 0; };
function rng(seed){ let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function newDeck(seed){
 const R = rng(seed), d = [];
 for (const s of ['S','C']) for (let r = 2; r <= 14; r++) d.push({s, r});
 for (const s of ['D','H']) for (let r = 2; r <= 10; r++) d.push({s, r});
 for (let i = d.length - 1; i > 0; i--){ const j = Math.floor(R() * (i + 1)); [d[i], d[j]] = [d[j], d[i]]; }
 return d;
}
const daySeed = (day, n) => hashStr('torch-and-deck/' + day + (n ? '#' + n : ''));
const conv = c => ({k: c.s === 'D' ? 'W' : c.s === 'H' ? 'P' : 'M', r: c.r});
// The room is 4 slots, filled in slot order, exactly like the game's fill().
function refill(s){ const room = s.room.slice(), deck = s.deck.slice(); for (let i = 0; i < 4; i++) if (!room[i] && deck.length) room[i] = deck.shift(); return {...s, room, deck}; }
const cards = r => r.filter(Boolean);
function* turns(s){
 if (cards(s.room).length === 4 && !s.ran) yield {...s, deck: s.deck.concat(cards(s.room)), room: [null, null, null, null], ran: true, mv: s.mv.concat([['run']])};
 const need = s.deck.length ? 3 : Math.min(3, cards(s.room).length);
 function* go(st, n, pot, picks){
  if (st.hp <= 0) return;
  if (n === 0 || !cards(st.room).length){ yield {...st, ran: false, mv: s.mv.concat([picks])}; return; }
  for (let i = 0; i < 4; i++){
   const c = st.room[i]; if (!c) continue;
   const room = st.room.slice(); room[i] = null; const b = {...st, room}, id = c.k + c.r;
   if (c.k === 'P') yield* go({...b, hp: pot ? b.hp : Math.min(20, b.hp + c.r)}, n - 1, true, picks.concat([[id, '', i]]));
   else if (c.k === 'W') yield* go({...b, w: c.r, lim: 99}, n - 1, pot, picks.concat([[id, '', i]]));
   else {
    if (st.w && c.r <= st.lim) yield* go({...b, hp: b.hp - Math.max(0, c.r - st.w), lim: c.r}, n - 1, pot, picks.concat([[id, 'w', i]]));
    yield* go({...b, hp: b.hp - c.r}, n - 1, pot, picks.concat([[id, 'b', i]]));
   }
  }
 }
 yield* go(s, need, false, []);
}
const won = s => !cards(s.room).length && !s.deck.length && s.hp > 0;
const evalS = s => s.hp + (s.w ? s.w * 0.8 * Math.min(1, s.lim / 14) : 0) - (s.ran ? 1 : 0);
const key = s => [s.hp, s.w, s.lim, s.ran, s.room.map(c => c ? c.k + c.r : '-').join(), s.deck.map(c => c.k + c.r).join()].join('|');
function solve(deck, K){ // deck in game order; returns winning moves or null
 let beam = [refill({deck: deck.map(conv), room: [null, null, null, null], hp: 20, w: 0, lim: 99, ran: false, mv: []})];
 for (let t = 0; t < 60 && beam.length; t++){
  const next = new Map();
  for (const s of beam) for (const n0 of turns(s)){
   const n = refill(n0); if (won(n)) return n.mv;
   const k = key(n), e = evalS(n0);
   if (!next.has(k) || next.get(k).e < e) next.set(k, {s: n, e});
  }
  beam = [...next.values()].sort((a, b) => b.e - a.e).slice(0, K).map(x => x.s);
 }
 return null;
}
module.exports = {newDeck, daySeed, solve, hashStr, turns, refill, conv};
if (require.main === module){
 // node solver.js FIRSTDAY NDAYS K  -> lines "YYYY-MM-DD n"
 const [first, nd, K] = [process.argv[2], +process.argv[3], +process.argv[4] || 300];
 const [y, m, d] = first.split('-').map(Number);
 for (let i = 0; i < nd; i++){
  const dt = new Date(Date.UTC(y, m - 1, d + i)), day = dt.toISOString().slice(0, 10);
  let n = 0; while (n < 36 && !solve(newDeck(daySeed(day, n)), K)) n++;
  console.log(day, n);
 }
}
