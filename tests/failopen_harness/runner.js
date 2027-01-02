'use strict';
/**
 * fail-open mock harness — runner
 *
 * Runs one production script (from ../../scripts/) inside a Node `vm` context
 * that stubs the Shadowrocket globals ($request / $response / $done /
 * $persistentStore / $notification / $httpClient / $task / $argument).
 * The script under test is NEVER modified; it is read and executed as-is.
 *
 * Records, per case:
 *   - how many times $done was called, and with what (summarised)
 *   - any uncaught exception (message + first stack line)
 *   - wall time (vm timeout 5000 ms guards infinite loops)
 *   - $persistentStore writes, $notification posts, $httpClient/$task calls
 *     (any of those is an outbound / side-effect event worth reporting)
 */

const fs = require('fs');
const path = require('path');
const vm = require('vm');

const SCRIPTS_DIR = path.resolve(__dirname, '..', '..', 'scripts');
const VM_TIMEOUT_MS = 5000;
const SETTLE_MS = 30; // max wait when timers or async completion remain pending
const scriptCache = new Map();

function getCompiledScript(scriptName, code) {
  const cached = scriptCache.get(scriptName);
  if (cached && cached.code === code) return cached.script;
  const script = new vm.Script(code, { filename: scriptName });
  scriptCache.set(scriptName, { code, script });
  return script;
}

function summariseDoneArg(arg) {
  if (arg === undefined) return '<no arg>';
  if (arg === null) return 'null';
  if (typeof arg !== 'object') return String(arg).slice(0, 120);
  const keys = Object.keys(arg);
  if (keys.length === 0) return '{} (pass-through)';
  const parts = [];
  for (const k of keys) {
    const v = arg[k];
    if (k === 'body' && typeof v === 'string') parts.push(`body: string ${v.length} chars`);
    else if (k === 'body' && v instanceof Uint8Array) parts.push(`body: Uint8Array ${v.length} bytes`);
    else if (k === 'body') parts.push(`body: ${typeof v} ${v === undefined ? '(undefined)' : ''}`);
    else if (k === 'bodyBytes' && v instanceof Uint8Array) parts.push(`bodyBytes: Uint8Array ${v.length} bytes`);
    else if (k === 'headers' && v && typeof v === 'object') parts.push(`headers: {${Object.keys(v).join(', ')}}`);
    else if (k === 'response' && v && typeof v === 'object') {
      const rk = Object.keys(v).map((kk) => {
        if (kk === 'body' && typeof v[kk] === 'string') return `body: string ${v[kk].length} chars`;
        if (kk === 'body' && v[kk] instanceof Uint8Array) return `body: Uint8Array ${v[kk].length} bytes`;
        return `${kk}: ${JSON.stringify(v[kk])}`;
      });
      parts.push(`response: {${rk.join(', ')}}`);
    } else parts.push(`${k}: ${JSON.stringify(v)}`);
  }
  return `{ ${parts.join(', ')} }`;
}

