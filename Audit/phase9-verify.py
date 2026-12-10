#!/usr/bin/env python3
"""phase9 独立复核脚本（只读分析，不改模块）。

复核第八阶段报告 / decoupling / dedup 中的关键断言：
 1. script-path 是否全部指向仓库 raw（VanXQ/sr-moudules）
 2. 三模块 MITM 集合是否两两不交、并集是否等于合集
 3. [Rule] REJECT 掩盖的 URL Rewrite host 数（45）与 MITM host 数（62）是否仍成立
 4. Script 名是否唯一、是否跨模块重名
 5. 各模块各段行数
 6. 未删冗余项的现况：302 行数、Map Local×URL Rewrite 配对数、
    Body 重复 pattern 组数、*.x 通配符冗余数、mid-* 条目数、
    未锚定/明文 http URL Rewrite 行数、https token 无 MITM 覆盖数
 7. 跨模块 KEYWORD 保留 4 行是否仍在
用法：python3 Audit/phase9-verify.py
"""
import re, sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = {
    "single": ROOT / "Van-ADBlock.sgmodule",
    "Base": ROOT / "Van-Base.sgmodule",
    "App": ROOT / "Van-AppCleanup.sgmodule",
    "YT": ROOT / "Van-YouTube.sgmodule",
}
SECTIONS = ["Rule", "URL Rewrite", "Header Rewrite", "Body Rewrite", "Script", "Map Local", "MITM"]


def parse(path):
    secs = defaultdict(list)
    cur = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.match(r"^\[(.+)\]$", line)
        if m:
            cur = m.group(1)
            continue
        if cur:
            secs[cur].append(line)
    return secs


def regdom(host):
    host = host.strip().lower().strip("*").strip(".")
    parts = host.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def hosts_from_urlrw(line):
    """从 URL Rewrite 行的 pattern 部分提取 host token（近似 build.py 的 _urlrw_pattern）。"""
    pat = line.split(" ", 1)[0]
    pat = pat.lstrip("^")
    pat = re.sub(r"^https?\??:?//", "", pat)
    pat = pat.replace("\\/", "/").replace("\\.", ".")
    host = pat.split("/")[0]
    host = re.sub(r"^\((\?:)?", "", host)
    toks = set()
    for t in re.split(r"[^A-Za-z0-9.*-]+", host):
        if t and "." in t:
            toks.add(t.strip("*").strip("."))
    return toks


def mitm_hosts(lines):
    out = set()
    for ln in lines:
        if ln.startswith("hostname"):
            rhs = ln.split("=", 1)[1].replace("%APPEND%", "")
            for h in rhs.split(","):
                h = h.strip()
                if h:
                    out.add(h)
    return out


def rule_reject_domains(rule_lines):
    """返回 [Rule] 中动作为 REJECT 的行所覆盖的域名集合（DOMAIN / DOMAIN-SUFFIX / KEYWORD 近似处理）。"""
    doms = set()
    for ln in rule_lines:
        parts = [p.strip() for p in ln.split(",")]
        if len(parts) >= 3 and parts[-1].upper() == "REJECT":
            doms.add(parts[1].lower())
    return doms


def covered(host, reject_doms):
    """host 是否被任一 REJECT 域名覆盖（DOMAIN 精确、SUFFIX 后缀、KEYWORD 子串近似）。"""
    h = host.lower().strip("*").strip(".")
    for d in reject_doms:
        d = d.lower()
        if h == d or h.endswith("." + d) or d in h:
            return True
    return False


