import copy
import json
import tempfile
import unittest
from pathlib import Path

from common import ROOT, POLICY, PY, REPO, TAG, LAST, build_routing, run, make_bundle, validate_bundle
from custom_proxy_domains import custom_proxy_domains, effective_proxy_sites, validate_policy_extension


class CustomDomainsTests(unittest.TestCase):
    def setUp(self):
        self.base_path = ROOT / "config/baseline-routing-policy-2026.09.25.3.json"
        self.base = json.loads(self.base_path.read_text())
        self.policy = json.loads(POLICY.read_text())

    def test_owner_rules_and_unchanged_base(self):
        rules = validate_policy_extension(self.policy, self.base)
        self.assertIn("domain:orbi.build", rules)
        self.assertIn("domain:docs.rw", rules)
        self.assertEqual(effective_proxy_sites(self.policy), self.base["proxySites"] + rules)

    def test_empty_and_future_rules(self):
        for rules in ([], ["domain:example.org"], ["domain:sub.example.org"]):
            p = dict(self.policy, customProxyDomains=rules)
            self.assertEqual(validate_policy_extension(p, self.base), rules)
            self.assertEqual(effective_proxy_sites(p), self.base["proxySites"] + rules)
        self.assertEqual(effective_proxy_sites(self.base), self.base["proxySites"])

    def test_invalid_inputs(self):
        for rules in (None, {}, "domain:example.org", [False], ["domain:ru"],
                      ["domain:*.example.org"], ["domain:EXAMPLE.org"], ["domain:example.org."],
                      ["domain:example.org:443"], ["domain:https://example.org"],
                      ["domain:127.0.0.1"], ["domain:1.2.3.4"], ["domain:foo..org"],
                      ["domain:-foo.org"], ["domain:foo-.org"], ["domain:a.org "],
                      ["regexp:.*"], ["geosite:github"], ["domain:example.org"] * 2,
                      ["domain:x" + str(i) + ".org" for i in range(257)]):
            with self.subTest(rules=str(rules)[:100]):
                with self.assertRaises(ValueError):
                    custom_proxy_domains(dict(self.policy, customProxyDomains=rules))

    def test_base_mutation_fails(self):
        for key, value in (("globalProxy", True), ("proxyIp", ["geoip:ru-blocked"]),
                           ("routeOrder", "proxy-direct-block"), ("proxySites", [])):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    validate_policy_extension(dict(self.policy, **{key: value}), self.base)
        with self.assertRaises(ValueError):
            validate_policy_extension(self.base, self.base)

    def test_real_builder_and_diff_guard(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            baseline = root / "baseline.json"
            original = build_routing.desired(self.base, REPO, "2026.09.25.3", LAST - 1, "snapshot")
            baseline.write_text(json.dumps(original, indent=2) + "\n")
            candidate = root / "candidate.json"
            run(PY, "scripts/build-routing.py", "--template", str(baseline), "--policy", str(POLICY),
                "--repo", REPO, "--tag", TAG, "--url-mode", "snapshot", "--last-updated", str(LAST),
                "--output", str(candidate))
            args = (PY, "scripts/validate-routing-diff.py", "--baseline", str(baseline),
                    "--candidate", str(candidate), "--policy", str(POLICY))
            self.assertEqual(run(*args).returncode, 0)
            good = json.loads(candidate.read_text())
            self.assertEqual(good["ProxySites"], effective_proxy_sites(self.policy))
            for key, value in (("ProxySites", self.base["proxySites"]), ("ProxyIp", ["geoip:ru-blocked"]),
                               ("GlobalProxy", True), ("RemoteDns", "1.1.1.1"), ("extra", None)):
                with self.subTest(key=key):
                    bad = copy.deepcopy(good)
                    bad[key] = value
                    candidate.write_text(json.dumps(bad))
                    self.assertNotEqual(run(*args, check=False).returncode, 0)

    def test_manifest_and_snapshot_live(self):
        with tempfile.TemporaryDirectory() as d:
            bundle, prov = make_bundle(d)
            validate_bundle(bundle, prov)
            expected = effective_proxy_sites(self.policy)
            for name in ("UDAL-ROUTING.json", "UDAL-ROUTING-LIVE.json"):
                self.assertEqual(json.loads((bundle / name).read_text())["ProxySites"], expected)
            manifest = json.loads((bundle / "MANIFEST.json").read_text())
            self.assertEqual(manifest["routingPolicy"]["proxySites"], expected)
            self.assertEqual(manifest["validationContract"]["proxySitesActive"], 22)


if __name__ == "__main__":
    unittest.main()
