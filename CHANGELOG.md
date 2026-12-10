# Changelog

All notable changes to **Swatow Street Circuit (`f1-25-swatow-street-circuit`)** are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-10

### Added
- **Full 6.296 km, 29-corner urban street circuit** set in Shantou (Swatow), Guangdong, China for **EA SPORTS F1 25** (`track.shantou_n_dev`), supporting both **Day** and **Night** race weekends.
- **100% Standalone Zero-Dependency Swofty Addon (`requires: []`)**: eliminated all 867 legacy Portimão carrier (`mapeditor.traeger_3cd240fb`) texture references via `scripts/build_standalone_zero_dep.py`, mapping 1-to-1 to verified official F1 25 stock mipmaps and original inline textures (`broken_srvs=0`, `fmt_mismatch_srvs=0`, `empty_draws=0`).
- **Shantou / Chaoshan Landmarks**:
  - Haibin Waterfront Promenade & Boai Diamond Footbridge (2K Monza turf, cool-white directional bridge lighting).
  - Xiaogongyuan Historic District & Zhongshan Memorial Pavilion (vintage Chaoshan neon/bulb shop signs with strict Day-off / Night-on behavior, warm-gold octagonal eaves, traditional red lanterns).
  - Jinfengtan Golden Phoenix Altar (metallic gold spheres with cubemap/SSRT reflections, sculpted granite arches, lit 24m central high-mast).
  - Custom 12-garage Pit Complex with native `PitWallCharacter` engineers, calibrated night garage/podium/walk-out tunnel exposure, and skyline aviation beacons.
- **Original High-Contrast FIA Braking Boards**: 1024x1024 BC1 sRGB 3x2 flipbook atlas (`50 / 100 / 150 / 200 / 250 / 300`).
- **Full Engineering & Post-Mortem Handbook**: `docs/F1_25_城市街道赛道开发与避坑实战指南.md` covering EGO Engine `_s.tif` PBR channel mapping, 3-layer Day/Night lighting calibration, driver portrait RTT protection, and automated cold verification.

### Fixed
- Excised protruding inner support legs (`LEG_B`, `Z = +2.52m`) across all 3 LODs of `sin_light_rig_frame_a.idf` (`160` trackside lighting frames).
- Flush-mitered Turn 1 Haibin continuation barriers (`usr_t1_haibin_paired_barriers_phase2_r01.idf`) at both South and North corners to eliminate sponsor barrier clipping.
- Unified track shoulder verges outside white lines (`usr_codex_rc04b_paved_verge.material`) to official F1 25 racing asphalt (`core_track_surface_a_01_{dh,n,s}`).
- Upgraded all terrain and Haibin Promenade / Park lawns to official F1 25 2K Monza turf (`core_grass_a_03_{dh,n,s}`) calibrated for both Day and Night lighting.
