# Third-Party Notices

This repository does not bundle third-party source code or binary assets. It declares external Python dependencies and references GitHub Actions by version. Their notices remain the responsibility of the respective projects.

## Runtime and optional GA4 dependencies

| Package | Version | License | Source | Redistribution note |
|---|---:|---|---|---|
| requests | 2.34.2 | Apache-2.0 | https://pypi.org/project/requests/ | Permits use, modification and redistribution with Apache notice/terms. |
| certifi | 2026.10.23 | MPL-2.0 | https://pypi.org/project/certifi/ | No certifi source is bundled; MPL terms apply to the dependency distribution. |
| cffi | 2.1.1 | MIT | https://pypi.org/project/cffi/ | Permissive; retain applicable notice when redistributing the dependency. |
| charset-normalizer | 3.5.2 | MIT | https://pypi.org/project/charset-normalizer/ | Permissive. |
| cryptography | 50.0.2 | Apache-2.0 OR BSD-3-Clause | https://pypi.org/project/cryptography/ | Permissive alternatives; follow the package notice. |
| google-auth | 2.62.0 | Apache-2.0 | https://pypi.org/project/google-auth/ | Optional GA4 extra only. |
| google-auth-oauthlib | 1.5.0 | Apache-2.0 | https://pypi.org/project/google-auth-oauthlib/ | Optional GA4 extra only. |
| idna | 3.20 | BSD-3-Clause | https://pypi.org/project/idna/ | Permissive with notice/attribution condition. |
| oauthlib | 4.0.1 | BSD-3-Clause | https://pypi.org/project/oauthlib/ | Optional OAuth transitive dependency. |
| pyasn1 | 0.6.5 | BSD-2-Clause | https://pypi.org/project/pyasn1/ | Optional Google-auth transitive dependency. |
| pyasn1-modules | 0.4.2 | BSD-2-Clause | https://pypi.org/project/pyasn1-modules/ | Optional Google-auth transitive dependency. |
| pycparser | 3.12 | BSD-3-Clause | https://pypi.org/project/pycparser/ | Optional cffi transitive dependency. |
| requests-oauthlib | 2.0.0 | ISC | https://pypi.org/project/requests-oauthlib/ | Optional OAuth transitive dependency. |
| urllib3 | 2.8.0 | MIT | https://pypi.org/project/urllib3/ | Permissive. |

The versions above are the versions recorded in `requirements-ga4.lock`. The core package requires `requests>=2.31,<3`; the lock file is the reviewed optional integration set, not vendored source.

## Development and CI references

| Reference | Version | License/source handling |
|---|---:|---|
| ruff | `>=0.8,<1` | MIT; development-only tool, not bundled. |
| pip-audit | `>=2.7,<3` | Apache-2.0; development-only tool, not bundled. |
| `actions/checkout` | `v4` | External GitHub Action reference; no action source is copied into this repository. |
| `actions/setup-python` | `v5` | External GitHub Action reference; no action source is copied into this repository. |

The project MIT license does not relicense these dependencies. If a distribution later vendors dependencies or copies Action/source files into the repository, this notice must be updated and the original notices retained.

## Names and external endpoints

Google Analytics, Google Tag Manager, Meta, WordPress and GitHub are referenced as product/service names or public API endpoints only. No logos, screenshots, customer exports, credentials or proprietary SDK source are included. This project is not endorsed by those organizations.