function buildSandbox(c) {
  const store = new Map(Object.entries(c.store || {}));
  const rec = {
    doneCalls: [], storeWrites: [], notifications: [], httpCalls: [], consoleLines: [],
  };
  const trackedTimers = new Set();
  const trackedIntervals = new Set();
  const trackedSetTimeout = (fn, delay, ...args) => {
    const h = setTimeout((...a) => {
      trackedTimers.delete(h);
      if (typeof fn === 'function') fn(...a);
    }, delay, ...args);
    trackedTimers.add(h);
    return h;
  };
  const trackedClearTimeout = (h) => {
    trackedTimers.delete(h);
    clearTimeout(h);
  };
  const trackedSetInterval = (fn, delay, ...args) => {
    const h = setInterval(fn, delay, ...args);
    trackedIntervals.add(h);
    return h;
  };
  const trackedClearInterval = (h) => {
    trackedIntervals.delete(h);
    clearInterval(h);
  };
  const cleanupTimers = () => {
    for (const h of trackedTimers) clearTimeout(h);
    trackedTimers.clear();
    for (const h of trackedIntervals) clearInterval(h);
    trackedIntervals.clear();
  };
  const sandbox = {
    console: {
      log: (...a) => { rec.consoleLines.push(a.map((x) => String(x)).join(' ').slice(0, 300)); },
      error: (...a) => { rec.consoleLines.push('[error] ' + a.map((x) => String(x)).join(' ').slice(0, 300)); },
      warn: (...a) => { rec.consoleLines.push('[warn] ' + a.map((x) => String(x)).join(' ').slice(0, 300)); },
    },
    setTimeout: trackedSetTimeout,
    clearTimeout: trackedClearTimeout,
    setInterval: trackedSetInterval,
    clearInterval: trackedClearInterval,
    Uint8Array, JSON, Object, Array, Map, Set, Error, TypeError, RangeError,
    String, Number, Boolean, RegExp, Date, Math, Promise, Proxy, Symbol,
    TextEncoder, TextDecoder, DataView, ArrayBuffer, BigInt,
    $request: c.request && typeof c.request === 'object'
      ? { ...c.request, ...(c.request.headers && typeof c.request.headers === 'object' ? { headers: { ...c.request.headers } } : {}), ...(c.request.body instanceof Uint8Array ? { body: c.request.body.slice() } : {}) }
      : c.request,
    $response: c.response && typeof c.response === 'object'
      ? { ...c.response, ...(c.response.headers && typeof c.response.headers === 'object' ? { headers: { ...c.response.headers } } : {}), ...(c.response.body instanceof Uint8Array ? { body: c.response.body.slice() } : {}) }
      : c.response,
    $done: (arg) => { rec.doneCalls.push(arg === undefined ? undefined : arg); },
    $persistentStore: {
      read: (k) => (store.has(k) ? store.get(k) : null),
      write: (v, k) => { store.set(k, v); rec.storeWrites.push({ key: k, valuePreview: String(v).slice(0, 200) }); return true; },
    },
    $notification: {
      post: (title, sub, body, opts) => {
        rec.notifications.push({ title, sub, body: String(body || '').slice(0, 200) });
      },
    },
    // Outbound network stubs: record the attempt and fail it, like a
    // network that refuses. A script that calls these in its hot path
    // will show up here instead of silently reaching the internet.
    $httpClient: {
      get: (opts, cb) => { rec.httpCalls.push({ via: '$httpClient.get', url: opts && opts.url }); cb(new Error('mock: no network'), null, null); },
      post: (opts, cb) => { rec.httpCalls.push({ via: '$httpClient.post', url: opts && opts.url }); cb(new Error('mock: no network'), null, null); },
    },
    // Deliberately NOT defined: $task, $loon, $prefs, $notify, $environment,
    // $rocket, module, require. Under Shadowrocket none of those exist, so
    // `typeof x === "undefined"` checks in the scripts must see them as
    // undefined — that is what selects the Surge code path in the two
    // Maasea Env classes (defining $task would wrongly select QuanX and
    // make every YouTube case throw "$prefs is not defined").
    // $httpClient IS defined (Shadowrocket provides it) and records any
    // call; a script that touched $task.fetch would throw ReferenceError
    // here, which the harness records as an uncaught exception.
  };
  if ('argument' in c) sandbox.$argument = c.argument;
  if (c.globals) Object.assign(sandbox, c.globals);
  return { sandbox, rec, store, hasPendingTimers: () => trackedTimers.size > 0, cleanupTimers };
}

async function runCase(scriptName, code, c) {
  const { sandbox, rec, hasPendingTimers, cleanupTimers } = buildSandbox(c);
  const ctx = vm.createContext(sandbox);
  const t0 = Date.now();
  let uncaught = null;
  try {
    const script = getCompiledScript(scriptName, code);
    script.runInContext(ctx, { timeout: VM_TIMEOUT_MS });
  } catch (e) {
    uncaught = { message: String(e && e.message || e), stackTop: String((e && e.stack) || '').split('\n').slice(0, 3).join(' | ') };
  }
  // Drain microtasks and immediate callbacks (handles sync scripts and Promise-based
  // async scripts without idle sleep). Only sleep in 1 ms steps up to settleMs if
  // timers are pending or an async case has not yet emitted $done.
  await new Promise((r) => setImmediate(r));
  await new Promise((r) => setImmediate(r));
  const maxSettleMs = c.settleMs || SETTLE_MS;
  const deadline = Date.now() + maxSettleMs;
  while (Date.now() < deadline && (hasPendingTimers() || (c.settleMs && rec.doneCalls.length === 0))) {
    await new Promise((r) => setTimeout(r, 1));
    await new Promise((r) => setImmediate(r));
  }
  cleanupTimers();
  const elapsedMs = Date.now() - t0;
  return { id: c.id, script: scriptName, elapsedMs, uncaught, ...rec };
}

