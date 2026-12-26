---
title: "Repair ScreenScraper metadata import cycle"
status: in_progress
date: 2026-12-26
---

# Quick plan

1. Remove the runtime reverse dependency from ScreenScraper media extraction to
   metadata mapping, so either module can be collected first.
2. Move internal consumers to the responsible metadata-mapping interface while
   retaining media extraction as a focused module.
3. Run isolated collection and only the missing ScreenScraper and manifest
   backend checks, then record the real XML-producing result and commit.
