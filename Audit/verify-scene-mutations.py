"""Run real scene checks against in-memory faults. No config writes."""
import contextlib
import io
import re
import runpy
from pathlib import Path
from unittest.mock import patch

verify = runpy.run_path(str(Path(__file__).with_name("verify-scene-configs.py")))
home = verify["CONFIGS"]["在家"]
abroad = verify["CONFIGS"]["出境"]
home_source = home.read_text()
abroad_source = abroad.read_text()
read = Path.read_text

faults = {
    "IPv6": (home, re.sub(r"^IP-CIDR6,FD7A:115C:A1E0::/48,TAILSCALE,no-resolve\n", "", home_source, flags=re.M)),
    "controlplane": (home, home_source.replace("DOMAIN-SUFFIX,tailscale.com,DIRECT", "")),
    "login.tailscale.com": (home, home_source.replace("DOMAIN,login.tailscale.com,PROXY\n", "")),
    "always-real-ip": (home, home_source.replace("controlplane.tailscale.com, derp*.tailscale.com", "controlplane.tailscale.com, *.tailscale.com")),
    "MagicDNS": (home, home_source.replace("[Host]\n", "[Host]\n*.ts.net = 192.0.2.1\n")),
    "Host": (home, home_source.replace("[Host]\n", "[Host]\nnas.example.lan = 192.0.2.10\n")),
    "duplicate": (
        home,
        home_source.replace(
            "IP-CIDR,100.64.0.0/10,TAILSCALE,no-resolve\n",
            "IP-CIDR,100.64.0.0/10,TAILSCALE,no-resolve\nIP-CIDR,100.64.0.0/10,TAILSCALE,no-resolve\n",
        ),
    ),
    "18081": (home, home_source.replace("[Rule]\n", "[Rule]\nDST-PORT,18081,REJECT\n")),
    "floating": (home, re.sub(r"(ios_rule_script/)[0-9a-f]{40}(/)", r"\1master\2", home_source, count=1)),
    "AI-JP": (home, home_source.replace("[Proxy Group]\n", "[Proxy Group]\nAI-JP = select, policy-regex-filter=(?i)JP\n")),
    "AI-Google": (home, home_source.replace("[Proxy Group]\n", "[Proxy Group]\nAI-Google = select, AI-US, policy-select-name=AI-US\n")),
    "AI-US": (home, home_source.replace("policy-select-name=美国 01-优化-GPT", "policy-select-name=美国 01-优化-GPT, hidden=true")),
    "AI": (abroad, abroad_source.replace("AI = select, AI-US, DIRECT, policy-select-name=AI-US", "AI = select, AI-US, DIRECT, policy-select-name=DIRECT")),
    "challenges.cloudflare.com": (home, home_source.replace("DOMAIN,challenges.cloudflare.com,AI-US", "DOMAIN,challenges.cloudflare.com,PROXY")),
    "grok.com": (home, home_source.replace("DOMAIN-SUFFIX,grok.com,AI-US\n", "")),
    "*.push.apple.com": (home, home_source.replace(", *.push.apple.com", "", 1)),
    "17.0.0.0/8": (home, home_source.replace(", 17.0.0.0/8, 2620:149::/32", "")),
    "weatherkit.apple.com": (home, home_source.replace("always-real-ip = ", "always-real-ip = weatherkit.apple.com, ")),
    "RULE-SET": (home, home_source.replace("WeChat.list,DIRECT,no-resolve", "WeChat.list,DIRECT")),
    "twimg.com": (home, home_source.replace("AND,((DOMAIN-SUFFIX,twimg.com),(PROTOCOL,UDP),(DST-PORT,443)),REJECT-NO-DROP\n", "")),
    "twitter.com": (home, home_source.replace("DOMAIN-SUFFIX,twitter.com,PROXY\n", "")),
}
passed = 0
for label, (target, damaged) in faults.items():
    orig = home_source if target == home else abroad_source
    assert damaged != orig, label
    output = io.StringIO()
    with patch.object(Path, "read_text", lambda p, _t=target, _d=damaged, **kw: _d if p == _t else read(p, **kw)):
        try:
            with contextlib.redirect_stdout(output):
                verify["main"]()
        except (AssertionError, SystemExit) as error:
            reason = str(error) if isinstance(error, AssertionError) else output.getvalue().splitlines()[0]
            assert label in reason, (label, "unexpected rejection", reason)
            print("REJECT", label)
            passed += 1
        else:
            print("MISSED", label)
print(f"{passed}/{len(faults)} faults detected")
raise SystemExit(passed != len(faults))
