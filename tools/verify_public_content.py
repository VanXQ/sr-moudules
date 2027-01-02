#!/usr/bin/env python3
"""Shift-Left full-tree public-content hygiene gatekeeper for VanXQ/sr-moudules.

Scans the ENTIRE repository working tree by default (all tracked files plus
untracked non-ignored files, including docs/archive/, excluding deleted paths
and .git/) to block accidental regression of:
  - local personal absolute paths (macOS / Linux / Windows user home paths)
  - concrete Tailscale MagicDNS FQDNs, CGNAT host IPs, or ULA host IPv6 addresses
  - concrete RFC 1918 LAN host/subnet IPs outside canonical supernet routing blocks
  - personal non-IANA NAS/device pseudo-TLD aliases
  - role-annotated home/LAN/campus/device/VPS/EasyTier/DERP concrete IP endpoints
  - active [Host] entries mapping hostnames to non-documentation concrete IPs
  - concrete public IP endpoints in skip-proxy / tun-excluded-routes directives
  - private keys, CA certificates, or raw proxy node credential URIs
  - unreadable files or non-binary files that fail UTF-8 decoding (only true
    binary files containing NUL bytes are skipped)

Security invariant: failure reports ONLY emit file path, line number, and rule
category — NEVER the matched sensitive snippet or raw line content.
"""

from __future__ import annotations

import argparse
from bisect import bisect_right
from dataclasses import dataclass
import ipaddress
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]

DEFAULT_EXCLUDED_PREFIXES = (".git/",)

CANONICAL_RFC1918_BLOCKS = {
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
}

CANONICAL_TAILSCALE_BLOCKS = {
    "100.64.0.0/10",
    "fd7a:115c:a1e0::/48",
}

CANONICAL_APPLE_APNS_BLOCKS = {
    "17.0.0.0/8",
    "2620:149::/32",
}

ALLOWED_DOC_OR_SYSTEM_IPV4_NETS = (
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("192.0.2.0/24"),      # RFC 5737 TEST-NET-1
    ipaddress.ip_network("198.18.0.0/15"),     # RFC 2544 benchmark / Fake-IP
    ipaddress.ip_network("198.51.100.0/24"),   # RFC 5737 TEST-NET-2
    ipaddress.ip_network("203.0.113.0/24"),    # RFC 5737 TEST-NET-3
    ipaddress.ip_network("224.0.0.0/4"),
    ipaddress.ip_network("255.255.255.255/32"),
)

ALLOWED_DOC_OR_SYSTEM_IPV6_NETS = (
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("64:ff9b::/96"),
    ipaddress.ip_network("64:ff9b:1::/48"),
    ipaddress.ip_network("2001::/32"),
    ipaddress.ip_network("2001:db8::/32"),     # RFC 3849 documentation IPv6
    ipaddress.ip_network("2002::/16"),
    ipaddress.ip_network("fe80::/10"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("ff00::/8"),
)

ALLOWED_HOST_IP_NETWORKS = (
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("192.0.2.0/24"),
    ipaddress.ip_network("198.51.100.0/24"),
    ipaddress.ip_network("203.0.113.0/24"),
    ipaddress.ip_network("2001:db8::/32"),
)

WELL_KNOWN_PUBLIC_DNS = {
    "1.1.1.1",
    "1.0.0.1",
    "8.8.8.8",
    "8.8.4.4",
    "9.9.9.9",
    "223.5.5.5",
    "223.6.6.6",
    "119.29.29.29",
    "114.114.114.114",
}

CONFIG_SUFFIXES = (".conf", ".sgmodule", ".srmodule", ".overlay", ".tmpl")

ROLE_TOPOLOGY_CTX_RE = re.compile(
    r"(?:自建|VPS|EasyTier|Azure[ \t]*DERP|DERP|双云|公网节点|公网端点|个人节点|"
    r"光猫|家里|家庭网段|家庭局域网|校园网|\bNAS\b|MacBook|"
    r"home[ \t]*(?:lan|net|router|modem|nas)|self-?hosted)",
    re.I,
)
ROLE_CN_NEEDLES = (
    "自建", "双云", "公网节点", "公网端点", "个人节点",
    "光猫", "家里", "家庭网段", "家庭局域网", "校园网",
)
ROLE_EN_PLAIN_NEEDLES = ("vps", "easytier", "derp", "macbook", "self-hosted", "selfhosted")
ROLE_NAS_LOW_RE = re.compile(r"\bnas\b")
ROLE_HOME_LOW_RE = re.compile(r"home[ \t]*(?:lan|net|router|modem|nas)")
PROXY_URI_NEEDLES = ("vmess://", "vless://", "trojan://", "hysteria2://", "tuic://", "anytls://")
DEVICE_ALIAS_NEEDLES = (".hwnas", ".macbook", ".synology", ".qnap")
IPV4_TOKEN_RE = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})(?:/(\d{1,2}))?\b")
IPV6_TOKEN_RE = re.compile(r"\b((?:[0-9a-f]{0,4}:){2,7}[0-9a-f]{0,4})(?:/(\d{1,3}))?\b", re.I)
GENERAL_ROUTE_DIRECTIVE_RE = re.compile(
    r"^[ \t]*(?:skip-proxy|tun-excluded-routes)[ \t]*=[ \t]*([^\r\n]+)$",
    re.I | re.M,
)
SECTION_HEADER_RE = re.compile(r"^[ \t]*\[([^\r\n\]]+)\][ \t]*$", re.M)


