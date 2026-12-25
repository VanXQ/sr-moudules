#!/usr/bin/env python3
"""phase9 掩盖关系复核（方法二）：复用 build.py 的 token 提取语义。

build.py 的 _hosts_from_line / _mitm_covers 是逐字复制（仅去掉了对全局变量
的依赖）；Rule 覆盖语义按 Shadowrocket 规则类型定义：
  DOMAIN        精确相等
  DOMAIN-SUFFIX host == value 或 host 以 '.'+value 结尾
  DOMAIN-KEYWORD value 为 host 的子串
  URL-REGEX / AND 行不参与（正则无法做集合包含判定，单独计数）
  IP-CIDR 不参与（域名 host 不受其覆盖）
口径说明见输出。
"""
import re, sys
from collections import defaultdict, Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

_DOMAIN_RE = re.compile(r'[a-z0-9\-]+(?:\.[a-z0-9\-]+)+')

def _expand_alternation(s):
    m = re.search(r'\((?:\?:)?([^()]*\|[^()]*)\)', s)
    if not m:
        return [s]
    out = []
    for alt in m.group(1).split('|'):
        out.extend(_expand_alternation(s[:m.start()] + alt + s[m.end():]))
    return out

def _hosts_from_line(line):
    """逐字复制自 build.py（2026-12-10 版）。"""
    s = line.replace('\\.', '.').replace('\\/', '/')
    m = re.search(r'(https?)\??://', s)
    if not m: return []
    scheme = m.group(1)
    rest = s[m.end():]
    hostpart = re.split(r'[/\s\'",#]', rest, 1)[0].lstrip('^')
    if '?' in hostpart:
        _ms = list(_DOMAIN_RE.finditer(hostpart.lower()))
        if _ms and _ms[-1].end() <= hostpart.index('?'):
            hostpart = hostpart[:hostpart.index('?')]
    out = []
    for h in _expand_alternation(hostpart):
        matches = list(_DOMAIN_RE.finditer(h.lower()))
        if not matches: continue
        tail = matches[-1].group(0)
        prefix = h[:matches[-1].start()]
        plabels = re.findall(r'[a-z0-9]+', prefix)
        regex_junk = bool(re.search(r'[\.\*\+\?\[\]\(\)\{\}\|\\]', prefix))
        if not regex_junk and plabels:
            out.append((''.join(plabels) + '.' + tail, False, scheme))
            out.append((tail, False, scheme))
        elif regex_junk:
            out.append(('*. ' + tail, True, scheme))
        else:
            out.append((tail, False, scheme))
    seen, res = set(), []
    for t, w, sc in out:
        t = t.replace('*. ', '*.')
        if (t, w) not in seen:
            seen.add((t, w)); res.append((t, w, sc))
    return res

def _mitm_covers(mitm, token, token_wild):
    m = mitm.lstrip('-').lower()
    t = token.lower()
    if token_wild:
        s = t.lstrip('*.')
        if '*' not in m:
            return m == s or m.endswith('.' + s)
        ms = m.lstrip('*.')
        return ms == s or ms.endswith('.' + s) or s.endswith('.' + ms)
    if '*' not in m:
        return t == m
    pat = re.escape(m).replace(r'\*', '.*')
    return re.fullmatch(pat, t) is not None

def parse(path):
    secs = defaultdict(list); cur = None
    for raw in Path(path).read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'): continue
        m = re.match(r'^\[(.+)\]$', line)
        if m: cur = m.group(1); continue
        if cur: secs[cur].append(line)
    return secs

def rule_cover_sets(rule_lines):
    """返回 (domain_exact, suffixes, keywords, regex_rows, and_rows)。"""
    exact, suffix, kw, rx, andr = set(), set(), set(), 0, 0
    for ln in rule_lines:
        if ln.startswith('AND,'):
            andr += 1
            continue
        parts = [p.strip() for p in ln.split(',')]
        if len(parts) < 3: continue
        typ, val, act = parts[0], parts[1].lower(), parts[-1].upper()
        if act != 'REJECT': continue
        if typ == 'DOMAIN': exact.add(val)
        elif typ == 'DOMAIN-SUFFIX': suffix.add(val)
        elif typ == 'DOMAIN-KEYWORD': kw.add(val)
        elif typ == 'URL-REGEX': rx += 1
    return exact, suffix, kw, rx, andr

def rule_covers_host(h, exact, suffix, kw):
    h = h.lower().lstrip('*.')
    if h in exact: return True
    if any(h == s or h.endswith('.' + s) for s in suffix): return True
    if any(k in h for k in kw): return True
    return False

