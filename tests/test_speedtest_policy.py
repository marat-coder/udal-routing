import json
import tempfile
import unittest
from pathlib import Path

from common import POLICY, PY, REPO, ROOT, SCRIPTS, build_routing, load_script, run


BASELINE = ROOT / "config/baseline-routing-policy-2026.09.25.3.json"
PREPARE = load_script("prepare_speedtest_policy", "prepare-geosite.py")
OOKLA = "geosite:ookla-speedtest"


class SpeedtestPolicyTests(unittest.TestCase):
    def test_exact_policy_delta_and_legacy_compatibility(self):
        baseline = json.loads(BASELINE.read_text())
        candidate = json.loads(POLICY.read_text())
        self.assertEqual(candidate, dict(
            baseline,
            proxySites=baseline["proxySites"] + [OOKLA],
            geositeTopLevel=baseline["geositeTopLevel"] + ["ookla-speedtest"],
        ))
        self.assertEqual(len(PREPARE.load_policy(BASELINE)), 31)
        self.assertEqual(len(PREPARE.load_policy(POLICY)), 32)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "policy.json"
            for bad in (
                dict(candidate, remoteDns="1.1.1.1"),
                dict(candidate, proxySites=candidate["proxySites"][:-1] + ["geosite:category-speedtest"],
                     geositeTopLevel=candidate["geositeTopLevel"][:-1] + ["category-speedtest"]),
                dict(candidate, proxySites=list(reversed(candidate["proxySites"]))),
            ):
                path.write_text(json.dumps(bad))
                with self.assertRaises(SystemExit):
                    PREPARE.load_policy(path)

    def test_snapshot_and_live_preserve_unrelated_routing(self):
        original = json.loads(BASELINE.read_text())
        baseline = build_routing.desired(original, REPO, "2026.09.25.3", 1790327432, "snapshot")
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            template = work / "baseline.json"
            template.write_text(json.dumps(baseline, indent=2))
            for mode in ("snapshot", "live"):
                with self.subTest(mode=mode):
                    out = work / f"{mode}.json"
                    run(PY, str(SCRIPTS / "build-routing.py"),
                        "--template", str(template), "--policy", str(POLICY),
                        "--repo", REPO, "--tag", "2099.01.01.1",
                        "--url-mode", mode, "--last-updated", "1790327433",
                        "--output", str(out))
                    cmd = (PY, str(SCRIPTS / "validate-routing-diff.py"),
                           "--baseline", str(template), "--candidate", str(out))
                    self.assertIn("ROUTING_SEMANTIC_DIFF=PASS", run(*cmd).stdout)
                    result = json.loads(out.read_text())
                    for bad in (
                        dict(result, RemoteDns="1.1.1.1"),
                        dict(result, UnexpectedNullField=None),
                        dict(result, ProxySites=result["ProxySites"] + ["full:example.invalid"]),
                        dict(result, ProxySites=[OOKLA] + baseline["ProxySites"]),
                    ):
                        out.write_text(json.dumps(bad))
                        self.assertNotEqual(run(*cmd, check=False).returncode, 0)
