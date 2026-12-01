# Open-Source License and Intellectual-Property Audit

Audit date: 2026-12-01  
Repository: `Arvin-Fan/trade-marketing-agent`  
Reviewed commit: `5d2110ae91108c22969f7d5c2f05b931edcad45f`  
Reviewed tag: `v0.1.0`

## Executive conclusion

The repository contains 59 tracked project files, one Git commit, no previous history, no images, archives, logs, customer exports, credentials or copied Skill directories. Repository scans found no `ReachSky`, `reachsky_ads`, blue-worker Skill names, prompt-library markers or proprietary brand assets.

Based on repository evidence, the Python implementation, tests, synthetic fixtures and project documentation are original project files created for this repository (including AI-assisted/Codex-generated work), and are suitable for an MIT-licensed release **provided the maintainer confirms that they own or are authorized to publish the project-specific material**. A machine scan cannot prove human authorship or resolve an undocumented prior contribution.

The only remaining human confirmation is provenance/ownership of the project-specific code and the copyright-holder name in `LICENSE`. No third-party code or protected Skill content was found to require removal. Dependency and CI notices are recorded in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Evidence and method

- `git log --all` contains only the root commit listed above; there is no earlier project history to conceal an imported file.
- `git ls-files` contains exactly 59 files; no image, archive, report, log, credential or local-environment file is tracked.
- Text and path scans found no `ReachSky`, `reachsky_ads`, `reachsky.co`, private-key headers, API-key patterns, blue-worker Skill names, `codex-seo` or embedded prompt/workflow libraries.
- Gitleaks was run against the working tree and the remote clone; both reported no leaks.
- The remote tree was compared with the local `HEAD`; the file lists matched.
- This is an evidence review, not a legal opinion. Absence of a copyright header alone is not treated as proof of permission.

## File-by-file classification

Classification: **A** = project-owned/original or synthetic and publishable on the evidence reviewed; **B** = publishable with a retained third-party notice or attribution; **C** = requires maintainer/rights-holder confirmation; **D** = remove or replace before publication. “Codex-assisted” means generated or edited for this repository; it does not by itself prove ownership of any undisclosed upstream material.

| Path | Observed role/source evidence | Class |
|---|---|:---:|
| `.env.example` | Project-authored empty configuration template; contains placeholders only. | A |
| `.github/ISSUE_TEMPLATE/bug_report.md` | Project-authored issue template. | A |
| `.github/ISSUE_TEMPLATE/feature_request.md` | Project-authored issue template. | A |
| `.github/pull_request_template.md` | Project-authored contribution template. | A |
| `.github/workflows/ci.yml` | Project workflow; references external `actions/checkout@v4` and `actions/setup-python@v5`, not copied source. | B |
| `.gitignore` | Project-authored packaging/safety rules. | A |
| `CHANGELOG.md` | Project release history. | A |
| `CODE_OF_CONDUCT.md` | Short project-authored conduct rules; not copied from Contributor Covenant. | A |
| `CONTRIBUTING.md` | Project-authored contribution guidance. | A |
| `LICENSE` | MIT text; copyright-holder name is not specified. | C |
| `README.md` | Project-authored technical documentation and Mermaid diagram. | A |
| `README_CN.md` | Project-authored Chinese documentation. | A |
| `ROADMAP.md` | Project-authored roadmap. | A |
| `SECURITY.md` | Project-authored security policy. | A |
| `THIRD_PARTY_NOTICES.md` | This audit’s dependency and CI notices. | A |
| `OPEN_SOURCE_LICENSE_AUDIT.md` | This evidence-based provenance audit. | A |
| `docs/data-contract.md` | Project-authored generic data-boundary documentation. | A |
| `docs/demo-output.md` | Project-authored description of synthetic demo output. | A |
| `docs/github-release-checklist.md` | Project-authored release checklist. | A |
| `docs/release-notes-v0.1.0.md` | Project-authored release notes. | A |
| `examples/README.md` | Project-authored example instructions. | A |
| `examples/page.html` | Synthetic HTML fixture; `G-EXAMPLE` is not a real property. | A |
| `examples/products.json` | Synthetic product data using `example.com` URLs and fictional products. | A |
| `examples/run_product_audit.py` | Project-authored example runner. | A |
| `pyproject.toml` | Project package metadata and dependency declarations. | A/B |
| `requirements-ga4.lock` | Project-generated dependency lock; package licenses are listed in notices. | B |
| `requirements-ga4.txt` | Project dependency declaration. | A/B |
| `requirements.txt` | Project dependency declaration/comments. | A |
| `src/trade_marketing_agent/__init__.py` | Project package metadata. | A |
| `src/trade_marketing_agent/__main__.py` | Project CLI module. | A |
| `src/trade_marketing_agent/analysis.py` | Project/Codex-assisted deterministic product analysis. No upstream header or copied block detected. | A/C |
| `src/trade_marketing_agent/automation.py` | Project/Codex-assisted offline safety workflow. | A/C |
| `src/trade_marketing_agent/cli.py` | Project/Codex-assisted CLI. | A/C |
| `src/trade_marketing_agent/config.py` | Project configuration boundary. | A/C |
| `src/trade_marketing_agent/connectors.py` | Project connector stubs with live access disabled by default. | A/C |
| `src/trade_marketing_agent/dashboard.py` | Project/Codex-assisted local dashboard helpers. | A/C |
| `src/trade_marketing_agent/ga4_analysis.py` | Project/Codex-assisted GA4 analysis; uses public API concepts, no copied SDK source. | A/C |
| `src/trade_marketing_agent/ga4_auth.py` | Project/Codex-assisted OAuth validation; no credentials included. | A/C |
| `src/trade_marketing_agent/ga4_cli.py` | Project/Codex-assisted GA4 planning CLI. | A/C |
| `src/trade_marketing_agent/ga4_client.py` | Project/Codex-assisted read-only API client using `requests`; no Google SDK source copied. | A/C |
| `src/trade_marketing_agent/ga4_daily.py` | Project/Codex-assisted report planning. | A/C |
| `src/trade_marketing_agent/ga4_plan.py` | Project-authored public GA4 field/query plan. | A/C |
| `src/trade_marketing_agent/logging_setup.py` | Project logging allowlist. | A/C |
| `src/trade_marketing_agent/meta_client.py` | Project/Codex-assisted read-only Meta API client using HTTP requests; no Meta source copied. | A/C |
| `src/trade_marketing_agent/meta_draft.py` | Project-authored local, non-publishable draft model. | A/C |
| `src/trade_marketing_agent/models.py` | Project data models. | A/C |
| `src/trade_marketing_agent/planning.py` | Project marketing planning helpers. | A/C |
| `src/trade_marketing_agent/reporting.py` | Project report formatting. | A/C |
| `src/trade_marketing_agent/seo_audit.py` | Project/Codex-assisted deterministic HTML heuristics; no blue-worker Skill text or prompt library detected. | A/C |
| `src/trade_marketing_agent/tracking_audit.py` | Project/Codex-assisted HTML tracking inspection. | A/C |
| `src/trade_marketing_agent/wordpress.py` | Project/Codex-assisted public/read-only WordPress API handling; no ReachSky URLs or private implementation detected. | A/C |
| `tests/test_automation.py` | Project-authored tests. | A |
| `tests/test_cli.py` | Project-authored tests. | A |
| `tests/test_dashboard.py` | Project-authored tests. | A |
| `tests/test_foundation.py` | Project-authored tests with synthetic metrics/dates. | A |
| `tests/test_ga4_analysis.py` | Project-authored tests with synthetic GA4-like records. | A |
| `tests/test_ga4_daily.py` | Project-authored tests with synthetic records. | A |
| `tests/test_meta.py` | Project-authored tests; no real account/token. | A |
| `tests/test_seo_audit.py` | Project-authored tests with inline synthetic HTML. | A |
| `tests/test_smoke.py` | Project-authored tests. | A |
| `tests/test_tracking_audit.py` | Project-authored tests with placeholder Google IDs. | A |