def main():
    mods = {k: parse(p) for k, p in FILES.items()}
    print("== 1. 各模块各段行数 ==")
    for name, secs in mods.items():
        print(f"  {name}: " + ", ".join(f"{s}={len(secs.get(s, []))}" for s in SECTIONS))

    print("\n== 2. script-path 审计 ==")
    all_sp = []
    for name, secs in mods.items():
        for ln in secs.get("Script", []):
            m = re.search(r"script-path=(\S+)", ln)
            if m:
                all_sp.append((name, m.group(1)))
    print(f"  script-path 总条目（四文件合计，合集重复计）: {len(all_sp)}")
    non_repo = [(n, u) for n, u in all_sp if "raw.githubusercontent.com/VanXQ/sr-moudules" not in u]
    print(f"  非仓库 raw 的条目: {len(non_repo)}")
    for n, u in non_repo:
        print(f"    !! {n}: {u}")
    uniq = sorted({u for _, u in all_sp})
    print(f"  去重后 script-path URL 数: {len(uniq)}")
    for u in uniq:
        print(f"    {u}")

    print("\n== 3. Script 名唯一性 ==")
    names = Counter()
    for name, secs in mods.items():
        for ln in secs.get("Script", []):
            nm = ln.split("=")[0].strip()
            names[nm] += 1
    dup = {k: v for k, v in names.items() if v > 1}
    print(f"  拆分三模块 Script 名总数: {sum(1 for _ in mods['Base'].get('Script', [])) + len(mods['App'].get('Script', [])) + len(mods['YT'].get('Script', []))}")
    print(f"  重名: {dup if dup else '无'}")

    print("\n== 4. MITM 集合 ==")
    mitm = {k: mitm_hosts(v.get("MITM", [])) for k, v in mods.items()}
    for k, s in mitm.items():
        print(f"  {k}: {len(s)} 个 host（含排除项）")
    inter = {
        "Base∩App": mitm["Base"] & mitm["App"],
        "Base∩YT": mitm["Base"] & mitm["YT"],
        "App∩YT": mitm["App"] & mitm["YT"],
    }
    for k, v in inter.items():
        print(f"  {k}: {len(v)} {sorted(v) if v else ''}")
    union = mitm["Base"] | mitm["App"] | mitm["YT"]
    print(f"  三模块并集 == 合集: {union == mitm['single']}（并集 {len(union)}，合集 {len(mitm['single'])}）")
    if union != mitm["single"]:
        print(f"    仅合集有: {sorted(mitm['single'] - union)}")
        print(f"    仅拆分有: {sorted(union - mitm['single'])}")

    print("\n== 5. [Rule] REJECT 掩盖复核（合集口径） ==")
    rej = rule_reject_domains(mods["single"].get("Rule", []))
    print(f"  REJECT 域名行数: {len(rej)}")
    # 5a. URL Rewrite host 被掩盖
    urlrw_hosts = Counter()
    for ln in mods["single"].get("URL Rewrite", []):
        for h in hosts_from_urlrw(ln):
            urlrw_hosts[h] += 1
    masked_urlrw = {h for h in urlrw_hosts if covered(h, rej)}
    print(f"  URL Rewrite 涉及 host（去重）: {len(urlrw_hosts)}，其中被 REJECT 掩盖: {len(masked_urlrw)}")
    print(f"    被掩盖 host 列表: {sorted(masked_urlrw)}")
    # 5b. MITM host 被掩盖
    masked_mitm = {h for h in mitm["single"] if covered(h, rej)}
    print(f"  MITM host 被 REJECT 掩盖: {len(masked_mitm)}")
    print(f"    被掩盖 MITM host 列表: {sorted(masked_mitm)}")

    print("\n== 6. 未删冗余项现况（合集口径） ==")
    urlrw = mods["single"].get("URL Rewrite", [])
    n302 = sum(1 for ln in urlrw if re.search(r"\s302(\s|$)", ln))
    print(f"  302 行: {n302}")
    n_unanch = sum(1 for ln in urlrw if not ln.startswith("^"))
    n_http = sum(1 for ln in urlrw if ln.startswith("http://"))
    print(f"  未锚定 URL Rewrite 行: {n_unanch}；明文 http:// 开头: {n_http}")
    # Map Local × URL Rewrite 同端点配对（host 注册域交集近似）
    ml_hosts = Counter()
    for ln in mods["single"].get("Map Local", []):
        pat = ln.split(" ", 1)[0].lstrip("^")
        pat = re.sub(r"^https?\??:?//", "", pat).replace("\\/", "/").replace("\\.", ".")
        host = pat.split("/")[0]
        for t in re.split(r"[^A-Za-z0-9.*-]+", host):
            if t and "." in t:
                ml_hosts[regdom(t.strip("*").strip("."))] += 1
    urlrw_regdoms = Counter()
    for ln in urlrw:
        for h in hosts_from_urlrw(ln):
            urlrw_regdoms[regdom(h)] += 1
    shared = set(ml_hosts) & set(urlrw_regdoms)
    print(f"  Map Local 与 URL Rewrite 共享注册域: {len(shared)} 个（配对数须按端点逐条核对，见正文）")
    # Body 重复 pattern
    body = mods["single"].get("Body Rewrite", [])
    pats = Counter()
    for ln in body:
        m = re.match(r"^(\S+)\s+url\s+script-path", ln)
        if m:
            pats[m.group(1)] += 1
        else:
            pats[ln.split(" ")[0]] += 1
    dup_body = {k: v for k, v in pats.items() if v > 1}
    print(f"  Body Rewrite 行: {len(body)}；重复 pattern 组: {len(dup_body)}，涉及行: {sum(dup_body.values())}")
    for k, v in dup_body.items():
        print(f"    ×{v} {k}")
    # MITM 通配符
    wild = [h for h in mitm["single"] if h.startswith("*.")]
    mid = [h for h in mitm["single"] if "*" in h[1:-1] or (h.startswith("*") and not h.startswith("*."))]
    print(f"  MITM *. 前缀通配符: {len(wild)} 个；mid-*（* 不在首位或非 *. 形）: {len(mid)} 个")
    print(f"    mid-* 列表: {sorted(mid)}")
    # https token 无 MITM 覆盖
    all_tokens = set()
    for sec in ("URL Rewrite", "Body Rewrite", "Script", "Map Local"):
        for ln in mods["single"].get(sec, []):
            for tok in re.findall(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", ln):
                if "." in tok:
                    all_tokens.add(tok.lower())
    uncovered = {t for t in all_tokens if not any(
        (t == h.lower().strip("*").strip(".") or t.endswith("." + h.lower().strip("*").strip("."))
         or h.lower().startswith("*.") and t.endswith("." + h.lower()[2:]))
        for h in mitm["single"])}
    print(f"  各段出现的域名 token 总数: {len(all_tokens)}；无 MITM 覆盖的 token（近似口径）: {len(uncovered)}")
    # 跨模块 KEYWORD 保留 4 行
    print("\n== 7. 跨模块 KEYWORD 保留 4 行 ==")
    for kw in ("-be-pack-sign.pglstatp-toutiao.com", "api-access.pangolin-sdk-toutiao.com",
               "log-api.pangolin-sdk-toutiao-b.com", "log-api.pangolin-sdk-toutiao.com"):
        where = [n for n, s in mods.items() if any(kw in ln for ln in s.get("Rule", []))]
        print(f"  {kw}: 在 {where}")

    print("\n== 8. 逐段多重集等价（拆分并集 vs 合集） ==")
    for sec in ("Rule", "URL Rewrite", "Header Rewrite", "Body Rewrite", "Script", "Map Local"):
        union_c = Counter(mods["Base"].get(sec, [])) + Counter(mods["App"].get(sec, [])) + Counter(mods["YT"].get(sec, []))
        single_c = Counter(mods["single"].get(sec, []))
        print(f"  [{sec}]: {'一致' if union_c == single_c else '不一致！'}（拆分 {sum(union_c.values())} vs 合集 {sum(single_c.values())}）")
        if union_c != single_c:
            print(f"    仅拆分: {list((union_c - single_c).elements())[:5]}")
            print(f"    仅合集: {list((single_c - union_c).elements())[:5]}")


if __name__ == "__main__":
    sys.exit(main())
