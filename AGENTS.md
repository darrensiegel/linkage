# Repository Guide

Build the local `fplink` research CLI specified in [linkage.md](linkage.md).
Phases 1–6 implement shared NBIS/DeepPrint experiments on FVC and approved local SD302, standalone linkage, private evaluation, reports and paired comparison. Linux container checks pass; native macOS remains untested. See README.md and the Phase 6 execution record.

- Read [architecture](ARCHITECTURE.md), [stack](docs/STACK.md), and [tooling](docs/TOOLING.md) before implementing.
- Follow [testing](docs/TESTING.md), [security](docs/SECURITY.md), and [review](docs/CODEREVIEW.md).
- Track work under [plans](docs/PLANS.md); keep docs concise and update them when behavior changes.
- Keep calibration/test people disjoint; linkage accepts templates only. Never fabricate embeddings, upstream facts, or results.
- Preserve source datasets. Keep biometric assets and runs outside version control.
- Implement NBIS/FVC first; isolate DeepPrint dependencies. The final experiment runs in Colab (roadmap Phase 8); no website, training, or reconstruction.
