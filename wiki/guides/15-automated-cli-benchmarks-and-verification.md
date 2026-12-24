# 15 · Automated CLI, Batch Benchmarks & Verification

[← 14 · Complete 27-Lens Visual Atlas](14-complete-27-lens-visual-atlas.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#15-automated-cli-benchmarks-and-verification)

**Full Title:** Headless KLens CLI Equivalents, Batch Corpus Benchmarks, SHA-256 Receipt Audits & Wiki Rebuild  
**Research Basis:** 1:1 Workbench ↔ CLI Parity · 975-Trace / 286-Philosophical / 4-Language Rosetta Benchmarks · `pytest`


## What This Guide Covers

Every interactive workflow in the Unified Research Workbench (`klens ui`) has a deterministic, headless CLI twin for shell scripting, CI verification, batch corpus benchmarking (975-trace, 286-trace philosophical, and 4-language Rosetta Stone suites), SHA-256 receipt verification, and monograph/video compilation. This guide collects every canonical terminal command in one place.

## 1. Launch Workbench & Direct Surface Open

```bash
# Unified Research Workbench (default http://127.0.0.1:8765)
klens ui

# Open a transcript directly on 3D Journey or 2D Folio (Dusk Folio theme)
klens ui samples/debate_bush_clinton_perot_1992_full.json
klens ui samples/scotus_trump_v_us_2024.json --surface folio --ui-theme dusk

# Headless REST / SSE / RFC-6455 WebSocket API server
klens serve --host 127.0.0.1 --port 8765 --corpus-dir samples
```

## 2. Single-Trace Analysis, Split CP & Exports (`klens run` / `klens plot`)

```bash
# Instant 6-agent reference debate sanity check
klens demo

# Full Split CP analysis with Conformal CSV, bundle, and read-only Z.npz sidecar
klens run samples/debate_bush_clinton_perot_1992_full.json \
  --encoder hybrid --backbone minilm --threshold-mode adaptive \
  --calibration-dir samples --conformal-csv \
  -o out/debate_1992.csv --bundle out/debate_1992.klens.json --z-sidecar out/debate_1992.Z.npz

# Export zero-CDN offline 3D Journey / 2D Folio HTML or any of the 27 Archival SVG/PNG/PDF plates
klens plot samples/debate_bush_clinton_perot_1992_full.json --html out/debate_1992_journey.html
klens plot samples/scotus_trump_v_us_2024.json --style triad --theme folio -o out/scotus_triad.svg
klens plot samples/real_llm_debate_bitcoin.json --style integrity --theme folio_dusk -o out/bitcoin_integrity.png
```

## 3. Comparative A/B, 4-Track Diarizer & Multi-Backbone Calibration

```bash
# Controlled K-Channels A/B comparison
klens compare samples/debate_bush_clinton_perot_1992.json samples/debate_kennedy_nixon_1960.json \
  --encoder hybrid --backbone minilm --json out/compare_1992_vs_1960.json

# 4-track book / screenplay diarizer
klens ingest my_novel.txt --backend rules --turns-per-round 12 --max-speakers 16 -o out/my_novel.json

# Multi-backbone corpus calibration + inline Plate C4 SVG
klens calibrate samples --backbones minilm bge-base --precision fp32 \
  -o out/cal_cross_backbone.json --plot out/cal_c4.svg
```

## 4. 14-Paper Replications, SHA-256 Receipt Audits & Monographs

```bash
# Run all 14 primary paper replications and emit .replication.json receipts
klens replicate all --mode fast --out-dir out/replications

# Replicate a single paper on its canonical dataset or a custom transcript
klens replicate 2610.28285 --mode fast --out-dir out/replications
klens replicate 2608.05956 --mode active_source --input samples/debate_bush_clinton_perot_1992.json

# Export verified 36-reference bibliography & compile Archival Monographs + 1080p MP4
klens references --format bibtex
klens monograph 2610.28285 --with-receipt --html out/monograph_2610_28285.html --video out/monograph_2610_28285.mp4
klens monograph origin --html out/origin.html --video out/origin.mp4
```

## 5. Automated Test Suites, Batch Benchmarks & Wiki Rebuild

```bash
# Verify all 14 paper replications, live Workbench API, 3D Journey & 2D Folio suites
pytest -v tests/test_references.py tests/test_api.py tests/test_journey_ui.py tests/test_folio_ui.py

# Full-corpus multi-backbone, philosophical, and 4-language Rosetta Stone benchmark runners
python scripts/run_full_corpus_benchmark.py
python scripts/run_philosophical_benchmark.py
python scripts/run_rosetta_and_calibration.py

# Re-render all 27 Archival plates, 3 monograph videos, and 13 live Chromium walkthroughs
HF_HUB_OFFLINE=1 .venv/bin/python scripts/generate_wiki_visuals.py
NO_PROXY=127.0.0.1,localhost no_proxy=127.0.0.1,localhost node scripts/record_wiki_walkthroughs.mjs
.venv/bin/python scripts/build_wiki.py
```

---

[← 14 · Complete 27-Lens Visual Atlas](14-complete-27-lens-visual-atlas.md) | [Wiki Home](../Home.md) | [Interactive HTML Reader](../index.html#15-automated-cli-benchmarks-and-verification)
