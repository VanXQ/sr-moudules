// @lossless:start
// Standalone Shadowrocket scripts cannot import a shared codec.
// Generated from src/lib/lossless.js by tools/build_repo.py — do not hand-edit.
const lossless = (() => {
  const prefix = "__SR_INT__";
  const maybeUnsafeNum = /(?:^|[{:,[\s])-?(?:\d{16}|(?:0|[1-9]\d*)(?:\.\d+)?[eE][+-]?\d{3})/;
  const escCheck = /\\u00(?:5f|53|52|49|4e|54)/i;
  function create() {
    const integers = [];
    let unsafe = false;
    function abort() {
      unsafe = true;
      throw new Error("unsafe JSON round trip");
    }
    function parse(raw) {
      if (!maybeUnsafeNum.test(raw)) {
        return JSON.parse(raw);
      }
      const len = raw.length;
      const parts = [];
      let last = 0;
      let i = 0;
      const hasEsc = raw.indexOf("\\u00") !== -1;
      const hasPrefix = raw.indexOf(prefix) !== -1;
      while (i < len) {
        const ch = raw.charCodeAt(i);
        if (ch === 34) {
          const start = i++;
          let esc = false;
          while (i < len) {
            const c = raw.charCodeAt(i++);
            if (c === 92) { esc = true; i++; }
            else if (c === 34) break;
          }
          if (hasPrefix) {
            const p = raw.indexOf(prefix, start);
            if (p !== -1 && p < i) abort();
          }
          if (esc && hasEsc) {
            const tok = raw.slice(start, i);
            if (escCheck.test(tok) && JSON.parse(tok).includes(prefix)) abort();
          }
        } else if (ch === 45 || (ch >= 48 && ch <= 57)) {
          const start = i++;
          let hasDotOrExp = false;
          while (i < len) {
            const c = raw.charCodeAt(i);
            if (c >= 48 && c <= 57) i++;
            else if (c === 46 || c === 101 || c === 69 || c === 43 || c === 45) { hasDotOrExp = true; i++; }
            else break;
          }
          if (i - start >= 16 || hasDotOrExp) {
            const token = raw.slice(start, i);
            const num = Number(token);
            if (!Number.isFinite(num)) abort();
            if (!hasDotOrExp && !Number.isSafeInteger(num)) {
              let next = i;
              while (next < len) {
                const w = raw.charCodeAt(next);
                if (w === 32 || w === 9 || w === 10 || w === 13) next++;
                else break;
              }
              if (next < len && raw.charCodeAt(next) === 58) abort();
              parts.push(raw.slice(last, start), '"' + prefix + (integers.push(token) - 1) + '"');
              last = i;
            }
          }
        } else {
          i++;
        }
      }
      if (last === 0) return JSON.parse(raw);
      parts.push(raw.slice(last));
      return JSON.parse(parts.join(""));
    }
    function stringify(value) {
      if (unsafe) abort();
      const json = JSON.stringify(value);
      if (!integers.length) return json;
      const output = json.replace(/"__SR_INT__(\d+)"/g, (_, idx) => integers[idx] || abort());
      if (output.includes(prefix)) abort();
      return output;
    }
    return { parse, stringify };
  }
  const def = create();
  return { parse: def.parse, stringify: def.stringify, create };
})();
// @lossless:end
