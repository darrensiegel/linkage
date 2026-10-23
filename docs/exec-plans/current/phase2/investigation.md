# Resource Investigation

## FVC2002 DB1_B

[Publisher metadata](http://bias.csr.unibo.it/fvc2002/databases.asp) and [archive](http://bias.csr.unibo.it/fvc2002/Downloads/DB1_B.zip) were inspected and retrieved. DB1_B contains fingers 101–110, eight impressions each: 80 grayscale TIFFs, 388×374 pixels, 500 DPI. Fingers are not person identities. HTTP is recorded because publisher HTTPS has a hostname mismatch; TLS verification is never disabled. No alternate mirror/partition was substituted.

## NBIS

The [official NIST archive](https://nigos.nist.gov/nist/nbis/nbis_v5_0_0.zip) contains `Rel_5.0.0/INSTALL_LINUX_MACOSX.txt`. Verified route: create the prefix; `sh setup.sh PREFIX --without-X11 --without-OPENJP2`; `make config`; `make it`; `make install LIBNBIS=no`. Preserve archive executable bits. Modern GCC requires recorded `-fcommon` in the copied source's `rules.mak.src`; external sources remain unchanged.

Pillow decodes TIFF to grayscale raw pixels. `cjpegl jpl sample.raw -raw_in 388,374,8,500` produces lossless JPEG; `mindtct sample.jpl template` writes `.xyt`; `bozorth3 first.xyt second.xyt` scores it. Keep NBIS defaults consistently; no `-m1`. Both Linux ARM64 and x86-64 builds processed 101_1/101_2: 33/24 minutiae, similarity 60.

## DeepPrint

Inspected [source revision](https://github.com/tim-rohwedder/fixed-length-fingerprint-extractors/tree/7accfca1f33b9b42bfd220e43cd5bc13b4a7fa13) and the author's linked [pretrained checkpoint](https://drive.google.com/file/d/1R9v73hFBuy0iihz7v8eDlBcGrMDmQ9TH/view). Exact source-file and checkpoint hashes are retained in `src/fplink/resource_definitions.json`; they are locally observed provenance, not publisher-signed hashes. Keep upstream notices with imports. Drive may return quota/login pages: import the genuine `best_model.pyt` manually when necessary.

Verified CPU loading: restricted `torch.load(weights_only=True)` and strict `DeepPrint_TexMinu(8000,256,256)` state loading. Follow upstream FVC geometry and `pad_and_resize_to_deepprint_input_size(..., fill=1.0)` to 299×299; no training augmentation. Texture/minutiae branches each have 256 normalized float32 components. Upstream combines them by concatenation without renormalization, then dot product: combined dimension 512, norm √2. The worker preserves this scoring convention.

Hash-locked worker dependencies: Python 3.11, torch 2.14.1+cpu, torchvision 0.29.1+cpu, NumPy 2.4.6, Pillow 12.3.0, and resolved transitives. Linux x86-64 CPU passed genuine checkpoint inference; ARM64 neural bootstrap, native macOS, and accelerators remain unsupported/unverified in this phase. Source/checkpoint overrides must match the inspected release; no arbitrary pickle loading.

## Limits and handoff

Real outputs, sample hashes, commands, environments, timing, and exact scores are in local resource catalogs and feasibility artifacts; see [execution](execution.md). These two-image checks establish feasibility, not identification accuracy, thresholds, or NIST behavior. Public FVC geometry is a different distribution from the model's training data. Canonical manifests, protocols, production adapters, and Colab remain later work.
