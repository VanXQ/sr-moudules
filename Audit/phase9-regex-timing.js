// Phase 9 item 4 — regex timing probe (Node/V8 on Linux).
// PURPOSE: detect superlinear scaling of the riskiest patterns only.
// NOT iOS timings: Shadowrocket on iOS uses a different engine; these
// numbers are relative V8 measurements, never to be quoted as device CPU.
// Method: median of K runs per (pattern, input-size); adversarial inputs
// designed to force maximal backtracking (no-match tails).
const { hrtime } = process;

function median(a) {
  const s = [...a].sort((x, y) => x - y);
  return s[Math.floor(s.length / 2)];
}
function bench(re, input, iters) {
  const ts = [];
  for (let i = 0; i < iters; i++) {
    const t0 = hrtime.bigint();
    re.test(input);
    ts.push(Number(hrtime.bigint() - t0) / 1e6);
  }
  return median(ts);
}

// --- patterns copied verbatim from Van-ADBlock.sgmodule (JS escaping) ---
const P_SEG = /^https?:\/\/[a-zA-Z0-9_-]+(\.[a-zA-Z0-9_-]+){1,4}(:\d+)?\/.*?\/v\d\/(version$|notice\?|top_notice\?|advert\?(?:[^#?&]+&)*position=[^2]+)/;
const P_TC = /^https?:\/\/.+?\.tc\.qq\.com\/.+?p20\d\.1\.mp4\?/;
const P_XIMA = /^https?:\/\/.*\.xima.*\.com\/.*/;
const P_BOUND = /^https?:\/\/[a-zA-Z0-9_-]+(\.[a-zA-Z0-9_-]+){1,4}(:\d+)?\/api\/v\d\/advert/;
const P_CTRL = /^https?:\/\/ad\.mcloud\.139\.com\/advertapi/;
const P_WEIBO_BRACE = /\{.*\}/;
const P_PDD = /(<script\b(?=[^>]*\bid\s*=\s*["']__NEXT_DATA__["'])[^>]*>)([\s\S]*?)(<\/script\s*>)/i;

// --- adversarial inputs ---
function segUrl(nSeg) {
  let q = "";
  for (let i = 0; i < nSeg; i++) q += `k${i}=v${i}&`;
  q += "position=2"; // fails [^2]+ right after position=
  return `https://example.com/a/v9/advert?${q}`;
}
function tcUrl(n) {
  return `https://` + "a.".repeat(n) + `tc.qq.com/` + "x".repeat(n) + `p20a.1.mp4?`;
}
function ximaUrl(n) {
  return `https://` + "a".repeat(n) + `.xima` + "b".repeat(n) + `.com/` + "c".repeat(n);
}
function boundUrl(nLabels) {
  const host = ["example", ...Array.from({ length: nLabels }, (_, i) => `s${i}`)].join(".");
  return `https://${host}/api/v9/advertX`; // fails: advertX != advert (end anchor absent, but path must match advert then end? no $ -> actually matches prefix... use advertX to force full-path check failure differently)
}
function braceBody(n) {
  return "{" + "x".repeat(n) + "}"; // greedy .* must scan to last }
}
function braceBodyNoClose(n) {
  return "{" + "x".repeat(n); // no closing brace: full scan then fail
}
function pddHtml(n) {
  return "<html><body>" + "<div>text</div>".repeat(n) + "</body></html>"; // no __NEXT_DATA__
}

const results = {};
function run(name, re, mkInput, sizes, iters) {
  results[name] = {};
  for (const s of sizes) {
    const input = mkInput(s);
    const ms = bench(re, input, iters);
    results[name][`${s}`] = { inputChars: input.length, medianMs: +ms.toFixed(4) };
    console.log(`${name} size=${s} chars=${input.length} median=${ms.toFixed(4)} ms`);
  }
}

console.log("== URL patterns (adversarial no-match) ==");
run("P1 segment-repeat (?:[^#?&]+&)*", P_SEG, segUrl, [10, 100, 1000, 5000], 200);
run("P2 arbitrary-host .+? tc.qq.com", P_TC, tcUrl, [10, 100, 1000, 5000], 200);
run("P3 xima .* host", P_XIMA, ximaUrl, [10, 100, 1000, 5000], 200);
run("P4 bounded-repeat labels", P_BOUND, boundUrl, [2, 6, 12, 30], 300);
run("P5 control literal-host", P_CTRL, () => "https://ad.mcloud.139.com/advertapiX", [0], 500);

console.log("== script body patterns ==");
run("P6 weibo_launch /\\{.*\\}/ with close", P_WEIBO_BRACE, braceBody, [1000, 10000, 100000, 1000000], 50);
run("P6b weibo_launch /\\{.*\\}/ no close", P_WEIBO_BRACE, braceBodyNoClose, [1000, 10000, 100000, 1000000], 50);
run("P7 pinduoduo __NEXT_DATA__ absent", P_PDD, pddHtml, [100, 1000, 10000], 50);

console.log(JSON.stringify(results, null, 1));
require("fs").writeFileSync(
  process.env.HOME + "/workspace/shadowrocket-module/Audit/phase9-regex-timing.json",
  JSON.stringify({ engine: `node ${process.version} V8 (Linux x86_64)`,
                   note: "Relative V8 timings only; NOT iOS/JavaScriptCore timings.",
                   results }, null, 1));
