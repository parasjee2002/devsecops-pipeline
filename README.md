# Secure CI/CD Pipeline (DevSecOps) — Flask API

A GitHub Actions pipeline that automatically checks every commit for **secrets, insecure code, vulnerable dependencies, insecure infrastructure config, container vulnerabilities and runtime web issues** — then builds, **signs** and publishes the container image with an **SBOM**, only if every gate passes.

The app is a tiny Flask API; the pipeline around it is the project.

## Pipeline

```mermaid
flowchart LR
    A[Push / PR] --> B1[Unit tests]
    A --> B2[Secrets scan<br/>Gitleaks]
    A --> B3[SAST<br/>Semgrep + Bandit]
    A --> B4[SCA<br/>pip-audit]
    A --> B5[IaC scan<br/>Checkov]
    B1 & B2 & B3 & B4 & B5 --> C[Build image]
    C --> D1[Container scan + SBOM<br/>Trivy]
    C --> D2[DAST<br/>OWASP ZAP]
    D1 & D2 --> E[Push to GHCR<br/>Sign + attest SBOM<br/>Cosign]
```

| Stage | Tool | Catches | Fails the build on |
|---|---|---|---|
| Secrets | Gitleaks (full git history) | API keys, tokens, passwords in code | any finding |
| SAST | Semgrep (OWASP Top 10, Flask rules) + Bandit | SQL injection, command injection, insecure deserialisation | any Semgrep finding; Bandit medium+ |
| SCA | pip-audit | Known CVEs in Python dependencies | any known vulnerability |
| IaC | Checkov | Dockerfile / Kubernetes / workflow misconfigurations (root user, no limits, no NetworkPolicy) | any failed check |
| Container | Trivy | OS and library CVEs in the final image | HIGH/CRITICAL with a fix available |
| SBOM | Trivy (CycloneDX) | Software inventory for supply-chain tracking | — (artifact) |
| DAST | OWASP ZAP baseline | Missing security headers, runtime issues on the running container | rules marked FAIL in `.zap/rules.tsv` |
| Supply chain | Cosign (keyless) | Unsigned / tampered images | — (signs + attaches SBOM attestation) |

Also included: **pre-commit hooks** (secrets + Bandit before code leaves your laptop), **Dependabot** (automatic dependency/base-image/action update PRs), **least-privilege workflow permissions**, and a **hardened Kubernetes manifest** (non-root, read-only filesystem, dropped capabilities, resource limits, NetworkPolicy).

Rough mapping to standards: OWASP Top 10 (A03 Injection, A06 Vulnerable Components, A05 Misconfiguration, A08 Integrity Failures), NIST SSDF (PW.7 code review/analysis, PW.8 testing, PS.2 release integrity), SLSA-style provenance via signing.

## Run locally

```bash
make install     # venv + dependencies + scanners
make test        # unit tests
make scan        # Bandit + pip-audit + Checkov
make run         # app on http://127.0.0.1:5000
pip install pre-commit && pre-commit install   # enable pre-commit hooks
```

## Demo: watch the pipeline catch problems

```bash
bash scripts/inject-vulns.sh      # creates a branch with insecure code, an old dependency and a root container
git push -u origin demo/vulnerable-change
```

Open a pull request: Gitleaks (hardcoded key), Semgrep/Bandit (SQL injection, `shell=True`, `pickle`), pip-audit (old `requests`) and Checkov (`USER root`) all fail and the image is never built. Revert the commit and the pipeline goes green.

## Setup on GitHub

1. Create a **public** repository (needed for free Security-tab SARIF upload) and push this code to `main`.
2. Settings → Actions → General → allow GitHub Actions.
3. Settings → Branches → protect `main`: require a PR and require the pipeline checks to pass.
4. Replace `YOUR_GITHUB_USER` and the image tag in `k8s/deployment.yaml` with your user and a commit SHA.
5. If the repo is owned by an organisation, `gitleaks-action` needs a (free) licence key in the `GITLEAKS_LICENSE` secret.

## Verify a published image

```bash
cosign verify ghcr.io/<user>/<repo>@<digest> \
  --certificate-identity-regexp 'https://github.com/<user>/<repo>/.*' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

## Ideas to extend

- Pin every GitHub Action and the Trivy/ZAP images by SHA/digest.
- Weekly scheduled full ZAP scan (`zap-full-scan.py`) for active attacks.
- Terraform for Azure/GCP + Checkov policy-as-code, then deploy to AKS/GKE with Kyverno admission policies.
- Add a DefectDojo instance to collect and de-duplicate findings.

## Demo

**Trivy caught a vulnerable package in the base image, and I fixed it by patching the OS layer.**

![Trivy failure](docs/01-trivy-fail.png)

**All pipeline stages passing:**

![Green pipeline](docs/02-pipeline-green.png)

**Insecure pull request blocked by the pipeline (hardcoded secret, SQL injection, vulnerable dependency, root container):**

![PR red checks](docs/03-pr-red-checks.png)

**After the fix, all checks pass:**

![PR green checks](docs/04-pr-green-checks.png)


## Demo

**Trivy caught a vulnerable package in the base image, and I fixed it by patching the OS layer.**

![Trivy failure](docs/01-trivy-fail.png)

**All pipeline stages passing:**

![Green pipeline](docs/02-trivy-fail.png)

**Insecure pull request blocked by the pipeline (hardcoded secret, SQL injection, vulnerable dependency, root container):**

![PR red checks](docs/03-trivy-fail.png)

**After the fix, all checks pass:**

![PR green checks](docs/04-pr-green-checks.png)

