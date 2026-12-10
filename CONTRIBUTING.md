# Contributing to Swatow Street Circuit

Thank you for your interest in contributing to **Swatow Street Circuit** and the F1 25 / Swofty custom street circuit pipeline!

## Ways to Contribute

- **Bug Reports**: Found a visual glitch, barrier gap, lighting issue, or AI line quirk on Day or Night races? Open an issue using the Bug Report template with a screenshot and corner/sector info.
- **Pipeline & Tooling Improvements**: Improvements to `scripts/build_standalone_zero_dep.py`, `scripts/build_release_addon.py`, cold-verification checks, or `scripts/pipeline/` utilities are very welcome.
- **Building Your Own City Track**: Feel free to fork this repo and reuse our EGO Engine lighting, PBR material, and zero-dependency packaging scripts under the MIT License! Check `docs/F1_25_城市街道赛道开发与避坑实战指南.md` first to avoid common F1 25 pitfalls.

## Asset & Licensing Policy

- **No Proprietary Game Files**: Never commit EA SPORTS F1 25 game archives (`.erp`), stock `.mipmaps`, executables, or third-party paid assets to this repository.
- **Zero-Dependency Packaging**: Any changes to `scripts/build_standalone_zero_dep.py` must keep `traeger_byte_hits_remaining == 0`, `broken_srvs == 0`, `fmt_mismatch_srvs == 0`, and `empty_draws == 0`.
- **Clean Commits & CI**: Ensure all Python scripts compile cleanly (`python -m py_compile ...`) and JSON files remain valid before opening a Pull Request. GitHub Actions CI checks these automatically.