@dataclass(frozen=True)
class Rule:
    rule_id: str
    category: str
    pattern: re.Pattern[str]


RULES: tuple[Rule, ...] = (
    Rule(
        "personal-local-path",
        "personal OS home directory absolute path",
        re.compile(
            r"""(?:^|[ \t\r\f\v"'`(\[=,:])/(?:Users|home)/[A-Za-z0-9._-]+(?:/|$|[ \t\r\f\v"'`)\],;:])"""
            r"""|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+(?:\\|$|[ \t\r\f\v"'`)\],;:])""",
            re.M,
        ),
    ),
    Rule(
        "tailscale-magicdns-fqdn",
        "concrete Tailscale MagicDNS tailnet hostname",
        re.compile(r"\b[a-z0-9-]+\.tail[a-f0-9]{4,}\.ts\.net\b", re.I),
    ),
    Rule(
        "tailscale-cgnat-host",
        "concrete Tailscale CGNAT (100.64.0.0/10) host address",
        re.compile(r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}(?:/\d{1,2})?\b"),
    ),
    Rule(
        "tailscale-ula-host",
        "concrete Tailscale ULA (fd7a:115c:a1e0::/48) host IPv6 address",
        re.compile(r"\bfd7a:115c:a1e0::[0-9a-f:]+(?:/\d{1,3})?\b", re.I),
    ),
    Rule(
        "private-lan-ip",
        "concrete RFC 1918 private LAN address/subnet",
        re.compile(
            r"\b(?:192\.168\.\d{1,3}\.\d{1,3}|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|"
            r"172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3})(?:/\d{1,2})?\b"
        ),
    ),
    Rule(
        "private-device-alias",
        "personal non-IANA NAS/device pseudo-TLD alias",
        re.compile(r"\b[a-z0-9-]+\.(?:hwnas|macbook|synology|qnap)\b", re.I),
    ),
    Rule(
        "private-key-or-cert",
        "PEM private key or certificate material",
        re.compile(r"-----BEGIN (?:[A-Z0-9 ]*PRIVATE KEY|CERTIFICATE)-----"),
    ),
    Rule(
        "private-proxy-uri",
        "raw proxy node credential URI",
        re.compile(r"\b(?:vmess|vless|trojan|hysteria2|tuic|anytls)://[^\s\"']{8,}", re.I),
    ),
)


@dataclass(frozen=True)
class Finding:
    rel_path: str
    lineno: int
    rule_id: str
    category: str

    def format_redacted(self) -> str:
        return f"FAIL {self.rel_path}:{self.lineno} [{self.rule_id}] {self.category}"


def _is_allowed_match(rule_id: str, matched: str) -> bool:
    low = matched.strip().lower()
    if rule_id == "private-lan-ip":
        return low in CANONICAL_RFC1918_BLOCKS
    if rule_id == "tailscale-cgnat-host":
        return low in CANONICAL_TAILSCALE_BLOCKS
    if rule_id == "tailscale-ula-host":
        return low in CANONICAL_TAILSCALE_BLOCKS or low.endswith("::/48")
    return False


def _is_allowed_host_ip(value: str) -> bool:
    try:
        ip_obj = ipaddress.ip_address(value.strip())
    except ValueError:
        return True
    return any(ip_obj in net for net in ALLOWED_HOST_IP_NETWORKS)


