#!/usr/bin/env python3
"""URL 追踪参数清理候选规则 · 静态/模拟验证脚本（Phase 7 worker 2）.

模拟的 Shadowrocket [URL Rewrite] 语义（假设，见报告 §3，须真机验证）：
  - 规则按文件顺序评估，首条匹配胜出（每跳只应用一条规则）；
  - 动作 302：客户端收到重定向后重新请求新 URL，新请求再次进入
    改写引擎（302 链逐跳剥离，每跳去一个追踪参数）；
  - replacement 中的 $1/$2 为捕获组引用（模块现有 1,603 行 URL Rewrite
    中 0 行用过 $1，本脚本按 Surge 文档假设其可用——这是全组规则
    最大的未验证点，见报告 §6 验证项 V-1）；
  - 正则用 Python re 近似 ICU/NSRegularExpression：本文件只用了
    ^ $ (?:...) [...] *? 等两边共有的语法，未用 (?i) 与高级特性。

用法：python3 url-clean.test.py [--rules url-clean.rules]
退出码：0 = 全部通过；1 = 有失败。
"""
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_RULES = HERE / "url-clean.rules"
MAX_HOPS = 10


def load_rules(path):
    """解析候选规则文件，返回 [(pattern_str, replacement, action, lineno)]。"""
    rules = []
    for lineno, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(" ")
        assert len(parts) == 3, f"第 {lineno} 行不是 pattern replacement action 三段：{raw!r}"
        pattern, replacement, action = parts
        assert action == "302", f"第 {lineno} 行动作不是 302：{action}"
        assert "$" in replacement, f"第 {lineno} 行 replacement 未用捕获引用：{replacement}"
        rules.append((pattern, replacement, action, lineno))
    return rules


def to_python_replacement(sr_repl):
    """$1/$2 -> \\1/\\2（Python re.sub 语法）。"""
    return re.sub(r"\$(\d+)", r"\\\1", sr_repl)


def simulate(url, compiled, max_hops=MAX_HOPS):
    """模拟 302 链。返回 (final_url, hops, fired_linenos)。"""
    cur = url
    fired = []
    for _ in range(max_hops):
        hit = None
        for pattern, replacement, _action, lineno in compiled:
            if pattern.search(cur):
                hit = (pattern, replacement, lineno)
                break
        if hit is None:
            return cur, len(fired), fired
        pattern, replacement, lineno = hit
        new = pattern.sub(to_python_replacement(replacement), cur, count=1)
        if new == cur:  # 规则命中但未改变 URL：防循环，停住
            return cur, len(fired), fired
        fired.append(lineno)
        cur = new
    return cur, len(fired), fired  # 达到上限仍未收敛


