"""Run real scene checks against in-memory faults. No config writes."""
import contextlib
import io
import re
import runpy
from pathlib import Path
from unittest.mock import patch

verify = runpy.run_path(str(Path(__file__).with_name("verify-scene-configs.py")))
home = verify["CONFIGS"]["在家"]
source = home.read_text()
read = Path.read_text
faults = {
    "IPv6": re.sub(r"^IP-CIDR6,FD7A:115C:A1E0::/48,TAILSCALE,no-resolve\n", "", source, flags=re.M),
    "controlplane": source.replace("DOMAIN-SUFFIX,tailscale.com,DIRECT", ""),
    "login.tailscale.com": source.replace("DOMAIN,login.tailscale.com,PROXY\n", ""),
    "always-real-ip": source.replace("controlplane.tailscale.com, derp*.tailscale.com", "controlplane.tailscale.com, *.tailscale.com"),
    "MagicDNS": source.replace("[Host]\n", "[Host]\n*.ts.net = 192.0.2.1\n"),
    "Host": source.replace("[Host]\n", "[Host]\nnas.example.lan = 192.0.2.10\n"),
    "duplicate": source.replace(
        "IP-CIDR,100.64.0.0/10,TAILSCALE,no-resolve\n",
        "IP-CIDR,100.64.0.0/10,TAILSCALE,no-resolve\nIP-CIDR,100.64.0.0/10,TAILSCALE,no-resolve\n",
    ),
    "18081": source.replace("[Rule]\n", "[Rule]\nDST-PORT,18081,REJECT\n"),
    "floating": re.sub(r"(ios_rule_script/)[0-9a-f]{40}(/)", r"\1master\2", source, count=1),
    "AI-JP": source.replace("policy-select-name=日本 02-优化-GPT", "policy-select-name=日本 02-大厂优化-GPT"),
}
passed = 0
for label, damaged in faults.items():
    assert damaged != source, label
    output = io.StringIO()
    with patch.object(Path, "read_text", lambda p, **kw: damaged if p == home else read(p, **kw)):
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
