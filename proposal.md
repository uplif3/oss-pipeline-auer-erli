## **Building a Self-Hosted, Secure CI/CD Pipeline with Gitea, Woodpecker CI, and HashiCorp Vault**

**Group:** Jessica Erli, Richard Auer

---
## Overview

This project explores the design and implementation of a completely self-hosted, open-source CI/CD pipeline with a focus on secure secrets management. Rather than relying on cloud-based platforms such as GitHub Actions or GitLab SaaS, the entire toolchain — source code hosting, pipeline execution, and secrets management — runs locally via Docker Compose. The paper investigates how organizations can avoid vendor lock-in while maintaining security best practices in their delivery pipelines.

---

## Technologies

| Component | Technology | Role |
|-----------|-----------|------|
| Source Control | **Gitea** | Self-hosted Git platform, OAuth provider for CI |
| CI/CD Engine | **Woodpecker CI** | Lightweight pipeline runner, native Gitea integration |
| Secrets Management | **HashiCorp Vault** | Dynamic credential issuance, zero static secrets |
| Secret Scanning | **gitleaks** | Pattern-based scanning for accidentally committed secrets |
| AI Code Review | **Claude API** | LLM-based code review step integrated into the pipeline |

---

## Processes & Workflows

The core workflow under investigation is the full lifecycle of a code change — from commit to verified deployment — without any secret ever being stored in plaintext:

1. **Developer pushes code** to a Gitea repository
2. **Woodpecker CI** detects the push via webhook and schedules a pipeline run
3. **gitleaks** scans the commit for accidentally included secrets (API keys, passwords, tokens)
4. **Claude API** performs an AI-based code review of the diff, flagging quality issues and potential vulnerabilities
5. **Pipeline agent authenticates** against HashiCorp Vault using the AppRole method
6. **Vault issues dynamic credentials** (e.g., temporary database user) scoped to this pipeline run with a short TTL
7. **Pipeline executes** build, test, and deploy stages using the short-lived credentials
8. **Vault automatically revokes** the credentials after the TTL expires — no manual rotation needed

---

## Topics to Investigate

- **Secret Sprawl** — how credentials leak into repositories, environment variables, and logs in naive setups
- **Dynamic Secrets** — how Vault eliminates long-lived credentials and reduces the blast radius of a compromised pipeline
- **Zero-Trust in CI/CD** — least-privilege access per pipeline stage, short-lived tokens, audit logging
- **Pipeline as Code** — `.woodpecker.yml` as a declarative, version-controlled pipeline definition
- **Secret Scanning** — pattern/regex-based detection with gitleaks vs. LLM-based contextual analysis; limitations of each approach
- **AI in CI/CD** — integrating LLMs as pipeline steps for automated code review; benefits, costs, and latency trade-offs

---

## Practical Demo

The demo will consist of a running `docker-compose` stack showing:
1. A Gitea repository with a sample application
2. A Woodpecker pipeline triggered by a commit, fetching credentials from Vault at runtime
3. A side-by-side comparison: naive pipeline (plaintext secret in config) vs. Vault-integrated pipeline
4. The Vault UI demonstrating dynamic secret creation and automatic revocation
