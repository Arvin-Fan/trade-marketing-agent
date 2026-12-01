# GitHub Release Checklist

## Repository metadata

- **Name:** `trade-marketing-agent`
- **Description:** Open-source B2B trade marketing toolkit for product-page auditing, SEO/GEO review, and read-only campaign preparation.
- **Suggested topics:** `trade-marketing`, `b2b`, `seo`, `geo`, `product-audit`, `digital-marketing`, `marketing-analytics`, `python`, `wordpress`, `ga4`, `meta-marketing-api`
- Do not use `ai-agent` as a capability claim until an LLM-backed workflow is included in the public package.

## First private push

1. Create the repository as **Private** and do not initialize it with a README, license, or `.gitignore`.
2. Configure local Git identity, create the first commit, add the remote, and push `main`.
3. Clone the remote into a fresh directory and repeat the README quick-start checks.
4. Wait for the CI workflow to finish successfully before creating a tag.
5. Create and push the annotated `v0.1.0` tag.

## Public release gate

Switching visibility to **Public** and publishing the GitHub Release require the maintainer's explicit confirmation. Before that confirmation, verify the remote file list, Actions result, README rendering, license, security policy, and absence of private data once more.
