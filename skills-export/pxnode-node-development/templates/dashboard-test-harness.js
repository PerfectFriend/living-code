// Node test harness for PXNode dashboard (dashboard/assets/js/main.js).
// Usage: node dashboard-harness.js [page ...]
//   no args  -> sweeps every known route against the LIVE server
//   args     -> loads only the named pages
// Requires: server running on :8000, admin credentials below.
//
// Mock pitfalls this encodes (learned the hard way):
//  - querySelector MUST cache by selector or innerHTML reads come back empty
//  - mkEl must implement insertAdjacentHTML and textContent->innerHTML escaping
//  - document.querySelectorAll returns [] (nav wiring is skipped)

const BASE = process.env.PX_BASE || 'http://127.0.0.1:8000';
const USER = process.env.PX_USER || 'admin';
const PASS = process.env.PX_PASS || 'BabaYaga#878';
const MAINJS = '/home/thomas/ParanoidX/dashboard/assets/js/main.js';

const elements = {};
function mkEl(id) {
  return { id, innerHTML: '', textContent: '', value: '', className: '', style: {},
    classList: { add(){}, remove(){}, toggle(){} }, addEventListener(){}, appendChild(){},
    querySelector(){ return mkEl('x'); }, querySelectorAll(){ return []; },
    dataset: {}, checked: false, disabled: false, focus(){}, setAttribute(){},
    insertAdjacentHTML(pos, h) { this.innerHTML += h; } };
}
global.document = {
  getElementById: (id) => (elements['#' + id] = elements['#' + id] || mkEl(id)),
  querySelector: (sel) => (elements[sel] = elements[sel] || mkEl(sel)),
  querySelectorAll: () => [],
  createElement: (t) => { const e = mkEl(t); let _t = '';
    Object.defineProperty(e, 'textContent', { get: () => _t,
      set: v => { _t = v; e.innerHTML = String(v).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;'); } });
    return e; },
  addEventListener(){}, readyState: 'complete', body: mkEl('body'), hidden: false
};
const REAL_FETCH = global.fetch;
let COOKIE = '';
global.fetch = async function(url, opts) {
  opts = Object.assign({}, opts || {});
  opts.headers = Object.assign({}, opts.headers || {});
  if (COOKIE && !opts.headers['Cookie']) opts.headers['Cookie'] = COOKIE;
  const r = await REAL_FETCH(BASE + url, opts);
  const sc = r.headers.get('set-cookie');
  if (sc) COOKIE = sc.split(';')[0];
  return { ok: r.ok, status: r.status, headers: r.headers, json: r.json.bind(r), text: r.text.bind(r) };
};
global.window = { location: { pathname: '/dashboard/' }, addEventListener(){}, dispatchEvent(){} };
global.location = global.window.location;
global.history = { pushState(){} };
global.localStorage = { getItem: () => null, setItem(){}, removeItem(){} };
global.navigator = { clipboard: { writeText: async () => {} } };
global.prompt = () => null; global.confirm = () => true;

let src = require('fs').readFileSync(MAINJS, 'utf8');
src = src.replace(/if\(document\.readyState===[\s\S]*$/, '\nglobal.__D=D;');
eval(src);
const D = global.__D;

const PAGES = ['dashboard','monitor','protocols','transport','onion','bridge','bridge-control',
  'logs','metrics','invites','users','audit','settings','network','config','vpn1','vpn2','system-config'];
const pages = process.argv.slice(2).length ? process.argv.slice(2) : PAGES;

(async () => {
  const lr = await REAL_FETCH(`${BASE}/api/auth/login`, { method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({ username: USER, password: PASS }) });
  D.token = (await lr.json()).access_token;

  let total = 0; const bad = [];
  for (const page of pages) {
    try {
      await Promise.race([ D.load(page, true),
        new Promise((_, rej) => setTimeout(() => rej(new Error('TIMEOUT')), 15000)) ]);
      const html = elements['#main'] ? elements['#main'].innerHTML : '';
      total += html.length;
      if (/^<div class="loading">/.test(html) || html.length < 100) bad.push(`${page}(${html.length})`);
      else console.log(`  ${page.padEnd(16)} ${String(html.length).padStart(6)} chars OK`);
    } catch (e) { bad.push(`${page}:${e.message}`); }
  }
  console.log(`\nTOTAL ${total} chars | pages: ${pages.length - bad.length}/${pages.length} OK`);
  if (bad.length) { console.log('PROBLEMS: ' + bad.join(', ')); process.exit(1); }
})();