# ---------------------------------------------------------------------------
# 用例：(名称, 输入 URL, 期望最终 URL, 类别)
#   strip = 应剥离；keep = 应原样不动（含“部分剥离、业务参数保留”在 strip 类里断言）
# ---------------------------------------------------------------------------
CASES = [
    # --- UTM 族：四个位置 ---
    ("utm-only/weibo", "https://weibo.com/u/123456?utm_source=weibo",
     "https://weibo.com/u/123456", "strip"),
    ("utm-first/weibo", "https://www.weibo.com/u/1?utm_source=x&id=99",
     "https://www.weibo.com/u/1?id=99", "strip"),
    ("utm-middle/weibo", "https://m.weibo.cn/u/1?id=99&utm_medium=social&pg=2",
     "https://m.weibo.cn/u/1?id=99&pg=2", "strip"),
    ("utm-last/weibo", "https://weibo.com/u/1?id=99&utm_campaign=summer",
     "https://weibo.com/u/1?id=99", "strip"),
    ("utm-x3-chain/xhs", "https://www.xiaohongshu.com/explore/abc?utm_source=x&utm_medium=y&utm_campaign=z",
     "https://www.xiaohongshu.com/explore/abc", "strip"),
    ("utm-variants/zhihu", "https://www.zhihu.com/q/1?utm_term=kw&utm_content=c&utm_id=123&x=1",
     "https://www.zhihu.com/q/1?x=1", "strip"),
    ("utm-http-scheme", "http://weibo.com/u/1?utm_source=x&id=2",
     "http://weibo.com/u/1?id=2", "strip"),
    # --- 点击 ID 族 ---
    ("fbclid+spm/taobao", "https://item.taobao.com/item.htm?id=123&fbclid=AbC123&spm=a1",
     "https://item.taobao.com/item.htm?id=123", "strip"),
    ("gclid-only/jd", "https://item.jd.com/10001.html?gclid=xyz",
     "https://item.jd.com/10001.html", "strip"),
    ("msclkid-first/pdd", "https://mobile.pinduoduo.com/goods.html?msclkid=abc&goods_id=777",
     "https://mobile.pinduoduo.com/goods.html?goods_id=777", "strip"),
    ("yclid-last/youtube", "https://www.youtube.com/watch?v=dQw4w9WgXcQ&yclid=123",
     "https://www.youtube.com/watch?v=dQw4w9WgXcQ", "strip"),
    ("mc_eid+mc_cid/zhihu", "https://www.zhihu.com/question/1?mc_eid=aa&mc_cid=bb&x=1",
     "https://www.zhihu.com/question/1?x=1", "strip"),
    ("ttclid/bilibili", "https://www.bilibili.com/video/BV1xx?ttclid=abc&bvid=BV1xx",
     "https://www.bilibili.com/video/BV1xx?bvid=BV1xx", "strip"),
    ("twclid/x", "https://x.com/user/status/123?twclid=abc&t=1",
     "https://x.com/user/status/123?t=1", "strip"),
    ("li_fat_id/zhihu", "https://www.zhihu.com/p/1?li_fat_id=abc",
     "https://www.zhihu.com/p/1", "strip"),
    ("igshid/youtube", "https://www.youtube.com/watch?v=abc&igshid=xyz",
     "https://www.youtube.com/watch?v=abc", "strip"),
    ("_ga+_gl/taobao", "https://www.taobao.com/?_ga=1.2.3&_gl=1*abc&id=5",
     "https://www.taobao.com/?id=5", "strip"),
    ("wbraid+dclid/tmall", "https://item.tmall.com/item.htm?id=9&wbraid=abc&dclid=def",
     "https://item.tmall.com/item.htm?id=9", "strip"),
    ("srsltid/jd", "https://www.jd.com/?srsltid=AfmBOxxx&sku=123",
     "https://www.jd.com/?sku=123", "strip"),
    ("vero_id/weibo", "https://weibo.com/u/1?vero_id=abc&id=2",
     "https://weibo.com/u/1?id=2", "strip"),
    ("_hsenc+_hsmi/xhs", "https://www.xiaohongshu.com/explore/1?_hsenc=abc&_hsmi=def&note=1",
     "https://www.xiaohongshu.com/explore/1?note=1", "strip"),
    ("oly+__s/bilibili", "https://www.bilibili.com/video/BV1?oly_anon_id=a&__s=b&p=2",
     "https://www.bilibili.com/video/BV1?p=2", "strip"),
    # --- 淘宝/天猫 spm 族 ---
    ("spm-last/taobao", "https://item.taobao.com/item.htm?id=555&spm=a217h.123.0.0",
     "https://item.taobao.com/item.htm?id=555", "strip"),
    ("spm-first/taobao", "https://item.taobao.com/item.htm?spm=a1&id=555",
     "https://item.taobao.com/item.htm?id=555", "strip"),
    ("spm+scm+ali_trackid/tmall", "https://detail.tmall.com/item.htm?id=7&spm=x&scm=y&ali_trackid=z",
     "https://detail.tmall.com/item.htm?id=7", "strip"),
    ("utparam/taobao", "https://m.taobao.com/item.htm?id=3&utparam=%7B%22x%22%3A1%7D",
     "https://m.taobao.com/item.htm?id=3", "strip"),
    # --- 微博 wm / 小红书 xhsshare 组 ---
    ("wm+from/weibo", "https://weibo.com/123456/AbCd?wm=3333_2001&from=page_10006",
     "https://weibo.com/123456/AbCd?from=page_10006", "strip"),
    ("wm-only/weibo", "https://m.weibo.cn/u/1?wm=3333_2001",
     "https://m.weibo.cn/u/1", "strip"),
    ("xhs-share-trio", "https://www.xiaohongshu.com/explore/64abc?xhsshare=CopyLink&appuid=abc123&apptime=1700000000&xsec_token=ABxx&xsec_source=pc_search",
     "https://www.xiaohongshu.com/explore/64abc?xsec_token=ABxx&xsec_source=pc_search", "strip"),
    # --- YouTube si / X s / B 站分享组 ---
    ("si-only/youtu.be", "https://youtu.be/dQw4w9WgXcQ?si=abc123",
     "https://youtu.be/dQw4w9WgXcQ", "strip"),
    ("si-middle/youtube", "https://www.youtube.com/watch?v=abc&si=xyz&t=120s&list=PL1",
     "https://www.youtube.com/watch?v=abc&t=120s&list=PL1", "strip"),
    ("s-only/x", "https://x.com/user/status/123?s=20",
     "https://x.com/user/status/123", "strip"),
    ("s-middle/twitter", "https://twitter.com/user/status/1?lang=en&s=20&x=1",
     "https://twitter.com/user/status/1?lang=en&x=1", "strip"),
    ("bili-share-trio", "https://www.bilibili.com/video/BV1xx?spm_id_from=333.999.0.0&vd_source=abc&share_source=copy_web&bvid=BV1xx&p=2",
     "https://www.bilibili.com/video/BV1xx?bvid=BV1xx&p=2", "strip"),
    ("bili-timestamp+unique_k", "https://m.bilibili.com/video/BV1?timestamp=1700000000&unique_k=abc&bvid=BV1",
     "https://m.bilibili.com/video/BV1?bvid=BV1", "strip"),
    # --- 混合链 / 边界 ---
    ("mixed-chain-4/taobao", "https://item.taobao.com/item.htm?id=1&utm_source=a&fbclid=b&gclid=c&spm=d",
     "https://item.taobao.com/item.htm?id=1", "strip"),
    ("fragment-kept/utm-first", "https://weibo.com/u/1?utm_source=x&id=2#section",
     "https://weibo.com/u/1?id=2#section", "strip"),
    ("login-token-kept+utm-stripped", "https://passport.weibo.com/sso/login?token=abc&utm_source=x",
     "https://passport.weibo.com/sso/login?token=abc", "strip"),
    ("empty-query-cleanup", "https://weibo.com/u/1?",
     "https://weibo.com/u/1", "strip"),
    # --- 应原样不动（keep）---
    ("keep/taobao-business", "https://item.taobao.com/item.htm?id=123456&skuId=789",
     "https://item.taobao.com/item.htm?id=123456&skuId=789", "keep"),
    ("keep/jd-business", "https://item.jd.com/10001234.html?sku=10001234&wareId=10001234",
     "https://item.jd.com/10001234.html?sku=10001234&wareId=10001234", "keep"),
    ("keep/pdd-business", "https://mobile.pinduoduo.com/goods.html?goods_id=12345&opt=1",
     "https://mobile.pinduoduo.com/goods.html?goods_id=12345&opt=1", "keep"),
    ("keep/youtube-business", "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=120s&list=PLabc&index=3",
     "https://www.youtube.com/watch?v=dQw4w9WgXcQ&t=120s&list=PLabc&index=3", "keep"),
    ("keep/xhs-signature", "https://www.xiaohongshu.com/explore/64abc?xsec_token=ABcDeFg&xsec_source=pc_search",
     "https://www.xiaohongshu.com/explore/64abc?xsec_token=ABcDeFg&xsec_source=pc_search", "keep"),
    ("keep/bilibili-business", "https://www.bilibili.com/video/BV1xx411c7mD?p=3&bvid=BV1xx411c7mD",
     "https://www.bilibili.com/video/BV1xx411c7mD?p=3&bvid=BV1xx411c7mD", "keep"),
    ("keep/alipay-payment", "https://mapi.alipay.com/gateway.do?trade_no=20261210xxxx&sign=abc123&sign_type=RSA2",
     "https://mapi.alipay.com/gateway.do?trade_no=20261210xxxx&sign=abc123&sign_type=RSA2", "keep"),
    ("keep/wechat-pay", "https://wx.tenpay.com/cgi-bin/mmpayweb-bin/checkmweb?prepay_id=wx123&token=abc",
     "https://wx.tenpay.com/cgi-bin/mmpayweb-bin/checkmweb?prepay_id=wx123&token=abc", "keep"),
    ("keep/weibo-login", "https://passport.weibo.com/sso/login?token=abc123&entry=weibo",
     "https://passport.weibo.com/sso/login?token=abc123&entry=weibo", "keep"),
    ("keep/apple-login", "https://appleid.apple.com/auth/authorize?client_id=com.example&redirect_uri=https%3A%2F%2Fexample.com%2Fcb&state=xyz",
     "https://appleid.apple.com/auth/authorize?client_id=com.example&redirect_uri=https%3A%2F%2Fexample.com%2Fcb&state=xyz", "keep"),
    ("keep/douyin-signatures", "https://www.douyin.com/video/723456?a_bogus=abc123&msToken=xyz789",
     "https://www.douyin.com/video/723456?a_bogus=abc123&msToken=xyz789", "keep"),
    ("keep/douyin-shortlink", "https://v.douyin.com/iAbCdEfG/",
     "https://v.douyin.com/iAbCdEfG/", "keep"),
    ("keep/shortlinks", "https://t.cn/A6abc12", "https://t.cn/A6abc12", "keep"),
    ("keep/bitly", "https://bit.ly/3xyzABC", "https://bit.ly/3xyzABC", "keep"),
    ("keep/google-redirect-encoded", "https://www.google.com/url?q=https%3A%2F%2Fexample.com%2Fpage%3Futm_source%3Dx&sa=U&ved=abc",
     "https://www.google.com/url?q=https%3A%2F%2Fexample.com%2Fpage%3Futm_source%3Dx&sa=U&ved=abc", "keep"),
    ("keep/zhihu-redirect-encoded", "https://link.zhihu.com/?target=https%3A%2F%2Fexample.com%2Fpage%3Futm_source%3Dx",
     "https://link.zhihu.com/?target=https%3A%2F%2Fexample.com%2Fpage%3Futm_source%3Dx", "keep"),
    ("keep/fragment-middle-limitation", "https://weibo.com/u/1?id=2&utm_source=x#frag",
     "https://weibo.com/u/1?id=2&utm_source=x#frag", "keep"),
    ("keep/uppercase-UTM", "https://weibo.com/u/1?UTM_SOURCE=x&id=2",
     "https://weibo.com/u/1?UTM_SOURCE=x&id=2", "keep"),
    ("keep/bare-s-off-x", "https://example.com/search?s=keyword&page=2",
     "https://example.com/search?s=keyword&page=2", "keep"),
    ("keep/ref-excluded", "https://www.jd.com/?ref=abc&sku=1",
     "https://www.jd.com/?ref=abc&sku=1", "keep"),
    ("keep/utm-as-value", "https://weibo.com/u/1?q=utm_source&id=2",
     "https://weibo.com/u/1?q=utm_source&id=2", "keep"),
    ("keep/no-query", "https://www.bilibili.com/video/BV1xx",
     "https://www.bilibili.com/video/BV1xx", "keep"),
    ("keep/encoded-param-name", "https://weibo.com/u/1?%75tm_source=x&id=2",
     "https://weibo.com/u/1?%75tm_source=x&id=2", "keep"),
]


