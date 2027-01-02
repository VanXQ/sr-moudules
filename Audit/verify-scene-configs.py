#!/usr/bin/env python3
"""Static syntax, policy-group integrity, duplicate, and routing precedence verifier for Shadowrocket scene configs."""

from collections import Counter
from fnmatch import fnmatchcase
from pathlib import Path
import ipaddress
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
CONFIGS = {
    "在家": ROOT / "configs/在家.conf",
    "出门": ROOT / "configs/出门.conf",
    "出境": ROOT / "configs/出境.conf",
}
BUILTIN_POLICIES = {"DIRECT", "REJECT", "REJECT-NO-DROP", "PROXY", "TAILSCALE"}


def parse_conf(path: Path):
    sections = {}
    cur = None
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        m = re.fullmatch(r"\[([^\]]+)\]", line)
        if m:
            cur = m.group(1)
            sections.setdefault(cur, [])
            continue
        if cur is None:
            raise AssertionError(f"{path.name}:{lineno}: content outside section: {line}")
        sections[cur].append((lineno, line))
    return sections


def parse_proxy_groups(entries):
    groups = {}
    for lineno, line in entries:
        assert "=" in line, f"Line {lineno}: invalid Proxy Group entry: {line}"
        name, rhs = [x.strip() for x in line.split("=", 1)]
        parts = [p.strip() for p in rhs.split(",") if p.strip()]
        assert parts, f"Line {lineno}: empty Proxy Group rhs: {line}"
        gtype = parts[0]
        assert gtype in {"select", "url-test", "fallback", "load-balance"}, f"Line {lineno}: unsupported group type {gtype}"
        members = []
        params = {}
        for p in parts[1:]:
            if "=" in p:
                k, v = p.split("=", 1)
                params[k.strip()] = v.strip()
            else:
                members.append(p)
        if "policy-regex-filter" in params:
            re.compile(params["policy-regex-filter"])
        groups[name] = {"type": gtype, "members": members, "params": params, "line": lineno}
    return groups


def split_rule(line: str):
    if line.startswith("AND,"):
        m = re.fullmatch(r"AND,\((.+)\),([^,]+)", line)
        assert m, f"Invalid AND rule: {line}"
        return "AND", m.group(1), m.group(2).strip()
    parts = [p.strip() for p in line.split(",")]
    if parts[0] == "FINAL":
        assert len(parts) == 2, f"Invalid FINAL rule: {line}"
        return "FINAL", "", parts[1]
    assert len(parts) >= 3, f"Invalid rule: {line}"
    return parts[0], parts[1], parts[2]


def eval_rules(rule_entries, host: str, proto: str = "TCP", port: int = 443, ip: str | None = None):
    for lineno, line in rule_entries:
        rtype, val, policy = split_rule(line)
        if rtype == "AND":
            atoms = re.findall(r"\(([^()]+)\)", val)
            matched = True
            for atom in atoms:
                ak, av = [x.strip() for x in atom.split(",", 1)]
                if ak == "DOMAIN-SUFFIX":
                    ok = host == av or host.endswith("." + av)
                elif ak == "DOMAIN":
                    ok = host == av
                elif ak == "PROTOCOL":
                    ok = proto.upper() == av.upper()
                elif ak in ("DST-PORT", "DEST-PORT"):
                    ok = str(port) == av
                else:
                    ok = False
                if not ok:
                    matched = False
                    break
            if matched:
                return policy, lineno, line
        elif rtype == "DOMAIN":
            if host == val:
                return policy, lineno, line
        elif rtype == "DOMAIN-SUFFIX":
            if host == val or host.endswith("." + val):
                return policy, lineno, line
        elif rtype == "DST-PORT" or rtype == "DEST-PORT":
            if str(port) == val:
                return policy, lineno, line
        elif rtype == "IP-CIDR" and ip:
            if ipaddress.ip_address(ip) in ipaddress.ip_network(val, strict=False):
                return policy, lineno, line
        elif rtype == "IP-CIDR6" and ip and ":" in ip:
            if ipaddress.ip_address(ip) in ipaddress.ip_network(val, strict=False):
                return policy, lineno, line
        elif rtype == "FINAL":
            return policy, lineno, line
    return None, None, None


