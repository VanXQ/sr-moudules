#!/usr/bin/env python3
"""Shift-Left public-content hygiene gatekeeper for VanXQ/sr-moudules.

Scans active tracked repository text files to block accidental regression of:
  - local personal absolute paths (macOS / Linux / Windows user home paths)
  - concrete Tailscale MagicDNS FQDNs, CGNAT host IPs, or ULA host IPv6 addresses
  - concrete RFC 1918 LAN host/subnet IPs outside canonical supernet routing blocks
  - personal non-IANA NAS/device pseudo-TLD aliases
  - active [Host] entries mapping hostnames to non-documentation concrete IPs
  - private keys, CA certificates, or raw proxy node credential URIs

Security invariant: failure reports ONLY emit file path, line number, and rule category
— NEVER the matched sensitive snippet or raw line content.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import ipaddress
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

DEFAULT_EXCLUDED_PREFIXES = (
    "docs/archive/",
    ".git/",
)

CANONICAL_RFC1918_BLOCKS = {
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
}

CANONICAL_TAILSCALE_BLOCKS = {
    "100.64.0.0/10",
    "fd7a:115c:a1e0::/48",
}

ALLOWED_HOST_IP_NETWORKS = (
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("192.0.2.0/24"),      # RFC 5737 TEST-NET-1
    ipaddress.ip_network("198.51.100.0/24"),   # RFC 5737 TEST-NET-2
    ipaddress.ip_network("203.0.113.0/24"),    # RFC 5737 TEST-NET-3
    ipaddress.ip_network("2001:db8::/32"),     # RFC 3849 documentation IPv6
)

HOST_SECTION_SUFFIXES = (".conf", ".sgmodule", ".srmodule", ".overlay", ".tmpl")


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
            r"""(?:^|[\s"'`(\[=,:])/(?:Users|home)/[A-Za-z0-9._-]+(?:/|$|[\s"'`)\],;:])"""
            r"""|[A-Za-z]:\\Users\\[A-Za-z0-9._-]+(?:\\|$|[\s"'`)\],;:])"""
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


def scan_text(rel_path: str, text: str) -> list[Finding]:
    findings: list[Finding] = []
    check_host_section = rel_path.endswith(HOST_SECTION_SUFFIXES)
    in_host_section = False

    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if check_host_section and stripped.startswith("[") and stripped.endswith("]"):
            in_host_section = stripped == "[Host]"

        seen_rules: set[str] = set()
        for rule in RULES:
            for match in rule.pattern.finditer(line):
                if _is_allowed_match(rule.rule_id, match.group(0)):
                    continue
                if rule.rule_id not in seen_rules:
                    seen_rules.add(rule.rule_id)
                    findings.append(Finding(rel_path, lineno, rule.rule_id, rule.category))
                break

        if in_host_section and stripped and not stripped.startswith("#") and "=" in stripped:
            _, rhs = stripped.split("=", 1)
            if not _is_allowed_host_ip(rhs):
                findings.append(
                    Finding(
                        rel_path,
                        lineno,
                        "private-host-mapping",
                        "active [Host] mapping to non-documentation concrete IP",
                    )
                )

    return findings


def iter_target_files(root: Path, include_archive: bool = False) -> list[Path]:
    excluded = (".git/",) if include_archive else DEFAULT_EXCLUDED_PREFIXES
    try:
        proc = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=root,
            capture_output=True,
            check=True,
        )
        rel_paths = [p for p in proc.stdout.decode("utf-8").split("\0") if p]
        candidates = [root / rel for rel in rel_paths]
    except (subprocess.SubprocessError, FileNotFoundError):
        candidates = [p for p in root.rglob("*") if p.is_file()]

    files: list[Path] = []
    for path in sorted(candidates):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if any(rel.startswith(prefix) for prefix in excluded):
            continue
        files.append(path)
    return files


def scan_repo(root: Path, include_archive: bool = False) -> tuple[int, list[Finding]]:
    scanned = 0
    findings: list[Finding] = []
    for path in iter_target_files(root, include_archive=include_archive):
        raw = path.read_bytes()
        if b"\x00" in raw:
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        scanned += 1
        rel = path.relative_to(root).as_posix()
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
        ("fixture.conf", "[Host]\nbox.example.lan = " + "198.18." + "0.9\n", "private-host-mapping", "198.18"),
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
            "IP-CIDR,10.0.0.0/8,DIRECT,no-resolve",
            "IP-CIDR,172.16.0.0/12,DIRECT,no-resolve",
            "IP-CIDR,192.168.0.0/16,DIRECT,no-resolve",
            "IP-CIDR,100.64.0.0/10,TAILSCALE,no-resolve",
            "IP-CIDR6,FD7A:115C:A1E0::/48,TAILSCALE,no-resolve",
            "DOMAIN-SUFFIX,ts.net,TAILSCALE",
            "https://example.com/home/feed",
            "device.example-tailnet.ts.net",
            "[Host]",
            "nas.example.lan = 192.0.2.10",
        ]
    )
    benign_hits = scan_text("benign.conf", benign)
    assert not benign_hits, f"self-test false positives: {[f.format_redacted() for f in benign_hits]}"
    print(f"SELF-TEST OK ({len(samples)} positive + benign control, zero snippet echo)")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root to scan")
    parser.add_argument(
        "--include-archive",
        action="store_true",
        help="Also scan frozen docs/archive/ historical files",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run built-in synthetic detection & non-echo self-test",
    )
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    scanned, findings = scan_repo(args.root.resolve(), include_archive=args.include_archive)
    if findings:
        for finding in findings:
            print(finding.format_redacted(), file=sys.stderr)
        print(
            f"PUBLIC CONTENT HYGIENE FAILED: {len(findings)} finding(s) across {scanned} files",
            file=sys.stderr,
        )
        return 1

    print(f"PUBLIC CONTENT HYGIENE OK: 0 findings across {scanned} active files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
