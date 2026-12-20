# Security Domains — map

One door: pick the domain, then open its playbook. `core` means a playbook is
available now; `planned` means the map is ready but the deep playbook is not
written yet.

| # | Domain | Scope | Status |
|---|---|---|---|
| 1 | Web & API | HTTP apps, APIs, auth flows, injection, upload, SSRF, JWT, business logic | core (CTF web) |
| 2 | Network & Infrastructure | recon, services, network protocols, segmentation, firewalls, wireless | planned |
| 3 | Active Directory & Identity | AD, Kerberos, ACLs, ADCS, Entra ID, Okta, IAM | planned |
| 4 | Cloud & Containers | AWS/Azure/GCP, Kubernetes, Docker, IAM, storage, serverless | planned |
| 5 | Endpoint & Malware Analysis | Windows/Linux artifacts, PE/.NET, scripts, C2, YARA | planned |
| 6 | DFIR & Threat Hunting | disk, memory, logs, timelines, incident response, hunting | planned |
| 7 | Red Team & Adversary Simulation | engagement planning, C2, phishing simulation, evasion, reporting | planned |
| 8 | Bug Bounty | scoping, recon, web/API hunting, validation, evidence, reporting | planned |
| 9 | AppSec & DevSecOps | secure code, SAST/DAST, CI/CD, supply chain, threat modeling | planned |
| 10 | AI/LLM Security | prompt injection, model attacks, adversarial ML, guardrails | planned |
| 11 | OT/ICS & IoT | SCADA, Modbus, PLC, Purdue model, IoT, firmware | planned |
| 12 | GRC Risk & Compliance | ISO 27001, NIST, PCI DSS, HIPAA, GDPR, risk treatment | planned |
| 13 | Cryptography & PKI | primitives, TLS, certificates, key management, post-quantum | planned |
| 14 | Mobile Security | Android/iOS static and dynamic analysis, traffic, storage | core (CTF mobile) |

## How to use

1. Pick the closest domain. If two fit, pick the one that owns the *hard part*.
2. Read only that domain's playbook; pivot only when the challenge changes shape.
3. If no domain fits, use [[references/weird-case|references/weird-case.md]].
4. If the case is still novel, search the private reference and then save a
   lesson automatically — `ctf.py learn` (no approval needed).

## Planned deep dives

Phase 2 deepens CTF. Phase 3 writes the 14 domain playbooks in the order above,
starting with Web & API, AD/Identity, Cloud/Containers, DFIR, Bug Bounty, and
AI/LLM. The map is intentionally stable so coverage can grow without renaming
the menu.