def main():
    failures = 0
    # Shift-Left guardrail: scene branch must not carry stale module/script files
    stale_mods = sorted(p.name for p in ROOT.glob("*.sgmodule"))
    stale_scripts = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "scripts").glob("*.js")) if (ROOT / "scripts").exists() else []
    assert not stale_mods, f"scene branch must not contain legacy modules: {stale_mods}"
    assert not stale_scripts, f"scene branch must not contain legacy scripts: {stale_scripts}"

    for scene, path in CONFIGS.items():
        secs = parse_conf(path)
        assert "General" in secs and "Proxy Group" in secs and "Rule" in secs, f"{scene}: missing required section"
        groups = parse_proxy_groups(secs["Proxy Group"])
        valid_policies = BUILTIN_POLICIES | set(groups.keys())

        # Verify General always-real-ip, skip-proxy, and tun-excluded-routes
        gen_kv = {k.strip(): v.strip() for _, line in secs["General"] if "=" in line for k, v in [line.split("=", 1)]}
        real_ips = {x.strip() for x in gen_kv.get("always-real-ip", "").split(",") if x.strip()}
        skip_proxies = {x.strip() for x in gen_kv.get("skip-proxy", "").split(",") if x.strip()}
        tun_excluded = {x.strip() for x in gen_kv.get("tun-excluded-routes", "").split(",") if x.strip()}
        tun_excluded_nets = [ipaddress.ip_network(cidr, strict=False) for cidr in tun_excluded]

        for mail_host in (
            "mail.bjtu.edu.cn",
            "edu.icoremail.net",
            "appleimap.163.com",
            "applesmtp.163.com",
            "imap.qq.com",
            "smtp.qq.com",
            "imap.mail.me.com",
            "smtp.mail.me.com",
            "outlook.office365.com",
            "smtp.office365.com",
            "login.microsoftonline.com",
            "login.live.com",
            "account.live.com",
            "graph.microsoft.com",
            "autodiscover-s.outlook.com",
            "eas.outlook.com",
            "outlook.live.com",
        ):
            assert mail_host in real_ips, f"{scene}: always-real-ip missing {mail_host}"

        # APNs (apsd:5223) native bypass: prevent periodic KeepAliveFailed idle timeout inside user-space TUN
        for apns_host in ("*.push.apple.com", "*.push-apple.com.akadns.net"):
            assert apns_host in real_ips, f"{scene}: always-real-ip missing APNs host {apns_host}"
            assert apns_host in skip_proxies, f"{scene}: skip-proxy missing APNs host {apns_host}"
        for apns_cidr in ("17.0.0.0/8", "2620:149::/32"):
            assert apns_cidr in tun_excluded, f"{scene}: tun-excluded-routes missing Apple APNs CIDR {apns_cidr}"
        for apns_probe_ip in ("17.57.145.152", "2620:149::1"):
            probe_addr = ipaddress.ip_address(apns_probe_ip)
            assert any(probe_addr.version == net.version and probe_addr in net for net in tun_excluded_nets), (
                f"{scene}: tun-excluded-routes must cover Apple APNs IP {apns_probe_ip}"
            )

        # Anti-regression guardrail: Apple PROXY exception domains must NEVER enter always-real-ip or skip-proxy
        # (they must keep using Fake-IP through TUN so PROXY rules & Van-WeatherKit MITM remain intact)
        for apple_proxy_host in (
            "apple.news",
            "news-events.apple.com",
            "news-edge.apple.com",
            "news-client.apple.com",
            "news-assets.apple.com",
            "weatherkit.apple.com",
            "tv.apple.com",
            "developer.apple.com",
            "testflight.apple.com",
            "blobstore.apple.com",
            "mask.icloud.com",
            "mask-api.icloud.com",
            "mask-h2.icloud.com",
        ):
            assert not any(fnmatchcase(apple_proxy_host, pat) for pat in real_ips), (
                f"{scene}: Apple PROXY exception {apple_proxy_host} must not match always-real-ip"
            )
            assert not any(fnmatchcase(apple_proxy_host, pat) for pat in skip_proxies), (
                f"{scene}: Apple PROXY exception {apple_proxy_host} must not match skip-proxy"
            )

        for cdn_host in (
            "onecdn.static.microsoft",
            "*.onecdn.static.microsoft",
            "res.public.onecdn.static.microsoft",
            "officecdnmac.microsoft.com",
            "dl.google.com",
            "vscode.download.prss.microsoft.com",
            "mirror.ctan.org",
        ):
            assert cdn_host not in real_ips, f"{scene}: download CDN {cdn_host} must not be in always-real-ip"

        # Verify public [Host] section exists and carries ZERO active private/concrete host mappings
        # (private NAS/Mac mappings live in local iCloud module Local-NAS-Host.sgmodule)
        assert "Host" in secs, f"{scene}: missing [Host] section"
        host_kv = {}
        for lineno, entry in secs["Host"]:
            key, value = entry.split("=", 1)
            key = key.strip().lower().rstrip(".")
            assert key not in host_kv, f"{scene}:{lineno}: duplicate Host {key}"
            assert key != "ts.net" and not key.endswith(".ts.net"), f"{scene}:{lineno}: MagicDNS Host conflict"
            host_kv[key] = value.strip()
        assert not host_kv, f"{scene}: public [Host] must remain empty (keep private mappings in local module): {host_kv}"

        # Verify generic Tailscale controlplane + IPv4/IPv6 supernet routing invariants
        rule_lines = {line for _, line in secs["Rule"]}
        assert "IP-CIDR,100.64.0.0/10,TAILSCALE,no-resolve" in rule_lines, f"{scene}: missing Tailscale IPv4 /10 rule"
        assert "IP-CIDR6,FD7A:115C:A1E0::/48,TAILSCALE,no-resolve" in rule_lines, f"{scene}: missing Tailscale IPv6 /48 rule"
        assert "DOMAIN-SUFFIX,ts.net,TAILSCALE" in rule_lines, f"{scene}: missing Tailscale *.ts.net rule"

        control = "controlplane.tailscale.com"
        for ts_real_ip in (control, "derp*.tailscale.com", "log.tailscale.com"):
            assert ts_real_ip in real_ips, f"{scene}: always-real-ip missing Tailscale signaling host {ts_real_ip}"
        for ts_no_real_ip in ("*.tailscale.com", "login.tailscale.com", "tailscale.com"):
            assert ts_no_real_ip not in real_ips, (
                f"{scene}: {ts_no_real_ip} must not be in always-real-ip (avoids domestic DNS pollution on PROXY console hosts)"
            )
        policy, _, rule = eval_rules(secs["Rule"], control)
        assert policy == "DIRECT" and rule == "DOMAIN-SUFFIX,tailscale.com,DIRECT", f"{scene}: controlplane route"

        # Verify Tailscale web/console PROXY exceptions strictly precede DOMAIN-SUFFIX,tailscale.com,DIRECT in 在家/出门
        ts_console_hosts = (
            "tailscale.com",
            "www.tailscale.com",
            "login.tailscale.com",
            "api.tailscale.com",
            "cdn.tailscale.com",
            "docs.tailscale.com",
        )
        ts_suffix_ln = next(
            (ln for ln, line in secs["Rule"] if line == "DOMAIN-SUFFIX,tailscale.com,DIRECT"),
            None,
        )
        assert ts_suffix_ln is not None, f"{scene}: missing DOMAIN-SUFFIX,tailscale.com,DIRECT"
        if scene in ("在家", "出门"):
            for host in ts_console_hosts:
                hit_pol, hit_ln, hit_rule = eval_rules(secs["Rule"], host)
                assert hit_pol == "PROXY" and hit_ln is not None and hit_ln < ts_suffix_ln, (
                    f"{scene}: Tailscale console host {host} must hit PROXY before L{ts_suffix_ln} "
                    f"(got {hit_pol} at L{hit_ln}: {hit_rule})"
                )
        else:
            for host in ts_console_hosts:
                hit_pol, hit_ln, hit_rule = eval_rules(secs["Rule"], host)
                assert hit_pol == "DIRECT", (
                    f"{scene}: Tailscale console host {host} must stay DIRECT abroad (got {hit_pol} at L{hit_ln}: {hit_rule})"
                )

        general = {key.strip(): value.strip() for key, value in gen_kv.items()}
        skip = {v.strip() for v in general["skip-proxy"].split(",")}
        assert "*.ls.apple.com" in skip, f"{scene}: *.ls.apple.com should be in skip-proxy (Van-MapKit retired)"

        rfc1918_blocks = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
        networks = [ipaddress.ip_network(v.strip()) for v in general["tun-excluded-routes"].split(",")]
        for block in rfc1918_blocks:
            assert (block in skip) == (scene == "在家"), f"{scene}: generic RFC 1918 {block} skip-proxy mismatch"
            assert (ipaddress.ip_network(block) in networks) == (scene == "在家"), (
                f"{scene}: generic RFC 1918 {block} tun-excluded-routes mismatch"
            )

        # Synthetic probe addresses derived from canonical supernets (no hardcoded concrete private host IPs)
        lan_probe = str(ipaddress.ip_network("192.168.0.0/16")[1])
        tail_v4_probe = str(ipaddress.ip_network("100.64.0.0/10")[1])
        tail_v6_probe = str(ipaddress.ip_network("FD7A:115C:A1E0::/48")[1])
        magic_dns_probe = "nas.example-tailnet.ts.net"
        mac_magic_dns_probe = "mac.example-tailnet.ts.net"
        for address, excluded in (
            (lan_probe, scene == "在家"),
            (tail_v4_probe, False),
            (tail_v6_probe, False),
        ):
            assert any(ipaddress.ip_address(address) in n for n in networks) == excluded, (
                f"{scene}: LAN/Tailscale TUN exclusion mismatch"
            )

        # Guardrail: Shadowrocket ignores explicit subgroup members when policy-regex-filter is set on the same line
        for gname, g in groups.items():
            assert not (g["members"] and "policy-regex-filter" in g["params"]), (
                f"{scene}: {gname} mixes explicit members {g['members']} with policy-regex-filter"
            )

        # AI-US: single visible pure-manual select with universal US region regex (no auto-switching / no retired AI-JP, AI-Google, AI-Claude)
        for legacy in (
            "AI-US-1",
            "AI-US-2",
            "AI-US-3",
            "AI-US-Auto",
            "AI-US-Manual",
            "AI-JP",
            "AI-JP-1",
            "AI-JP-2",
            "AI-JP-3",
            "AI-Google",
            "AI-Claude",
        ):
            assert legacy not in groups, f"{scene}: legacy/redundant group {legacy} should be removed"

        assert "AI-US" in groups and groups["AI-US"]["type"] == "select", f"{scene}: AI-US must be pure manual select"
        assert groups["AI-US"]["params"].get("hidden") != "true", f"{scene}: AI-US must stay visible (not hidden=true)"
        assert groups["AI-US"]["params"].get("policy-select-name") == "美国 01-优化-GPT"
        us_re = re.compile(groups["AI-US"]["params"]["policy-regex-filter"])
        for must_match in (
            "美国 02 优化",
            "美国 01-优化-GPT",
            "美国 01-大厂优化-GPT",
            "美国 02 大厂优化",
            "美国 01 | ANYTLS",
            "美国 02 | AnyTLS",
            "🇺🇸 美国F3|电信联通|1倍|V1",
            "美国 F3|电信联通|1倍|V1",
            "🇺🇸 美国G1|实验|1倍|V1",
            "🇺🇸 美国AG4|实验|1倍|V1",
            "美国 CG2|实验|1倍|V1",
            "US-FIXED-01",
            "US-Fixed-03",
            "US-BALANCER-08",
            "US Fixed IP",
            "🇺🇸 美国 03 新节点",
            "🇺🇸US-01",
            "USA-West-01",
        ):
            assert us_re.search(must_match), f"{scene}: AI-US regex failed to match {must_match!r}"
        for must_exclude in (
            "🇺🇸美国自动选择",
            "剩余流量：100GB",
            "日本 02-大厂优化-GPT",
            "Australia-01",
            "Russia-01",
            "AUS-Sydney",
            "RUS-Moscow",
            "BUSA-01",
        ):
            assert not us_re.search(must_exclude), f"{scene}: AI-US regex must exclude {must_exclude!r}"

        # Hidden Mail-SMTP fallback (在家/出门 only) for Gmail SMTP 587
        if scene != "出境":
            parent, children = "Mail-SMTP", ["Mail-SMTP-1", "Mail-SMTP-2", "Mail-SMTP-3"]
            assert parent in groups and groups[parent]["type"] == "fallback"
            assert groups[parent]["members"] == children
            assert groups[parent]["params"].get("hidden") == "true"
            assert groups[parent]["params"].get("interval") == "3600"
            assert groups[parent]["params"].get("timeout") == "8"
            assert groups[parent]["params"].get("url")
            for child in children:
                assert child in groups and groups[child]["type"] == "select"
                assert groups[child]["params"].get("hidden") == "true"
            assert re.search(groups["Mail-SMTP-1"]["params"]["policy-regex-filter"], "美国 01 | ANYTLS")
            assert re.search(groups["Mail-SMTP-1"]["params"]["policy-regex-filter"], "美国 01 | AnyTLS")
            assert re.search(groups["Mail-SMTP-2"]["params"]["policy-regex-filter"], "美国 02 | ANYTLS")
            assert re.search(groups["Mail-SMTP-3"]["params"]["policy-regex-filter"], "US-FIXED-03")
            assert re.search(groups["Mail-SMTP-3"]["params"]["policy-regex-filter"], "US-Fixed-03")
            assert "AI" not in groups, f"{scene}: domestic scene must not define AI wrapper group"
        else:
            assert "AI" in groups, f"{scene}: missing group AI"
            assert groups["AI"]["type"] == "select", f"{scene}: AI must be select, got {groups['AI']['type']}"
            assert groups["AI"]["members"] == ["AI-US", "DIRECT"], f"{scene}: AI members must be ['AI-US', 'DIRECT']"
            assert groups["AI"]["params"].get("policy-select-name") == "AI-US", f"{scene}: AI default must be AI-US"
            assert groups["AI"]["params"].get("hidden") != "true", f"{scene}: AI must stay visible (not hidden=true)"

        # Verify every rule policy is valid, no duplicate keys, no floating external lists,
        # no REJECT-DROP, canonical CIDRs with no-resolve, and no unreachable suffix duplicates
        seen_keys = Counter()
        seen_suffixes = []  # (suffix, policy, lineno)
        for lineno, line in secs["Rule"]:
            rtype, val, policy = split_rule(line)
            if policy == "REJECT-DROP":
                print(f"FAIL {scene}:{lineno}: forbidden REJECT-DROP in {line}")
                failures += 1
            if policy not in valid_policies:
                print(f"FAIL {scene}:{lineno}: unknown policy {policy!r} in {line}")
                failures += 1
            if rtype in ("RULE-SET", "DOMAIN-SET"):
                if re.search(r"raw\.githubusercontent\.com/[^/]+/[^/]+/(?:master|main)/", val):
                    print(f"FAIL {scene}:{lineno}: floating branch URL (must pin commit SHA): {val}")
                    failures += 1
            if rtype == "RULE-SET":
                parts = [p.strip() for p in line.split(",")]
                if "no-resolve" not in parts[3:]:
                    print(f"FAIL {scene}:{lineno}: missing no-resolve on RULE-SET: {line}")
                    failures += 1
            if rtype in ("IP-CIDR", "IP-CIDR6"):
                parts = [p.strip() for p in line.split(",")]
                try:
                    ipaddress.ip_network(val, strict=True)
                except ValueError as exc:
                    print(f"FAIL {scene}:{lineno}: non-canonical CIDR {val!r}: {exc}")
                    failures += 1
                if "no-resolve" not in parts[3:]:
                    print(f"FAIL {scene}:{lineno}: missing no-resolve on {line}")
                    failures += 1
            if rtype in ("DOMAIN", "DOMAIN-SUFFIX"):
                for prev_suf, prev_pol, prev_ln in seen_suffixes:
                    if val == prev_suf or val.endswith("." + prev_suf):
                        print(f"FAIL {scene}:{lineno}: unreachable {line} shadowed by L{prev_ln} DOMAIN-SUFFIX,{prev_suf},{prev_pol}")
                        failures += 1
                        break
                if rtype == "DOMAIN-SUFFIX":
                    seen_suffixes.append((val, policy, lineno))
            if rtype in ("DOMAIN", "DOMAIN-SUFFIX", "IP-CIDR", "IP-CIDR6"):
                seen_keys[(rtype, val)] += 1
        dups = [(k, c) for k, c in seen_keys.items() if c > 1]
        if dups:
            print(f"FAIL {scene}: duplicate rules: {dups}")
            failures += 1

        # Precedence test cases
        expected_non_ai = "DIRECT" if scene == "出境" else "PROXY"
        expected_ai = "AI" if scene == "出境" else "AI-US"
        cases = [
            # Telemetry & YouTube isolation MUST precede googleapis.com
            ("play.googleapis.com", "TCP", 443, None, "REJECT"),
            ("youtubei.googleapis.com", "UDP", 443, None, "REJECT-NO-DROP"),
            ("youtubei.googleapis.com", "TCP", 443, None, expected_non_ai),
            ("rr1---sn-test.googlevideo.com", "UDP", 443, None, "REJECT-NO-DROP"),
            ("rr1---sn-test.googlevideo.com", "TCP", 443, None, expected_non_ai),
            ("www.youtube.com", "TCP", 443, None, expected_non_ai),
            # Google static installer CDN MUST precede google.com -> DIRECT across all scenes
            ("dl.google.com", "TCP", 443, None, "DIRECT"),
            # Google / Gemini / Antigravity -> AI-US (在家/出门) / AI (出境)
            ("gemini.google.com", "TCP", 443, None, expected_ai),
            ("aistudio.google.com", "TCP", 443, None, expected_ai),
            ("storage.googleapis.com", "TCP", 443, None, expected_ai),
            ("generativelanguage.googleapis.com", "TCP", 443, None, expected_ai),
            ("cloudcode-pa.googleapis.com", "TCP", 443, None, expected_ai),
            ("daily-cloudcode-pa.googleapis.com", "TCP", 443, None, expected_ai),
            ("antigravity-pa.googleapis.com", "TCP", 443, None, expected_ai),
            ("antigravity.google", "TCP", 443, None, expected_ai),
            ("accounts.google.com", "TCP", 443, None, expected_ai),
            ("www.google.com", "TCP", 443, None, expected_ai),
            ("ai.google.dev", "TCP", 443, None, expected_ai),
            ("deepmind.google", "TCP", 443, None, expected_ai),
            ("notebooklm.google.com", "TCP", 443, None, expected_ai),
            ("www.gstatic.com", "TCP", 443, None, expected_ai),
            # OpenAI / ChatGPT / Codex -> AI-US (在家/出门) / AI (出境)
            ("chatgpt.com", "TCP", 443, None, expected_ai),
            ("api.openai.com", "TCP", 443, None, expected_ai),
            ("sora.com", "TCP", 443, None, expected_ai),
            ("cdn.oaistatic.com", "TCP", 443, None, expected_ai),
            ("persistent.oaistatic.com", "TCP", 443, None, expected_ai),
            ("auth0.com", "TCP", 443, None, expected_ai),
            ("arkoselabs.com", "TCP", 443, None, expected_ai),
            ("workos.com", "TCP", 443, None, expected_ai),
            # Claude / Anthropic -> AI-US (在家/出门) / AI (出境)
            ("claude.ai", "TCP", 443, None, expected_ai),
            ("downloads.claude.ai", "TCP", 443, None, expected_ai),
            ("api.anthropic.com", "TCP", 443, None, expected_ai),
            ("claude.com", "TCP", 443, None, expected_ai),
            ("claudeusercontent.com", "TCP", 443, None, expected_ai),
            ("clau.de", "TCP", 443, None, expected_ai),
            # Meta AI / Muse -> AI-US (在家/出门) / AI (出境)
            ("muse.ai", "TCP", 443, None, expected_ai),
            ("api.muse.ai", "TCP", 443, None, expected_ai),
            ("production.museai.com", "TCP", 443, None, expected_ai),
            ("api.meta.ai", "TCP", 443, None, expected_ai),
            ("hatch.metaaivm.com", "TCP", 443, None, expected_ai),
            ("genai-hatch-realtime.facebook.com", "TCP", 443, None, expected_ai),
            ("meta-ai-realtime.facebook.com", "TCP", 443, None, expected_ai),
            ("graph.meta.com", "TCP", 443, None, expected_ai),
            ("relay.fbpigeon.com", "TCP", 443, None, expected_ai),
            # xAI / Grok -> AI-US (在家/出门) / AI (出境), keeping general x.com non-AI
            ("api.x.ai", "TCP", 443, None, expected_ai),
            ("grok.com", "TCP", 443, None, expected_ai),
            ("grok.x.com", "TCP", 443, None, expected_ai),
            ("x.com", "TCP", 443, None, expected_non_ai),
            # X / Twitter video & media QUIC -> TCP fallback in 在家/出门 (DIRECT in 出境) + explicit PROXY
            ("video.twimg.com", "UDP", 443, None, "DIRECT" if scene == "出境" else "REJECT-NO-DROP"),
            ("pbs.twimg.com", "UDP", 443, None, "DIRECT" if scene == "出境" else "REJECT-NO-DROP"),
            ("prod-fastly-us-west-2.video.pscp.tv", "UDP", 443, None, "DIRECT" if scene == "出境" else "REJECT-NO-DROP"),
            ("x.com", "UDP", 443, None, "DIRECT" if scene == "出境" else "REJECT-NO-DROP"),
            ("api.twitter.com", "UDP", 443, None, "DIRECT" if scene == "出境" else "REJECT-NO-DROP"),
            ("video.twimg.com", "TCP", 443, None, expected_non_ai),
            ("pbs.twimg.com", "TCP", 443, None, expected_non_ai),
            ("prod-fastly-us-west-2.video.pscp.tv", "TCP", 443, None, expected_non_ai),
            ("api.twitter.com", "TCP", 443, None, expected_non_ai),
            ("syndication.twitter.com", "TCP", 443, None, expected_non_ai),
            ("t.co", "TCP", 443, None, expected_non_ai),
            ("periscope.tv", "TCP", 443, None, expected_non_ai),
            ("twttr.com", "TCP", 443, None, expected_non_ai),
            ("twvid.com", "TCP", 443, None, expected_non_ai),
            ("cms-twdigitalassets.com", "TCP", 443, None, expected_non_ai),
            # Anysphere / Cursor / Grok Bot -> AI-US (在家/出门) / AI (出境)
            ("api2.cursor.sh", "TCP", 443, None, expected_ai),
            ("api.cursor.com", "TCP", 443, None, expected_ai),
            ("anysphere.co", "TCP", 443, None, expected_ai),
            ("anysphere.inc", "TCP", 443, None, expected_ai),
            # Cloudflare Turnstile -> same egress as AI hosts (avoids cross-region challenge loops)
            ("challenges.cloudflare.com", "TCP", 443, None, expected_ai),
            ("turnstile.cloudflare.com", "TCP", 443, None, expected_ai),
            ("cf-assets.www.cloudflare.com", "TCP", 443, None, expected_ai),
            # General Meta / Facebook -> PROXY in 在家/出门, DIRECT in 出境
            ("www.facebook.com", "TCP", 443, None, expected_non_ai),
            ("graph.facebook.com", "TCP", 443, None, expected_non_ai),
            ("connect.facebook.net", "TCP", 443, None, expected_non_ai),
            ("scontent.xx.fbcdn.net", "TCP", 443, None, expected_non_ai),
            ("www.meta.com", "TCP", 443, None, expected_non_ai),
            # Shared non-AI overseas stay PROXY in 在家/出门 and DIRECT in 出境
            ("github.com", "TCP", 443, None, expected_non_ai),
            ("stripe.com", "TCP", 443, None, expected_non_ai),
            # Generic Tailscale MagicDNS, CGNAT/ULA supernets, STUN/WG ports & RFC 1918 LAN direct
            (magic_dns_probe, "TCP", 50814, None, "TAILSCALE"),
            (mac_magic_dns_probe, "TCP", 3000, None, "TAILSCALE"),
            ("", "TCP", 31805, tail_v4_probe, "TAILSCALE"),
            ("", "TCP", 3000, tail_v4_probe, "TAILSCALE"),
            ("", "TCP", 3000, lan_probe, "DIRECT"),
            # Routing only. These checks do not establish TLS identity or service availability.
            (control, "TCP", 443, None, "DIRECT"),
            ("derp7g.tailscale.com", "TCP", 443, None, "DIRECT"),
            ("log.tailscale.com", "TCP", 443, None, "DIRECT"),
            ("tailscale.com", "TCP", 443, None, expected_non_ai),
            ("www.tailscale.com", "TCP", 443, None, expected_non_ai),
            ("login.tailscale.com", "TCP", 443, None, expected_non_ai),
            ("api.tailscale.com", "TCP", 443, None, expected_non_ai),
            ("cdn.tailscale.com", "TCP", 443, None, expected_non_ai),
            ("docs.tailscale.com", "TCP", 443, None, expected_non_ai),
            ("derp1.tailscale.io", "TCP", 443, None, expected_non_ai),
            ("", "UDP", 3478, "192.0.2.1", "DIRECT"),
            ("", "UDP", 41641, "192.0.2.1", "DIRECT"),
            (magic_dns_probe, "TCP", 18081, None, "TAILSCALE"),
            ("", "TCP", 18081, tail_v4_probe, "TAILSCALE"),
            ("", "TCP", 18081, tail_v6_probe, "TAILSCALE"),
            ("", "TCP", 18081, lan_probe, "DIRECT"),
            ("www.doubao.com", "TCP", 443, None, "DIRECT"),
            # Apple proxy exceptions MUST precede apple.com / icloud.com DIRECT (in 在家/出门; DIRECT in 出境)
            ("weatherkit.apple.com", "TCP", 443, None, expected_non_ai),
            ("tv.apple.com", "TCP", 443, None, expected_non_ai),
            ("vod-test.tv.apple.com", "TCP", 443, None, expected_non_ai),
            ("developer.apple.com", "TCP", 443, None, expected_non_ai),
            ("testflight.apple.com", "TCP", 443, None, expected_non_ai),
            ("blobstore.apple.com", "TCP", 443, None, expected_non_ai),
            ("apple.news", "TCP", 443, None, expected_non_ai),
            ("news-events.apple.com", "TCP", 443, None, expected_non_ai),
            ("mask.icloud.com", "TCP", 443, None, expected_non_ai),
            # Apple core services, OTA updates, certs, Siri, iCloud, CDN -> DIRECT across all scenes
            ("gdmf.apple.com", "TCP", 443, None, "DIRECT"),
            ("updates.cdn-apple.com", "TCP", 443, None, "DIRECT"),
            ("appldnld.apple.com", "TCP", 443, None, "DIRECT"),
            ("cds.apple.com", "TCP", 443, None, "DIRECT"),
            ("swscan.apple.com", "TCP", 443, None, "DIRECT"),
            ("swdist.apple.com", "TCP", 443, None, "DIRECT"),
            ("swcdn.apple.com", "TCP", 443, None, "DIRECT"),
            ("mesu.apple.com", "TCP", 443, None, "DIRECT"),
            ("gs.apple.com", "TCP", 443, None, "DIRECT"),
            ("xp.apple.com", "TCP", 443, None, "DIRECT"),
            ("ocsp2.apple.com", "TCP", 443, None, "DIRECT"),
            ("certs.apple.com", "TCP", 443, None, "DIRECT"),
            ("guzzoni.apple.com", "TCP", 443, None, "DIRECT"),
            ("time.asia.apple.com", "UDP", 123, None, "DIRECT"),
            ("www.apple.com", "TCP", 443, None, "DIRECT"),
            ("www.apple.com.cn", "TCP", 443, None, "DIRECT"),
            ("gateway.icloud.com", "TCP", 443, None, "DIRECT"),
            ("imap.mail.me.com", "TCP", 993, None, "DIRECT"),
            ("is1-ssl.mzstatic.com", "TCP", 443, None, "DIRECT"),
            ("", "TCP", 443, "17.253.31.134", "DIRECT"),
            ("", "TCP", 443, "2620:149:a06:f000::137", "DIRECT"),
            # Domestic & Outlook mail -> DIRECT across all scenes
            ("mail.bjtu.edu.cn", "TCP", 993, None, "DIRECT"),
            ("edu.icoremail.net", "TCP", 993, None, "DIRECT"),
            ("appleimap.163.com", "TCP", 993, None, "DIRECT"),
            ("applesmtp.163.com", "TCP", 465, None, "DIRECT"),
            ("imap.qq.com", "TCP", 993, None, "DIRECT"),
            ("smtp.qq.com", "TCP", 465, None, "DIRECT"),
            ("outlook.office365.com", "TCP", 443, None, "DIRECT"),
            ("smtp.office365.com", "TCP", 587, None, "DIRECT"),
            ("login.microsoftonline.com", "TCP", 443, None, "DIRECT"),
            ("login.live.com", "TCP", 443, None, "DIRECT"),
            ("account.live.com", "TCP", 443, None, "DIRECT"),
            ("graph.microsoft.com", "TCP", 443, None, "DIRECT"),
            ("autodiscover-s.outlook.com", "TCP", 443, None, "DIRECT"),
            ("eas.outlook.com", "TCP", 443, None, "DIRECT"),
            ("outlook.live.com", "TCP", 443, None, "DIRECT"),
            # Software installer CDNs (Office/MAU, VS Code, CTAN) -> DIRECT across all scenes (avoid multi-GB proxy burn)
            ("res.public.onecdn.static.microsoft", "TCP", 443, None, "DIRECT"),
            ("res-8.public.onecdn.static.microsoft", "TCP", 443, None, "DIRECT"),
            ("officecdnmac.microsoft.com", "TCP", 443, None, "DIRECT"),
            ("vscode.download.prss.microsoft.com", "TCP", 443, None, "DIRECT"),
            ("mirror.ctan.org", "TCP", 443, None, "DIRECT"),
            # Guard against over-broad microsoft.com DIRECT & keep GitHub Releases CDN on PROXY in 在家/出门
            ("copilot.microsoft.com", "TCP", 443, None, expected_non_ai),
            ("odc.officeapps.live.com", "TCP", 443, None, expected_non_ai),
            ("location.microsoft.com", "TCP", 443, None, expected_non_ai),
            ("objects.githubusercontent.com", "TCP", 443, None, expected_non_ai),
        ]
        if scene != "出境":
            cases.extend([
                ("", "UDP", 11010, "192.0.2.1", "DIRECT"),
                ("imap.gmail.com", "TCP", 993, None, "AI-US"),
                ("smtp.gmail.com", "TCP", 587, None, "Mail-SMTP"),
            ])
        else:
            cases.extend([
                ("imap.gmail.com", "TCP", 993, None, "DIRECT"),
                ("smtp.gmail.com", "TCP", 587, None, "DIRECT"),
            ])
        passed = 0
        for host, proto, port, ip, exp in cases:
            got, ln, rline = eval_rules(secs["Rule"], host, proto, port, ip)
            if got != exp:
                print(f"FAIL {scene} ({host or ip} {proto}/{port}): expected={exp}, got={got} (line {ln}: {rline})")
                failures += 1
            else:
                passed += 1
        if scene != "出境":
            for x_host in (
                "video.twimg.com",
                "pbs.twimg.com",
                "prod-fastly-us-west-2.video.pscp.tv",
                "x.com",
                "api.twitter.com",
            ):
                got, ln, rline = eval_rules(secs["Rule"], x_host, "TCP", 443, None)
                if got != "PROXY" or not rline.startswith("DOMAIN-SUFFIX,"):
                    print(f"FAIL {scene} ({x_host} TCP/443): expected explicit PROXY rule (non-FINAL), got={got} (line {ln}: {rline})")
                    failures += 1
        print(f"PASS {scene}.conf | groups={len(groups)} | rules={len(secs['Rule']):>3} | cases={passed}/{len(cases)} | dups=0")

    if failures:
        sys.exit(1)
    print("ALL SCENE CONFIG CHECKS PASSED")


if __name__ == "__main__":
    main()
