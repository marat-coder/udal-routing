"""Explicit, versioned domain-suffix overrides; no changes to GEO categories."""
import argparse
import hashlib
import ipaddress
import json
import re
from pathlib import Path

BASELINE_SHA256 = "8654b9f9b941e0e43c384eee5adb152d113916286cc75abc5faa8a17a0133942"
KEY = "customProxyDomains"
MAX_DOMAINS = 256
LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z", re.ASCII)


def custom_proxy_domains(policy):
    items = policy.get(KEY, [])
    if not isinstance(items, list) or len(items) > MAX_DOMAINS:
        raise ValueError("FAIL: customProxyDomains must be a list of at most 256 entries")
    seen = set()
    for item in items:
        if not isinstance(item, str) or not item.startswith("domain:"):
            raise ValueError("FAIL: custom rule must use domain: prefix")
        name = item[len("domain:"):]
        labels = name.split(".")
        if (len(name) > 253 or len(labels) < 2 or not labels[-1][0:1].isalpha()
                or not all(LABEL.fullmatch(label) for label in labels)):
            raise ValueError("FAIL: custom rule must be a lowercase ASCII domain suffix")
        try:
            ipaddress.ip_address(name)
        except ValueError:
            pass
        else:
            raise ValueError("FAIL: IP literals are not custom domains")
        if item in seen or item in policy["proxySites"]:
            raise ValueError("FAIL: duplicate custom rule")
        seen.add(item)
    return list(items)


def effective_proxy_sites(policy):
    return list(policy["proxySites"]) + custom_proxy_domains(policy)


def validate_policy_extension(policy, baseline):
    if KEY not in policy:
        raise ValueError("FAIL: active policy missing customProxyDomains")
    if KEY in baseline or {k: v for k, v in policy.items() if k != KEY} != baseline:
        raise ValueError("FAIL: base routing policy differs from immutable baseline")
    return custom_proxy_domains(policy)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--baseline", required=True, type=Path)
    args = parser.parse_args()
    raw = args.baseline.read_bytes()
    if hashlib.sha256(raw).hexdigest() != BASELINE_SHA256:
        raise SystemExit("FAIL: immutable baseline policy hash changed")
    try:
        domains = validate_policy_extension(json.loads(args.policy.read_text(encoding="utf-8")), json.loads(raw))
    except ValueError as exc:
        raise SystemExit(str(exc))
    print("CUSTOM_PROXY_DOMAINS=" + str(len(domains)))
    print("ROUTING_POLICY_BASELINE_LOCK=PASS")


if __name__ == "__main__":
    main()