def _is_allowed_topology_ipv4(full_token: str, addr_str: str) -> bool:
    low = full_token.lower()
    if low in CANONICAL_RFC1918_BLOCKS or low in CANONICAL_TAILSCALE_BLOCKS:
        return True
    if addr_str in WELL_KNOWN_PUBLIC_DNS:
        return True
    try:
        if "/" in full_token:
            net = ipaddress.ip_network(full_token, strict=False)
            return any(net.subnet_of(allowed) for allowed in ALLOWED_DOC_OR_SYSTEM_IPV4_NETS)
        ip_obj = ipaddress.ip_address(addr_str)
    except ValueError:
        return True
    return any(ip_obj in allowed for allowed in ALLOWED_DOC_OR_SYSTEM_IPV4_NETS)


def _is_allowed_topology_ipv6(full_token: str, addr_str: str) -> bool:
    low = full_token.lower()
    if low in CANONICAL_TAILSCALE_BLOCKS or low.endswith("::/48"):
        return True
    try:
        if "/" in full_token:
            net = ipaddress.ip_network(full_token, strict=False)
            if net.exploded.lower().startswith("fd7a:115c:a1e0:") and net.prefixlen > 48:
                return False
            return any(net.subnet_of(allowed) for allowed in ALLOWED_DOC_OR_SYSTEM_IPV6_NETS)
        ip_obj = ipaddress.ip_address(addr_str)
    except ValueError:
        return True
    if ip_obj.exploded.lower().startswith("fd7a:115c:a1e0:"):
        return False
    return any(ip_obj in allowed for allowed in ALLOWED_DOC_OR_SYSTEM_IPV6_NETS)


def _line_has_disallowed_topology_ip(line: str) -> bool:
    for m in IPV4_TOKEN_RE.finditer(line):
        if not _is_allowed_topology_ipv4(m.group(0), m.group(1)):
            return True
    for m in IPV6_TOKEN_RE.finditer(line):
        if ":" not in m.group(1):
            continue
        if not _is_allowed_topology_ipv6(m.group(0), m.group(1)):
            return True
    return False


def _has_directive_public_endpoint(rhs: str) -> bool:
    for item in rhs.split(","):
        tok = item.strip()
        if not tok or tok.startswith("${") or tok.startswith("%"):
            continue
        low = tok.lower()
        if (
            low in CANONICAL_RFC1918_BLOCKS
            or low in CANONICAL_TAILSCALE_BLOCKS
            or low in CANONICAL_APPLE_APNS_BLOCKS
        ):
            continue
        try:
            net = ipaddress.ip_network(tok, strict=False)
        except ValueError:
            continue
        if isinstance(net, ipaddress.IPv4Network):
            if any(net.subnet_of(allowed) for allowed in ALLOWED_DOC_OR_SYSTEM_IPV4_NETS):
                continue
            return True
        if isinstance(net, ipaddress.IPv6Network):
            if any(net.subnet_of(allowed) for allowed in ALLOWED_DOC_OR_SYSTEM_IPV6_NETS):
                continue
            return True
    return False


def _rule_may_match(rule_id: str, text: str, low: str) -> bool:
    if rule_id == "personal-local-path":
        return "/Users/" in text or "/home/" in text or "\\Users\\" in text
    if rule_id == "tailscale-magicdns-fqdn":
        return ".ts.net" in low
    if rule_id == "tailscale-cgnat-host":
        return "100." in text
    if rule_id == "tailscale-ula-host":
        return "fd7a:115c:a1e0::" in low
    if rule_id == "private-lan-ip":
        return "192.168." in text or "10." in text or "172." in text
    if rule_id == "private-device-alias":
        return any(n in low for n in DEVICE_ALIAS_NEEDLES)
    if rule_id == "private-key-or-cert":
        return "-----BEGIN " in text
    if rule_id == "private-proxy-uri":
        return any(n in low for n in PROXY_URI_NEEDLES)
    return True


