// Probe: is an origin a secure context in the Electron runtime we actually ship?
//
// WHY THIS SCRIPT EXISTS
// `crypto.subtle` only exists in a secure context. Identity keys, ECDH chat and
// artwork signatures all die without it. Do NOT assume which origins qualify —
// measure it, in the real runtime, because the answer decides the whole
// deployment topology (localhost vs LAN vs overlay network vs HTTPS).
//
// USAGE (from the project root, so it picks up the local electron build):
//   npx electron <path-to-this-file> --no-sandbox
//   cat ~/.hermes/cache/scratch/secure-probe.json
//
// PITFALLS BAKED IN — each one cost a round trip:
//   * Electron's main process does NOT reliably reach stdout here. Write results
//     to a JSON file; do not console.log and expect to see it.
//   * A host that never answers will hang loadURL forever. Write a trace entry
//     BEFORE each await, so a hang is distinguishable from a crash.
//   * Use a short timeout around the electron invocation. A hang is a finding,
//     not something to sit on.
'use strict';
const { app, BrowserWindow } = require('electron');
const http = require('node:http');
const fs = require('node:fs');

const OUT = process.env.PROBE_OUT || '/home/thomas/.hermes/cache/scratch/secure-probe.json';
const PORT = Number(process.env.PROBE_PORT || 39411);

const trace = [];
const results = {};
const save = () => {
  try { fs.writeFileSync(OUT, JSON.stringify({ trace, results }, null, 2)); } catch {}
};

const server = http.createServer((_req, res) => {
  res.writeHead(200, { 'Content-Type': 'text/html' });
  res.end('<!doctype html><html><body>probe</body></html>');
});

// Hosts to test: loopback (known good) plus whatever the caller cares about.
const HOSTS = (process.env.PROBE_HOSTS || '127.0.0.1,localhost').split(',').map(s => s.trim()).filter(Boolean);

process.on('uncaughtException', e => {
  trace.push('UNCAUGHT: ' + e.message);
  save();
  app.quit();
});

app.whenReady().then(async () => {
  trace.push('app ready');
  save();
  await new Promise(r => server.listen(PORT, '0.0.0.0', r));
  trace.push('server listening on ' + PORT);
  save();

  const win = new BrowserWindow({
    show: false,
    webPreferences: { contextIsolation: true, nodeIntegration: false },
  });
  trace.push('window created');
  save();

  for (const host of HOSTS) {
    try {
      trace.push('loading ' + host);
      save();
      await win.loadURL(`http://${host}:${PORT}/`);
      trace.push('loaded ' + host);
      save();
      results[host] = await win.webContents.executeJavaScript(`({
        isSecureContext: window.isSecureContext,
        hasSubtle: !!(window.crypto && window.crypto.subtle),
      })`);
    } catch (e) {
      results[host] = { error: String(e && e.message).slice(0, 120) };
    }
    save();
  }

  // Verdict line so a human (or a grep) gets the answer without parsing JSON.
  for (const [host, r] of Object.entries(results)) {
    if (r.error) trace.push(`VERDICT ${host}: ERROR ${r.error}`);
    else if (r.isSecureContext && r.hasSubtle) trace.push(`VERDICT ${host}: USABLE (secure context, crypto.subtle present)`);
    else trace.push(`VERDICT ${host}: NOT USABLE (secure=${r.isSecureContext} subtle=${r.hasSubtle}) — honest crypto will throw here`);
  }
  save();
  app.quit();
});
