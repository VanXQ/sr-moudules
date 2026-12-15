#!/usr/bin/env python3
"""Static syntax, policy-group integrity, duplicate, and routing precedence verifier for Shadowrocket scene configs."""

from collections import Counter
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
    for scene, path in CONFIGS.items():
        secs = parse_conf(path)
        assert "General" in secs and "Proxy Group" in secs and "Rule" in secs, f"{scene}: missing required section"
        groups = parse_proxy_groups(secs["Proxy Group"])
        valid_policies = BUILTIN_POLICIES | set(groups.keys())

        # Verify ordered fallback topology for AI-US / AI-JP and manual select for AI-Google / AI-Claude
        expected_children = {
            "AI-US": ["AI-US-1", "AI-US-2", "AI-US-3"],
            "AI-JP": ["AI-JP-1", "AI-JP-2", "AI-JP-3"],
        }
        for parent, children in expected_children.items():
            assert parent in groups, f"{scene}: missing group {parent}"
            assert groups[parent]["type"] == "fallback", f"{scene}: {parent} must be fallback, got {groups[parent]['type']}"
            assert groups[parent]["members"] == children, f"{scene}: {parent} members {groups[parent]['members']} != {children}"
            assert "DIRECT" not in groups[parent]["members"], f"{scene}: {parent} must not contain DIRECT"
            assert groups[parent]["params"].get("interval") == "600", f"{scene}: {parent} interval must be 600"
            assert groups[parent]["params"].get("timeout") == "8", f"{scene}: {parent} timeout must be 8"
            assert groups[parent]["params"].get("url"), f"{scene}: {parent} missing healthcheck url"
            for child in children:
                assert child in groups, f"{scene}: missing child group {child}"
                assert groups[child]["type"] == "select", f"{scene}: {child} must be select"
                assert "DIRECT" not in groups[child]["members"], f"{scene}: {child} must not contain DIRECT"
                assert groups[child]["params"].get("hidden") == "true", f"{scene}: {child} must set hidden=true"
                assert groups[child]["params"].get("policy-regex-filter"), f"{scene}: {child} missing policy-regex-filter"

        for gname in ("AI-Google", "AI-Claude"):
            assert gname in groups, f"{scene}: missing group {gname}"
            assert groups[gname]["type"] == "select", f"{scene}: {gname} must be select, got {groups[gname]['type']}"
        if scene == "出境":
            assert groups["AI-Google"]["members"] == ["AI-US", "AI-JP", "DIRECT"]
            assert groups["AI-Claude"]["members"] == ["AI-US", "AI-JP", "DIRECT"]
        else:
            assert groups["AI-Google"]["members"] == ["AI-US", "AI-JP"]
            assert groups["AI-Claude"]["members"] == ["AI-US", "AI-JP"]

        # Verify every rule policy is valid and no duplicate (type, value) keys exist
        seen_keys = Counter()
        for lineno, line in secs["Rule"]:
            rtype, val, policy = split_rule(line)
            if policy not in valid_policies:
                print(f"FAIL {scene}:{lineno}: unknown policy {policy!r} in {line}")
                failures += 1
            if rtype in ("DOMAIN", "DOMAIN-SUFFIX", "IP-CIDR", "IP-CIDR6"):
                seen_keys[(rtype, val)] += 1
        dups = [(k, c) for k, c in seen_keys.items() if c > 1]
        if dups:
            print(f"FAIL {scene}: duplicate rules: {dups}")
            failures += 1

        # Precedence test cases
        expected_non_ai = "DIRECT" if scene == "出境" else "PROXY"
        cases = [
            # Telemetry & YouTube isolation MUST precede googleapis.com
            ("play.googleapis.com", "TCP", 443, None, "REJECT"),
            ("youtubei.googleapis.com", "UDP", 443, None, "REJECT-NO-DROP"),
            ("youtubei.googleapis.com", "TCP", 443, None, expected_non_ai),
            ("rr1---sn-test.googlevideo.com", "UDP", 443, None, "REJECT-NO-DROP"),
            ("rr1---sn-test.googlevideo.com", "TCP", 443, None, expected_non_ai),
            ("www.youtube.com", "TCP", 443, None, expected_non_ai),
            # Google / Gemini / Antigravity -> AI-Google
            ("gemini.google.com", "TCP", 443, None, "AI-Google"),
            ("aistudio.google.com", "TCP", 443, None, "AI-Google"),
            ("generativelanguage.googleapis.com", "TCP", 443, None, "AI-Google"),
            ("cloudcode-pa.googleapis.com", "TCP", 443, None, "AI-Google"),
            ("daily-cloudcode-pa.googleapis.com", "TCP", 443, None, "AI-Google"),
            ("antigravity-pa.googleapis.com", "TCP", 443, None, "AI-Google"),
            ("antigravity.google", "TCP", 443, None, "AI-Google"),
            ("accounts.google.com", "TCP", 443, None, "AI-Google"),
            ("www.google.com", "TCP", 443, None, "AI-Google"),
            ("ai.google.dev", "TCP", 443, None, "AI-Google"),
            ("deepmind.google", "TCP", 443, None, "AI-Google"),
            ("notebooklm.google.com", "TCP", 443, None, "AI-Google"),
            ("www.gstatic.com", "TCP", 443, None, "AI-Google"),
            # OpenAI / ChatGPT / Codex -> AI-US
            ("chatgpt.com", "TCP", 443, None, "AI-US"),
            ("api.openai.com", "TCP", 443, None, "AI-US"),
            ("sora.com", "TCP", 443, None, "AI-US"),
            ("cdn.oaistatic.com", "TCP", 443, None, "AI-US"),
            ("auth0.com", "TCP", 443, None, "AI-US"),
            ("arkoselabs.com", "TCP", 443, None, "AI-US"),
            ("workos.com", "TCP", 443, None, "AI-US"),
            # Claude / Anthropic -> AI-Claude
            ("claude.ai", "TCP", 443, None, "AI-Claude"),
            ("api.anthropic.com", "TCP", 443, None, "AI-Claude"),
            ("claude.com", "TCP", 443, None, "AI-Claude"),
            ("claudeusercontent.com", "TCP", 443, None, "AI-Claude"),
            ("clau.de", "TCP", 443, None, "AI-Claude"),
            # Shared non-AI overseas stay PROXY in 在家/出门 and DIRECT in 出境
            ("challenges.cloudflare.com", "TCP", 443, None, expected_non_ai),
            ("github.com", "TCP", 443, None, expected_non_ai),
            ("stripe.com", "TCP", 443, None, expected_non_ai),
            # Tailscale NAS
            ("hwnas.tailb2c131.ts.net", "TCP", 18081, None, "TAILSCALE"),
            ("", "TCP", 31805, "100.121.41.99", "TAILSCALE"),
            # Self-hosted VPS & CN direct
            ("", "TCP", 13789, "8.140.212.247", "DIRECT"),
            ("", "TCP", 13789, "65.52.162.105", "DIRECT"),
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
        ]
        if scene != "出境":
            cases.append(("", "UDP", 11010, "1.2.3.4", "DIRECT"))
        passed = 0
        for host, proto, port, ip, exp in cases:
            got, ln, rline = eval_rules(secs["Rule"], host, proto, port, ip)
            if got != exp:
                print(f"FAIL {scene} ({host or ip} {proto}/{port}): expected={exp}, got={got} (line {ln}: {rline})")
                failures += 1
            else:
                passed += 1
        print(f"PASS {scene}.conf | groups={len(groups)} | rules={len(secs['Rule']):>3} | cases={passed}/{len(cases)} | dups=0")

    if failures:
        sys.exit(1)
    print("ALL SCENE CONFIG CHECKS PASSED")


if __name__ == "__main__":
    main()
