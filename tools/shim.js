/* Standalone build only: stands in for the claude.ai db that the
   artifact uses, so history syncs through this server instead.
   Same small API the game calls: collection(path).doc(id).set /
   delete and onSnapshot. */
(() => {
 const listeners = [];
 let last = null;
 async function poll(){
  try {
   const r = await fetch('/api/games', {cache: 'no-store'});
   if (!r.ok) throw 0;
   const docs = await r.json(), j = JSON.stringify(docs);
   if (j === last) return; last = j;
   const snap = {docs: docs.map(d => ({data: () => d})), metadata: {fromCache: false}};
   listeners.forEach(f => f(snap));
  } catch(e){}
 }
 const req = (id, method, body) => fetch('/api/games/' + encodeURIComponent(id), {method, headers: {'Content-Type': 'application/json'}, body: body && JSON.stringify(body)})
  .then(r => { if (!r.ok) throw new Error(r.status); }).then(() => { last = null; setTimeout(poll, 50); });
 const col = {
  doc: id => ({set: d => req(id, 'PUT', d), delete: () => req(id, 'DELETE')}),
  onSnapshot(f){ listeners.push(f); poll(); }
 };
 setInterval(poll, 20000);
 addEventListener('visibilitychange', () => { if (!document.hidden) poll(); });
 window.claude = {use: async n => n === 'db' ? {collection: () => col} : n === 'user' ? {id: async () => 'doc'} : null};
})();
