// plays random games with the real web game code and logs every state
const fs = require('fs'), path = require('path');
const root = path.join(__dirname, '../..');
const page = fs.readFileSync(root + '/index.html', 'utf8');
let js = [...page.matchAll(/<script>([\s\S]*?)<\/script>/g)].pop()[1];
const HOOK = 'window.claude?.hot?.snapshot';
if (!js.includes(HOOK)) throw 'hook not found';
js = js.replace(' if (!(d && d.S)) introScreen();\n', '').replace(HOOK, 'globalThis.T={deckRate,take,run,cast,zap,drop,castable,canRun,canWeapon,fresh,dailySeed,kind,get S(){return S},set S(v){S=v}};' + HOOK);
const els = {}, mk = () => ({innerHTML: '', textContent: '', className: '', classList: {toggle(){}}, addEventListener(){}, setAttribute(){}, insertAdjacentHTML(){}, scrollIntoView(){}});
globalThis.document = {getElementById: id => els[id] || (els[id] = mk())};
globalThis.addEventListener = () => {}; globalThis.window = {}; globalThis.localStorage = {getItem: () => null, setItem(){}, removeItem(){}};
(0, eval)(js.replace(/^/, '') );
const id = c => c ? 'SCDH'.indexOf(c.s) * 13 + c.r - 2 : 255, out = [];
let a = +process.argv[2] || 1; const R = n => { a = (Math.imul(a, 1103515245) + 12345) >>> 0; return (a >>> 8) % n; };
const st = () => { const S = T.S; out.push('= ' + [S.hp, S.picks, +!!S.potion, +!!S.ranLast, +!!S.shield, +!!S.peek, S.zap ? S.zapIdx + 1 : 0, S.wr, S.disc, S.over ? (S.over.won ? 1 : 2) : 0, S.over ? S.over.score : 0].join(' ') + '|' + S.room.map(c => id(c) + ',').join('') + '|' + id(S.weapon) + '|' + S.slain.map(c => id(c) + ',').join('') + '|' + S.hand.map(c => id(c) + ':' + +!T.castable(c) + ',').join('') + '|' + S.deck.map(c => id(c) + ',').join('') + '|' + [S.hurt, S.healed, S.blade, S.runs].join(' ')); };
for (let i = 0; i < 420; i++){ const d = new Date(Date.UTC(2026, 11, 20 + i)).toISOString().slice(0, 10); out.push(`D ${d} ${T.dailySeed(d)}`); }
for (let g = 0; g < 400; g++){
 const seed = (R(65536) * 65536 + R(65536)) >>> 0, mode = g & 1 ? 'spells' : null;
 T.S = T.fresh({seed, mode}); out.push(`Q ${seed} ${T.deckRate(seed)}`, `N ${seed} ${+!!mode}`); st();
 for (let n = 0; n < 500 && !T.S.over; n++){
  if (g % 4 > 1 && T.S.hp < 20 && T.S.hp > 0){ T.S.hp = 20 - R(3); out.push('H ' + T.S.hp); }   // half the games get help, to reach the wins
  const S = T.S, have = S.room.map((c, i) => c ? i : -1).filter(i => i >= 0);
  if (S.zap){ const i = S.room.findIndex(c => c && T.kind(c) === 'monster'); T.zap(i); out.push('Z ' + i); st(); continue; }
  const j = S.hand.findIndex(c => !T.castable(c));
  if (j >= 0 && R(3)){ T.cast(j); out.push('C ' + j); st(); continue; }
  if (S.hand.length && !R(12)){ T.drop(0); out.push('X 0'); st(); continue; }
  if (T.canRun() && !R(4)){ T.run(); out.push('R'); st(); continue; }
  // mostly sensible play, so that games get long and some are won
  const cost = i => { const c = S.room[i], k = T.kind(c); return k === 'monster' ? (T.canWeapon(c) ? Math.max(0, c.r - S.weapon.r) : c.r) : k === 'potion' ? (S.potion ? 3 : S.hp < 14 ? -9 : 2) : k === 'weapon' ? (!S.weapon || c.r > S.weapon.r ? -c.r : 4) : -1; };
  const i = R(5) ? have.sort((x, y) => cost(x) - cost(y))[0] : have[R(have.length)], c = S.room[i], k = T.kind(c);
  let how = k === 'monster' ? +(T.canWeapon(c) && !!R(8)) : k === 'spell' ? +(S.hand.length < 2) : 0;
  T.take(i, k === 'monster' ? (how ? 'w' : 'b') : how ? 'keep' : 'leave'); out.push(`T ${i} ${how}`); st();
 }
}
fs.writeFileSync(process.argv[3], out.join('\n') + '\n');
console.log('web log:', out.filter(x => x[0] === 'N').length, 'games,', out.filter(x => / 1 -?\d+\|/.test(x) && x[0] === '=').length, 'won');
process.exit(0);
