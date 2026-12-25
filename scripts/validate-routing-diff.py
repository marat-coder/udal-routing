#!/usr/bin/env python3
import argparse
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--baseline", required=True)
p.add_argument("--candidate", required=True)
a = p.parse_args()

base = json.loads(Path(a.baseline).read_text(encoding="utf-8"))
cand = json.loads(Path(a.candidate).read_text(encoding="utf-8"))

expected_proxy_ip = ["geoip:telegram", "geoip:facebook"]
if base.get("ProxyIp") != expected_proxy_ip:
    raise SystemExit("FAIL: unexpected baseline ProxyIp")
if cand.get("ProxyIp") != expected_proxy_ip:
    raise SystemExit("FAIL: candidate ProxyIp mismatch")
if "geoip:ru-blocked" in cand.get("ProxyIp", []):
    raise SystemExit("FAIL: broad geoip:ru-blocked is active")

base_proxy_sites = base.get("ProxySites")
if (not isinstance(base_proxy_sites, list) or "geosite:ookla-speedtest" in base_proxy_sites
        or cand.get("ProxySites") != base_proxy_sites + ["geosite:ookla-speedtest"]):
    raise SystemExit("FAIL: ProxySites must add only geosite:ookla-speedtest")

if base.keys() != cand.keys():
    raise SystemExit("FAIL: unexpected routing field set")
changed = [k for k in sorted(base) if base[k] != cand[k]]
expected = {"Geoipurl", "Geositeurl", "LastUpdated", "ProxySites"}

if set(changed) != expected:
    raise SystemExit(f"FAIL: unexpected routing semantic diff: {changed}")

print("ROUTING_SEMANTIC_DIFF_KEYS=" + ",".join(changed))
print("ROUTING_PROXYIP=geoip:telegram,geoip:facebook")
print("ROUTING_SEMANTIC_DIFF=PASS")