def _iter_role_match_offsets(text: str, low: str) -> list[int]:
    if len(low) != len(text):
        return [m.start() for m in ROLE_TOPOLOGY_CTX_RE.finditer(text)]
    offsets: list[int] = []
    if not text.isascii():
        for needle in ROLE_CN_NEEDLES:
            pos = text.find(needle)
            while pos != -1:
                offsets.append(pos)
                pos = text.find(needle, pos + len(needle))
    for needle in ROLE_EN_PLAIN_NEEDLES:
        pos = low.find(needle)
        while pos != -1:
            offsets.append(pos)
            pos = low.find(needle, pos + len(needle))
    if "nas" in low:
        offsets.extend(m.start() for m in ROLE_NAS_LOW_RE.finditer(low))
    if "home" in low:
        offsets.extend(m.start() for m in ROLE_HOME_LOW_RE.finditer(low))
    return offsets


def scan_text(rel_path: str, text: str) -> list[Finding]:
    findings: list[Finding] = []
    check_config = rel_path.endswith(CONFIG_SUFFIXES)
    low = text.lower()

    line_starts: list[int] | None = None
    lines_cache: list[str] | None = None

    def ensure_line_index() -> None:
        nonlocal line_starts, lines_cache
        if line_starts is not None:
            return
        raw_lines = text.splitlines(keepends=True)
        starts: list[int] = []
        stripped_lines: list[str] = []
        pos = 0
        for rl in raw_lines:
            starts.append(pos)
            stripped_lines.append(rl.rstrip("\r\n"))
            pos += len(rl)
        line_starts = starts
        lines_cache = stripped_lines

    def offset_to_lineno(pos: int) -> int:
        ensure_line_index()
        assert line_starts is not None
        return bisect_right(line_starts, pos)

    seen_rule_lines: set[tuple[int, str]] = set()
    for rule in RULES:
        if not _rule_may_match(rule.rule_id, text, low):
            continue
        for match in rule.pattern.finditer(text):
            if _is_allowed_match(rule.rule_id, match.group(0)):
                continue
            lineno = offset_to_lineno(match.start())
            key = (lineno, rule.rule_id)
            if key not in seen_rule_lines:
                seen_rule_lines.add(key)
                findings.append(Finding(rel_path, lineno, rule.rule_id, rule.category))

    seen_role_lines: set[int] = set()
    for pos in _iter_role_match_offsets(text, low):
        lineno = offset_to_lineno(pos)
        if lineno in seen_role_lines:
            continue
        seen_role_lines.add(lineno)
        assert lines_cache is not None
        if _line_has_disallowed_topology_ip(lines_cache[lineno - 1]):
            findings.append(
                Finding(
                    rel_path,
                    lineno,
                    "role-annotated-topology-endpoint",
                    "role-annotated home/LAN/campus/device or self-hosted IP endpoint",
                )
            )

    if check_config:
        for match in GENERAL_ROUTE_DIRECTIVE_RE.finditer(text):
            if _has_directive_public_endpoint(match.group(1)):
                lineno = offset_to_lineno(match.start())
                findings.append(
                    Finding(
                        rel_path,
                        lineno,
                        "self-hosted-host-endpoint",
                        "concrete non-documentation IP endpoint in skip-proxy/tun-excluded-routes",
                    )
                )

        if "[Host]" in text:
            headers = list(SECTION_HEADER_RE.finditer(text))
            for idx, hdr in enumerate(headers):
                if hdr.group(1) != "Host":
                    continue
                cur_lineno = offset_to_lineno(hdr.start())
                block_end = headers[idx + 1].start() if idx + 1 < len(headers) else len(text)
                block_text = text[hdr.end() : block_end]
                if block_text.startswith("\r\n"):
                    block_text = block_text[2:]
                elif block_text.startswith(("\n", "\r")):
                    block_text = block_text[1:]
                for rel_ln, raw_line in enumerate(block_text.splitlines(), cur_lineno + 1):
                    stripped = raw_line.strip()
                    if not stripped or stripped.startswith("#") or "=" not in stripped:
                        continue
                    _, rhs = stripped.split("=", 1)
                    if not _is_allowed_host_ip(rhs):
                        findings.append(
                            Finding(
                                rel_path,
                                rel_ln,
                                "private-host-mapping",
                                "active [Host] mapping to non-documentation concrete IP",
                            )
                        )

    if len(findings) > 1:
        findings.sort(key=lambda f: f.lineno)
    return findings


def _git_ls_files(root: Path, extra_args: list[str]) -> set[str] | None:
    try:
        proc = subprocess.run(
            ["git", "ls-files", "-z", *extra_args],
            cwd=root,
            capture_output=True,
            check=True,
        )
    except (subprocess.SubprocessError, FileNotFoundError):
        return None
    return {p for p in proc.stdout.decode("utf-8").split("\0") if p}