def main():
    mods = {n: parse(ROOT / f) for n, f in
            [('single', 'Van-ADBlock.sgmodule'), ('Base', 'Van-Base.sgmodule'),
             ('App', 'Van-AppCleanup.sgmodule'), ('YT', 'Van-YouTube.sgmodule')]}
    single = mods['single']
    exact, suffix, kw, rx_rows, and_rows = rule_cover_sets(single['Rule'])
    print(f"[Rule] REJECT: DOMAIN={len(exact)} SUFFIX={len(suffix)} KEYWORD={len(kw)} "
          f"URL-REGEX={rx_rows} AND={and_rows}（后两类不参与集合覆盖判定）")

    # --- 5a. URL Rewrite host 被掩盖 ---
    urlrw_tokens = {}  # token -> set(schemes)
    for ln in single['URL Rewrite']:
        for t, w, sc in _hosts_from_line(ln):
            urlrw_tokens.setdefault((t, w), set()).add(sc)
    print(f"\nURL Rewrite 提取到去重 host token: {len(urlrw_tokens)} "
          f"（其中通配 token: {sum(1 for (_, w) in urlrw_tokens if w)}）")
    masked = {}
    for (t, w), scs in urlrw_tokens.items():
        if rule_covers_host(t, exact, suffix, kw):
            masked[(t, w)] = scs
    print(f"被 [Rule] REJECT 掩盖的 URL Rewrite host token: {len(masked)}")
    for (t, w), scs in sorted(masked.items()):
        print(f"  {'*' if w else ' '} {t}  schemes={sorted(scs)}")
    # 仅 https(s?) token 口径
    masked_https = {k: v for k, v in masked.items() if 'https' in v}
    print(f"其中 scheme 含 https 的: {len(masked_https)}")

    # --- 5b. MITM host 被掩盖 ---
    def mitm_hosts(lines):
        out = set()
        for ln in lines:
            if ln.startswith('hostname'):
                rhs = ln.split('=', 1)[1].replace('%APPEND%', '')
                out |= {h.strip() for h in rhs.split(',') if h.strip()}
        return out
    mitm = mitm_hosts(single['MITM'])
    print(f"\nMITM host 总数: {len(mitm)}")
    masked_mitm = set()
    for h in mitm:
        if h.startswith('-'):
            continue  # 排除项不参与
        # 通配 MITM host：取其字面最长后缀做覆盖判定（保守近似）
        probe = h.lower()
        # 去掉所有 '*' 后取最长连续域名段
        segs = [s for s in re.split(r'\*', probe) if s]
        cands = set()
        for s in segs:
            s = s.strip('.')
            if '.' in s:
                cands.add(s)
                cands.add('.'.join(s.split('.')[-2:]))
        cands.add(probe.strip('*.').strip('.'))
        if any(rule_covers_host(c, exact, suffix, kw) for c in cands if c):
            masked_mitm.add(h)
    print(f"被 [Rule] REJECT 掩盖的 MITM host（字面后缀口径）: {len(masked_mitm)}")
    for h in sorted(masked_mitm):
        print(f"  {h}")
    # 严格口径：仅当 MITM host 字面（去 * 后）本身被覆盖
    strict = {h for h in mitm if not h.startswith('-')
              and rule_covers_host(h.lower(), exact, suffix, kw)}
    print(f"严格口径（MITM host 去 * 后整体被覆盖）: {len(strict)}")

    # --- 5c. 掩盖关系的模块归属：掩盖方与被掩盖方是否同模块 / 掩盖方是否在先加载模块 ---
    print("\n掩盖方所在模块（对 5a 的被掩盖 token）：")
    per_mod = {}
    for name in ('Base', 'App', 'YT'):
        e, s2, k2, _, _ = rule_cover_sets(mods[name]['Rule'])
        per_mod[name] = (e, s2, k2)
    for (t, w) in sorted(masked):
        owners = [m for m in ('Base', 'App', 'YT')
                  if rule_covers_host(t, *per_mod[m])]
        print(f"  {t}: 掩盖方在 {owners}")

    # --- 6. MITM 通配符冗余复核 ---
    print("\nMITM 通配符复核：")
    wild = [h for h in mitm if h.startswith('*.')]
    print(f"  *. 前缀通配符条目: {len(wild)}")
    # 冗余定义：某 MITM host 被另一 MITM 通配符条目覆盖（且不是自身）
    redundant = []
    for h in mitm:
        if h.startswith('-'): continue
        for w in wild:
            if w == h: continue
            if _mitm_covers(w, h, False):
                redundant.append((h, w)); break
    print(f"  被另一 *. 通配符覆盖的 MITM host（冗余候选）: {len(redundant)}")
    for h, w in sorted(redundant):
        print(f"    {h}  <- {w}")
    # mid-*：* 出现在除首位 *. 以外的位置
    mid = [h for h in mitm if '*' in h[1:] or (h.startswith('*') and not h.startswith('*.'))]
    print(f"  mid-* 条目（* 不在首位、或首位 * 后不跟 .）: {len(mid)}")
    for h in sorted(mid): print(f"    {h}")
    # 裸域被 *. 覆盖的检查：裸域 host 是否同时有 *. 同域条目
    bare_covered = [h for h in mitm if '*' not in h and not h.startswith('-')
                    and any(_mitm_covers(w, h, False) for w in wild if w != h)]
    print(f"  裸域同时被 *. 同域覆盖: {len(bare_covered)} -> {sorted(bare_covered)}")

    # --- 6b. https token 无 MITM 覆盖（build.py usage token 口径） ---
    print("\nhttps token 无 MITM 覆盖（build.py _hosts_from_line + _mitm_covers 口径）：")
    usage = set()
    for sec in ('URL Rewrite', 'Body Rewrite', 'Script', 'Map Local'):
        for ln in single.get(sec, []):
            for t, w, sc in _hosts_from_line(ln):
                if sc == 'https':
                    usage.add((t.lower(), w))
    uncovered = [(t, w) for (t, w) in usage
                 if not any(_mitm_covers(h, t, w) for h in mitm)]
    print(f"  https usage token 总数: {len(usage)}；无 MITM 覆盖: {len(uncovered)}")
    for t, w in sorted(uncovered):
        print(f"    {'*' if w else ' '} {t}")

if __name__ == '__main__':
    main()