/** Evaluate one executed case against its declared expectation. */
function verdict(c, r) {
  const fails = [];
  const notes = [];
  if (r.uncaught) fails.push(`uncaught exception: ${r.uncaught.message}`);
  if (r.doneCalls.length !== 1) {
    fails.push(`$done called ${r.doneCalls.length} time(s), expected exactly 1`);
  }
  const doneArg = r.doneCalls[0];
  const doneSummary = r.doneCalls.length ? summariseDoneArg(doneArg) : '<none>';

  const bodyOf = (a) => {
    if (!a || typeof a !== 'object') return undefined;
    if (typeof a.body === 'string') return a.body;
    if (a.response && typeof a.response.body === 'string') return a.response.body;
    if (a.body instanceof Uint8Array || (a.response && a.response.body instanceof Uint8Array)) return '<binary>';
    return undefined;
  };

  if (r.doneCalls.length === 1) {
    switch (c.expect) {
      case 'passthrough': {
        const ok = doneArg && typeof doneArg === 'object' && Object.keys(doneArg).length === 0;
        if (!ok) fails.push(`expected $done({}) pass-through, got ${doneSummary}`);
        break;
      }
      case 'same': {
        const out = bodyOf(doneArg);
        const orig = c.response ? c.response.body : undefined;
        if (out === undefined) {
          // $done({}) on an unchanged body is also a valid pass-through.
          if (!(doneArg && typeof doneArg === 'object' && Object.keys(doneArg).length === 0)) {
            fails.push(`expected unchanged body or $done({}), got ${doneSummary}`);
          }
        } else if (orig instanceof Uint8Array) {
          const outBin = doneArg && (doneArg.body instanceof Uint8Array ? doneArg.body : (doneArg.response && doneArg.response.body instanceof Uint8Array ? doneArg.response.body : null));
          const sameBin = outBin && outBin.length === orig.length && outBin.every((b, idx) => b === orig[idx]);
          if (!sameBin) fails.push(`expected binary body unchanged (${orig.length} bytes), got ${doneSummary}`);
        } else if (typeof orig === 'string') {
          let same = out === orig;
          if (!same) {
            try { same = JSON.stringify(JSON.parse(out)) === JSON.stringify(JSON.parse(orig)); } catch (_) { same = false; }
          }
          if (!same) fails.push(`expected body unchanged, got ${doneSummary}`);
        }
        break;
      }
      case 'changed': {
        const out = bodyOf(doneArg);
        const orig = typeof c.response.body === 'string' ? c.response.body : undefined;
        if (out === undefined) fails.push(`expected modified body, got ${doneSummary}`);
        else if (orig !== undefined && out === orig) fails.push(`expected body to change, but it is byte-identical to input`);
        if (typeof c.check === 'function') {
          let detail = '';
          try { detail = c.check(doneArg, r) || ''; } catch (e) { fails.push(`check() threw: ${e.message}`); }
          if (detail) fails.push(detail);
        }
        break;
      }
      case 'headers': {
        if (!doneArg || typeof doneArg.headers !== 'object') fails.push(`expected $done({headers}), got ${doneSummary}`);
        else if (typeof c.check === 'function') {
          const detail = c.check(doneArg, r);
          if (detail) fails.push(detail);
        }
        break;
      }
      case 'empty200': {
        const resp = doneArg && doneArg.response;
        if (!resp || resp.status !== 200) fails.push(`expected $done({response:{status:200,...}}), got ${doneSummary}`);
        break;
      }
      case 'notify-exit': {
        const ok = doneArg && typeof doneArg === 'object' && Object.keys(doneArg).length === 0;
        if (!ok) fails.push(`expected $done({}) exit, got ${doneSummary}`);
        if (r.notifications.length === 0) fails.push('expected a $notification.post, got none');
        break;
      }
      case 'any': break;
      default: fails.push(`unknown expectation ${c.expect}`);
    }
  }

  if (c.expectNoOutbound !== false) {
    if (r.httpCalls.length) fails.push(`unexpected outbound network call: ${JSON.stringify(r.httpCalls)}`);
  }
  if (c.expectNoNotification !== false && r.notifications.length && c.expect !== 'notify-exit') {
    fails.push(`unexpected $notification.post: ${JSON.stringify(r.notifications)}`);
  }
  if (r.elapsedMs > 2000) notes.push(`slow: ${r.elapsedMs} ms`);
  return { pass: fails.length === 0, fails, notes, doneSummary };
}

function loadScript(name) {
  return fs.readFileSync(path.join(SCRIPTS_DIR, name), 'utf8');
}

module.exports = { runCase, verdict, loadScript, summariseDoneArg };