## Blue-worker Skills, prompts and workflows

No Skill file, prompt pack, workflow definition, `codex-seo` content, SEO/GEO Skill path, or copied third-party implementation was found in the tracked files or the one-commit Git history. The code contains generic SEO/GEO rule names and public API concepts, but no distinctive Skill text or protected prompt corpus. Using an assistant or Skill as a development tool is different from redistributing its files or protected content; this repository contains the former, not the latter, based on the evidence available.

If any private Skill text was pasted into an untracked local file after this audit, it is outside the reviewed repository and must not be added.

## ReachSky and enterprise-IP review

No ReachSky source identifier, internal URL, product/customer export, commercial strategy document, brand image, private workflow, or enterprise-only credential was found. The implementation is generic and uses synthetic examples. Public concepts such as WordPress, GA4, Meta, SEO and B2B marketing are not by themselves enterprise IP.

The audit cannot establish what was used during earlier development outside Git. The maintainer must confirm that no untracked enterprise source, client data, private screenshots or internal documents were used as undisclosed source material.

## Items requiring human confirmation

1. Confirm that Arvin-Fan or the named copyright holder owns/controls the project-specific code, tests, docs and synthetic fixtures, including AI-assisted/Codex-generated output.
2. Replace the blank copyright holder in `LICENSE` with the intended holder if desired (for example, the maintainer’s legal name or organization). Do not claim ownership of third-party dependency code.
3. Confirm that no private ReachSky or client material was used as an undisclosed source outside this repository.
4. Confirm authorization for any future product images, screenshots, customer exports or Skill/prompt additions before committing them.

## Remediation completed

- Added `THIRD_PARTY_NOTICES.md` with runtime, optional, development and CI references.
- Added this file-by-file audit.
- Kept third-party dependencies external rather than vendoring their source.
- Kept examples synthetic and removed enterprise identifiers/assets from the reviewed tree.
- Re-ran repository file, history, path, and secret scans.

## Release gate

There is no repository evidence requiring removal before publication. The repository is suitable for formal open-source release after the four maintainer confirmations above. If any confirmation is negative, the affected file must be removed or replaced and the release retested before changing visibility to Public.
