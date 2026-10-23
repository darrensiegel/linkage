# Quality Score

## Current State

Phases 1–4 are implemented. Linux x86-64 under Docker emulation, Python 3.11.17/uv 0.13.1: locked setup, Ruff lint/format, ty, 200 offline tests, wheel/sdist builds, and clean-wheel checks pass. Coverage is 85%; the separate neural worker is outside that measurement. No percentage gate applies.

Three network-disabled integration cases pass. Phase 3 enrolled all 16 genuine FVC/NBIS slots and checked a 5×5 matrix against single-pair calls; a separate clean-wheel container scored the copied export without source/private/repository mounts. Review findings have regressions and are resolved.

NBIS previously passed Linux ARM64 feasibility. Current enrollment verification is Linux x86-64 CPU under emulation; native macOS, accelerators, and Colab remain unverified. The complete NBIS/FVC experiment and isolated copied-package linkage pass genuine checks; tiny counts support exploratory finger-level observations only. See [execution](exec-plans/current/phase4/execution.md).
