---
title: "Use learned query variants for new open QUICK scans"
status: complete
date: 2026-12-25
---

# Quick plan

1. Restrict learned provider query variants to newly discovered, still-open QUICK scans and preserve the existing UNMATCHED behaviour.
2. Ensure a repeated local suffix can support a query transformation but cannot be used as the title-identity anchor for a ranked suggestion.
3. Update the scan-learning architecture documentation, run only targeted static checks, inspect the intended diff, and commit the focused repair.

No tests are added or run before Live-UAT. Browser verification remains with Root under the project-specific UAT rule.