def iter_target_files(root: Path) -> list[Path]:
    listed = _git_ls_files(root, ["--cached", "--others", "--exclude-standard"])
    if listed is not None:
        deleted = _git_ls_files(root, ["--deleted"]) or set()
        candidates = [root / rel for rel in sorted(listed - deleted)]
    else:
        candidates = sorted(p for p in root.rglob("*") if not p.is_dir())

    files: list[Path] = []
    for path in candidates:
        rel = path.relative_to(root).as_posix()
        if any(rel.startswith(prefix) for prefix in DEFAULT_EXCLUDED_PREFIXES):
            continue
        if path.is_dir() and not path.is_symlink():
            continue
        files.append(path)
    return files


def scan_repo(root: Path) -> tuple[int, list[Finding]]:
    scanned = 0
    findings: list[Finding] = []
    for path in iter_target_files(root):
        rel = path.relative_to(root).as_posix()
        try:
            raw = path.read_bytes()
        except OSError:
            findings.append(
                Finding(rel, 0, "file-read-error", "unable to read file from working tree")
            )
            continue
        if b"\x00" in raw:
            continue  # clean skip for true binary files
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            findings.append(
                Finding(rel, 0, "non-utf8-text", "non-binary file failed UTF-8 decoding")
            )
            continue
        scanned += 1
        findings.extend(scan_text(rel, text))
    return scanned, findings


