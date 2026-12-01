# udal-routing
Versioned routing artifacts for Happ/Xray

## Owner-approved custom proxy domains

Edit only `customProxyDomains` in `config/routing-policy.json` through a reviewed
change. Entries are lowercase ASCII domain suffixes in Xray `domain:example.org`
format (including subdomains), max 256, no duplicates, wildcards, URLs or IPs.
For IDNs use lowercase ASCII A-labels. An empty array removes the overrides.
The existing 31/22/9 GEO category contract is unchanged. The effective
`ProxySites` is the original 22 geosite rules followed by the custom list in
both snapshot and live routing JSON; the manifest records that effective list.
The existing policy SHA-256 and fingerprint cover the custom list. A policy
change still blocks scheduled auto-publication and requires manual review.
Immutable baseline policy and baseline reproduction remain unchanged.

PR CI is read-only. For a candidate build use workflow_dispatch with
baseline_reproduction=false, dry_run=true, manifest_v2_determinism_test=false.
Do not publish or merge without owner approval and independent acceptance.
