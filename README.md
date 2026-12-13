# Swatow Street Circuit (中国汕头城市街道赛) — F1 25 Custom Track & EGO Pipeline

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![CI](https://github.com/xsupercooler/f1-25-swatow-street-circuit/actions/workflows/ci.yml/badge.svg)](https://github.com/xsupercooler/f1-25-swatow-street-circuit/actions/workflows/ci.yml)
[![Game](https://img.shields.io/badge/Game-EA%20SPORTS%20F1%2025-e10600.svg)](https://f1.swofty.net)
[![Release](https://img.shields.io/badge/Release-v1.1.0%20Zero--Dep-2ea44f.svg)](https://github.com/xsupercooler/f1-25-swatow-street-circuit/releases)

![Swatow Street Circuit](docs/images/scene-1.jpg)

A full-scale **6.296 km, 29-corner** urban street circuit set in **Shantou (Swatow), Guangdong, China** for **EA SPORTS F1 25**, packaged as a **100% standalone, zero-dependency Swofty Addon** supporting both **Day** and **Night** races — together with the open-source Python build, lighting, PBR material, and cold-verification toolchain used to engineer it.

---

## Story / 初心

As a lifelong Formula 1 fan born and raised in **Chaoshan (潮汕)**, I have always wondered what it would feel like to watch F1 cars fly down the waterfront avenue and historic arcade streets of my hometown, Shantou. Hosting a real-life Grand Prix here may still be a dream, so I built **Swatow Street Circuit** in F1 25 to bring that dream to life — and open-sourced the full engineering pipeline and troubleshooting handbook so other F1 modding creators can build their own home-city street circuits faster. — **supercooler (`xsupercooler`)**

作为一名从小热爱 F1 的潮汕人，我心里一直藏着一个在潮汕街头举办 F1 大奖赛的梦想。现实或许遥远，于是在 *EA SPORTS F1 25* 里亲手把汕头的海滨长廊、小公园骑楼老城、中山纪念亭、金凤坛与博爱钻石天桥搬进了赛道，同时把整套 EGO 引擎夜景光照、PBR 材质、零依赖打包与避坑实战手册完整开源，希望能帮到更多想在 F1 25 中制作自定义城市赛道的创作者。—— **supercooler**

---

## 1.1.0 · From the waterfront to the old town

The new podium takes its shape from Chaoshan Yingge drumsticks. Look for the rebuilt Zhongshan Memorial Pavilion at night. On the main straight, the first DRS zone opens 50 m past the final corner’s exit marker in the 2025 season.

本版重做了英歌主题颁奖台和小公园中山纪念亭，调整了维修区限速与出站判定、AI 行车空间、两段 DRS 和夜间照明。昼夜各跑完五圈大奖赛，复核了排位与成绩页的车手肖像。

[Changes](CHANGELOG.md) · [Package checksum](release/verification-1.1.0.json) · [DRS and lighting postprocessor](scripts/pipeline/swatow_race_fixes.py)

## Showcase / 赛道预览

| Haibin Waterfront & Skyline | Historic District & Landmarks | Circuit Layout (6.296 km · 29 Corners) |
| :---: | :---: | :---: |
| ![Scene 2](docs/images/scene-2.jpg) | ![Scene 3](docs/images/scene-3.jpg) | ![Circuit Map](docs/images/circuit-map.png) |

---

## Key Features / 核心特性

- **6.296 km · 29 Corners · Day & Night Race Ready**: Full race weekend support across Practice, Qualifying, Time Trial, and Grand Prix (grid intros with verified driver portraits, pit stops, native `PitWallCharacter` pit-wall engineers, parc fermé, walk-out tunnel, and Swatow podium).
- **100% Standalone Zero-Dependency Swofty Addon (`requires: []`)**: Completely independent of legacy Portimão/MapEditor carrier packs (`mapeditor.traeger_3cd240fb`). The package uses 3,334 custom mipmaps. Swofty resolves shared assets such as the recovery cranes from the installed game.
- **Authentic Shantou / Chaoshan Landmarks**:
  - **Haibin Waterfront Promenade & Boai Diamond Footbridge (海滨长廊 & 博爱钻石天桥)**: Official 2K Monza turf (`core_grass_a_03_{dh,n,s}`), seamless racing-asphalt verges, and cool-white directional bridge lighting.
  - **Xiaogongyuan Historic District & Zhongshan Memorial Pavilion (小公园骑楼街区 & 中山纪念亭)**: 1930s Lingnan–Nanyang arcades with vintage Chaoshan neon/bulb shop signs (strictly off by day, lit at night), warm-gold octagonal eaves, and rich red lanterns.
  - **Jinfengtan — Golden Phoenix Altar (金凤坛)**: Sculpted granite arches, metallic gold spheres (`me_useCubemaps + SSRT`), and a lit 24m central high-mast tower.
  - **Custom Pit Complex & FIA Track Furniture**: 12 calibrated night garages, original 1024x1024 BC1 sRGB FIA braking boards (`50 / 100 / 150 / 200 / 250`), clean trackside Singapore lighting frames (protruding inner legs excised across LOD 0–2), and skyline aviation beacons.
- **Reusable Open-Source F1 25 EGO Engineering Toolkit**: Over 100 Python scripts under `scripts/` covering zero-dependency packaging, BC6H WLM HDR I/O, 3-layer Day/Night lighting calibration, PBR `_s.tif` roughness/metallic tuning, and automated cold-verification gates.

---

## Quick Install (Swofty Launcher) / 安装方法

No external dependencies or carrier packs are required.

1. Install [Swofty Launcher](https://f1.swofty.net) for **EA SPORTS F1 25**.
2. Download `swatow-street-circuit-v1.1.0.zip` from [GitHub Releases](https://github.com/xsupercooler/f1-25-swatow-street-circuit/releases) (or install directly from the Swofty Addon Browser once listed).
3. Drag and drop the `.zip` into Swofty Launcher's **Addons** page (or install via CLI):
   ```powershell
   swofty.exe addons install swatow-street-circuit-v1.1.0.zip
   swofty.exe addons verify track.shantou_n_dev
   swofty.exe apply
   ```
4. Launch F1 25 and select **China – Swatow** for a Day or Night race.

---

## Repository Structure / 目录结构

```text
.
├── README.md                                  # Project overview, install guide & showcase
├── LICENSE                                    # MIT License (OSI-approved)
├── CHANGELOG.md                               # Structured release history
├── CONTRIBUTING.md                            # Contribution & clean-room asset guidelines
├── SECURITY.md                                # Asset integrity & issue reporting policy
├── .github/
│   ├── workflows/ci.yml                       # Automated Python compile & JSON integrity CI
│   └── ISSUE_TEMPLATE/                        # Bug report & feature request templates
├── docs/
│   ├── F1_25_城市街道赛道开发与避坑实战指南.md    # Complete F1 25 EGO urban track engineering handbook
│   ├── images/                                # Showcase preview imagery & circuit map
│   ├── planning/                              # Circuit architecture, routing & carrier notes
│   └── reference/                             # Elevation & urban fixture references
├── track-definition/
│   ├── mapeditor/                             # MapEditor 0.6.0 centerline, corners & definitions
│   └── project/                               # Pit-lane layout & project metadata JSONs
├── scripts/
│   ├── build_standalone_zero_dep.py           # Zero-dependency standalone Swofty Addon builder
│   ├── build_release_addon.py                 # Standard Swofty Addon packager & orphan pruner
│   └── pipeline/                              # EGO lighting, PBR, BC6H, mesh & audit modules
└── release/
    └── verification-1.1.0.json             # v1.1.0 package checksum and test coverage
```

> Large compiled binaries (`release/*.zip`, `release/*.erp`, `assets/models/*.glb`) and local toolchains (`tools/`, `runtime/`, `.sp/`) are excluded via `.gitignore` to keep the Git repository lightweight and strictly free of proprietary game files.

---

## Reproducible Build & Engineering Guide / 二次开发与构建

If you want to customize the circuit or adapt the zero-dependency packaging pipeline to your own F1 25 custom track:

1. Read the full post-mortem & engineering handbook first:
   - [F1 25 城市街道赛道开发与避坑实战指南.md](docs/F1_25_城市街道赛道开发与避坑实战指南.md) — covers EGO Engine `_s.tif` PBR channel semantics (`R=Roughness`, `G=F0/Specular`, `B=Metallic`), 3-layer Day/Night lighting (`WLM` / `BL` / `SpotLights`), solving the driver-portrait black-silhouette RTT bug, and removing `mapeditor.traeger` dependencies cleanly.
2. Run the zero-dependency standalone builder & cold verifier (requires local F1 25 Steam install + MapEditor EGO toolkit):
   ```powershell
   python scripts/build_standalone_zero_dep.py
   ```
   The builder automatically checks `traeger_byte_hits == 0`, `broken_srvs == 0`, `fmt_mismatch_srvs == 0`, `empty_draws == 0`, and verifies all `751` official stock mipmaps against the local F1 25 installation.

---

## Credits & License

- **Creator & Maintainer**: **supercooler** ([`@xsupercooler`](https://github.com/xsupercooler))
- **Ecosystem**: Built for [Swofty Launcher](https://github.com/Swofty-Developments/SwoftyLauncher) and MapEditor 0.6.0.
- **License**: All original scripts, track definitions, and documentation in this repository are released under the [MIT License](LICENSE). EA SPORTS F1 25 is a trademark of Electronic Arts Inc.; no proprietary EA game archives are redistributed in this repository.
