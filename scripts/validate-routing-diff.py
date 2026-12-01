#!/usr/bin/env python3
import argparse
import json
from pathlib import Path
from custom_proxy_domains import effective_proxy_sites, custom_proxy_domains

p = argparse.ArgumentParser()
p.add_argument("--baseline", required=True)
p.add_argument("--candidate", required=True)
p.add_argument("--policy", required=True)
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

policy = json.loads(Path(a.policy).read_text(encoding="utf-8"))
if base.get("ProxySites") != policy["proxySites"]:
    raise SystemExit("FAIL: unexpected baseline ProxySites")
if cand.get("ProxySites") != effective_proxy_sites(policy):
    raise SystemExit("FAIL: candidate ProxySites mismatch")
if set(base) != set(cand):
    raise SystemExit("FAIL: routing key set changed")

keys = sorted(base)
changed = [k for k in keys if base.get(k) != cand.get(k)]
expected = {"Geoipurl", "Geositeurl", "LastUpdated"}
if custom_proxy_domains(policy):
    expected.add("ProxySites")

if set(changed) != expected:
    raise SystemExit(f"FAIL: unexpected routing semantic diff: {changed}")

print("ROUTING_SEMANTIC_DIFF_KEYS=" + ",".join(changed))
print("ROUTING_PROXYIP=geoip:telegram,geoip:facebook")
print("ROUTING_SEMANTIC_DIFF=PASS")