def main():
    rules_path = Path(sys.argv[sys.argv.index("--rules") + 1]) if "--rules" in sys.argv else DEFAULT_RULES
    raw = load_rules(rules_path)
    compiled = []
    for pattern, replacement, action, lineno in raw:
        try:
            compiled.append((re.compile(pattern), replacement, action, lineno))
        except re.error as e:
            print(f"RULE COMPILE FAIL 行 {lineno}: {e}")
            return 1
    print(f"规则文件：{rules_path}，共 {len(compiled)} 条规则（全部为 302）")

    passed = failed = 0
    max_hops_seen = 0
    for name, url, expected, kind in CASES:
        final, hops, fired = simulate(url, compiled)
        max_hops_seen = max(max_hops_seen, hops)
        ok = (final == expected)
        # keep 类用例还要求零跳（未被任何规则触碰）；strip 类要求至少一跳
        if kind == "keep" and hops != 0:
            ok = False
        if kind == "strip" and hops == 0:
            ok = False
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        else:
            failed += 1
        print(f"[{status}] {name} ({kind}, {hops} 跳, 规则行 {fired})")
        if not ok:
            print(f"       输入：{url}")
            print(f"       期望：{expected}")
            print(f"       实际：{final}")

    # --- 性能探针：长 query 下的灾难性回溯检查（§8.3）---
    long_q = "&".join(f"k{i:04d}=v{i:04d}" for i in range(400))  # 约 4,800 字符，无追踪参数
    long_url = f"https://weibo.com/u/1?{long_q}"
    t0 = time.perf_counter()
    final_long, hops_long, _ = simulate(long_url, compiled)
    dt_long = (time.perf_counter() - t0) * 1000
    long_ok = (final_long == long_url and hops_long == 0)
    print(f"[{'PASS' if long_ok else 'FAIL'}] perf/long-query-no-track "
          f"({len(long_url)} 字符, {dt_long:.1f} ms, {hops_long} 跳)")
    if not long_ok:
        failed += 1
    else:
        passed += 1
    long_track = f"https://weibo.com/u/1?{long_q}&utm_source=x"
    t0 = time.perf_counter()
    final_lt, hops_lt, _ = simulate(long_track, compiled)
    dt_lt = (time.perf_counter() - t0) * 1000
    lt_ok = (final_lt == f"https://weibo.com/u/1?{long_q}" and hops_lt == 1)
    print(f"[{'PASS' if lt_ok else 'FAIL'}] perf/long-query-track-at-end "
          f"({len(long_track)} 字符, {dt_lt:.1f} ms, {hops_lt} 跳)")
    if not lt_ok:
        failed += 1
        print(f"       实际：{final_lt[:120]}...")
    else:
        passed += 1

    print(f"\n合计：{passed} 通过 / {failed} 失败 / {passed + failed} 用例；"
          f"最大跳数 {max_hops_seen}（上限 {MAX_HOPS}，无循环）")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