def run_self_test() -> int:
    # Build synthetic fixtures programmatically so this script stays clean under self-scan.
    samples = [
        ("fixture.md", "path: " + "/Us" + "ers/alice/work", "personal-local-path", "alice"),
        ("fixture.md", "host: " + "box.tail" + "00cafe.ts.net", "tailscale-magicdns-fqdn", "00cafe"),
        ("fixture.md", "ip: " + "100.100." + "100.10", "tailscale-cgnat-host", "100.100."),
        ("fixture.md", "ip6: " + "fd7a:115c:" + "a1e0::1234", "tailscale-ula-host", "1234"),
        ("fixture.md", "lan: " + "192.168." + "99.42", "private-lan-ip", "99.42"),
        ("fixture.md", "alias: " + "demo." + "hwnas", "private-device-alias", "demo"),
        (
            "fixture.md",
            "Easy" + "Tier / Azure 端点：" + "198.51.101." + "20/32",
            "role-annotated-topology-endpoint",
            "101.20",
        ),
        (
            "fixture.md",
            "光猫 + 家里局域网：" + "192.168." + "44.0/24",
            "role-annotated-topology-endpoint",
            "44.0/24",
        ),
        (
            "fixture.conf",
            "[General]\nskip-proxy = " + "198.51.101." + "7/32, localhost\n",
            "self-hosted-host-endpoint",
            "101.7",
        ),
        (
            "fixture.conf",
            "[General]\ntun-excluded-routes = " + "17.0.0." + "1/32, 127.0.0.0/8\n",
            "self-hosted-host-endpoint",
            "17.0.0.1",
        ),
        (
            "fixture.conf",
            "[Host]\nbox.example.lan = " + "198.18." + "0.9\n",
            "private-host-mapping",
            "198.18",
        ),
        ("fixture.pem", "-----BEGIN " + "PRIVATE KEY-----", "private-key-or-cert", "BEGIN"),
        ("fixture.txt", "vm" + "ess://YWJjZGVmZ2hpamts", "private-proxy-uri", "YWJj"),
    ]
    for rel, text, expected_rule, secret_token in samples:
        hits = scan_text(rel, text)
        hit_ids = {f.rule_id for f in hits}
        assert expected_rule in hit_ids, f"self-test missed {expected_rule} (got {hit_ids})"
        for finding in hits:
            rendered = finding.format_redacted()
            assert secret_token not in rendered, f"self-test leaked token in output: {rendered}"

    benign = "\n".join(
        [
            "[General]",
            "skip-proxy = 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 192.0.2.1/32, localhost",
            "tun-excluded-routes = 127.0.0.0/8, 169.254.0.0/16, 198.18.0.0/15, 2001:db8::/32, 17.0.0.0/8, 2620:149::/32",
            "[Rule]",
            "IP-CIDR,10.0.0.0/8,DIRECT,no-resolve",
            "IP-CIDR,172.16.0.0/12,DIRECT,no-resolve",
            "IP-CIDR,192.168.0.0/16,DIRECT,no-resolve",
            "IP-CIDR,100.64.0.0/10,TAILSCALE,no-resolve",
            "IP-CIDR6,FD7A:115C:A1E0::/48,TAILSCALE,no-resolve",
            "DOMAIN-SUFFIX,ts.net,TAILSCALE",
            "https://example.com/home/feed",
            "device.example-tailnet.ts.net",
            "EasyTier 端点示例：203.0.113.10/32（RFC 5737 占位）",
            "光猫与家里局域网示例：192.0.2.0/25 与 192.0.2.128/25",
            "[Host]",
            "nas.example.lan = 192.0.2.10",
        ]
    )
    benign_hits = scan_text("benign.conf", benign)
    assert not benign_hits, f"self-test false positives: {[f.format_redacted() for f in benign_hits]}"

    # Multiline exact line-number accuracy check (including column-0 match after newline & [Host] offset)
    ml_fixture = "\n".join(
        [
            "[General]",
            "ipv6 = true",
            "/Us" + "ers/alice/work",
            "skip-proxy = " + "198.51.101." + "7/32",
            "",
            "[Host]",
            "# comment",
            "box.example.lan = " + "198.18." + "0.9",
        ]
    )
    ml_hits = [(f.lineno, f.rule_id) for f in scan_text("multi.conf", ml_fixture)]
    assert ml_hits == [
        (3, "personal-local-path"),
        (4, "self-hosted-host-endpoint"),
        (8, "private-host-mapping"),
    ], f"self-test multiline line-number mismatch: {ml_hits}"

    # Working-tree integration self-test: untracked detection, docs/archive inclusion,
    # non-UTF-8 explicit failure, deleted exclusion, and true binary clean skip.
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        (repo / ".gitignore").write_text("ignored.txt\n", encoding="utf-8")
        (repo / "ignored.txt").write_text("path: " + "/Us" + "ers/bob/secret\n", encoding="utf-8")
        (repo / "tracked-deleted.txt").write_text("clean\n", encoding="utf-8")
        (repo / "docs" / "archive").mkdir(parents=True)
        (repo / "docs" / "archive" / "old.md").write_text(
            "VPS: " + "198.51.101." + "9/32\n", encoding="utf-8"
        )
        subprocess.run(["git", "add", ".gitignore", "tracked-deleted.txt", "docs/archive/old.md"], cwd=repo, check=True)
        (repo / "tracked-deleted.txt").unlink()
        (repo / "untracked-leak.md").write_text(
            "path: " + "/ho" + "me/charlie/work\n", encoding="utf-8"
        )
        (repo / "bad-encoding.txt").write_bytes(b"\xff\xfeinvalid-utf8-bytes")
        (repo / "true-binary.bin").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\xff\xfe")

        _, tree_hits = scan_repo(repo)
        by_path = {(f.rel_path, f.rule_id) for f in tree_hits}
        assert ("docs/archive/old.md", "role-annotated-topology-endpoint") in by_path, by_path
        assert ("untracked-leak.md", "personal-local-path") in by_path, by_path
        assert ("bad-encoding.txt", "non-utf8-text") in by_path, by_path
        assert all(f.rel_path != "ignored.txt" for f in tree_hits), by_path
        assert all(f.rel_path != "tracked-deleted.txt" for f in tree_hits), by_path
        assert all(f.rel_path != "true-binary.bin" for f in tree_hits), by_path
        for finding in tree_hits:
            rendered = finding.format_redacted()
            for leaked in ("charlie", "198.51.101", "bob"):
                assert leaked not in rendered, f"tree self-test leaked token: {rendered}"

    print(
        f"SELF-TEST OK ({len(samples)} rule fixtures + benign control + "
        "full-tree untracked/archive/non-utf8/binary/deleted checks, zero snippet echo)"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root to scan")
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in synthetic detection, working-tree & non-echo self-test",
    )
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    scanned, findings = scan_repo(args.root.resolve())
    if findings:
        for finding in findings:
            print(finding.format_redacted(), file=sys.stderr)
        print(
            f"PUBLIC CONTENT HYGIENE FAILED: {len(findings)} finding(s) across {scanned} files",
            file=sys.stderr,
        )
        return 1

    print(f"PUBLIC CONTENT HYGIENE OK: 0 findings across {scanned} working-tree files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
