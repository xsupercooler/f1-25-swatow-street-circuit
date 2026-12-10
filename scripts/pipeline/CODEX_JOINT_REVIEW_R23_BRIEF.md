# Joint Engineering Review & Co-Design Brief: Swatow Street Circuit (`shantou_n_dev`) -> `0.6.0-rc06-r23`

> **Purpose**: User explicitly asked Antigravity & Codex (thread `codex://threads/01a23f19-ecad-7fd2-bbe4-9b18550f7ec8`) to collaborate deeply, inspect actual F1 25 official track resources (`singapore`, `jeddah`, `baku`, `bahrain`, `monaco`) and `shantou_n_dev.erp`, and nail ALL 7 issues cleanly in ONE rock-solid pass (**一步到位**) instead of trial-and-error iterations.

---

## 1. Current Live Build State (`0.6.0-rc06-r22-20261208`)
- **Canonical Work ERP**: `D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\shantou_n_dev.erp` (`800.12 MiB`, `30,072` resources, SHA-256 `f01270b9e834fec78342383de4fcd3a5565df7583df2263e95a0fe62e2c458eb`).
- **Installed Carrier ZIP**: `D:\Codex\RacingGame\F125_Shantou\assets\main2-production-20261201\playtest-rc06-20261207\shantou_n_dev_city_0.6.0-rc06-r22-20261208.zip` (deployed via isolated Swofty profile `D:\Codex\RacingGame\.sp\joint-fixtag-20261206`).
- **Latest Build Scripts**:
  - `D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207\rc06_r20_step18_clean_pit_crowds_and_true_ea_night.py`
  - `D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207\rc06_r21_step19_true_radiance_night_clean_walls_and_crowds.py`
  - `D:\Codex\RacingGame\maintenance\shantou-rc06-ea-polish-20261207\rc06_r22_step20_ea_night_quality_windows_asphalt_pitwall.py`
- **Python & Werkzeuge**: `C:\Users\RS\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`, `D:\Codex\RacingGame\F125_Shantou\toolchain\Mapeditor-0.6.0\Mapeditor\werkzeugkasten`, `D:\Codex\RacingGame\F125_Shantou\n-test\python-deps`.
- **Official F1 25 Tracks Root**: `D:\SteamLibrary\steamapps\common\F1 25\2025_asset_groups\environment_package\tracks\{singapore,jeddah,las_vegas,bahrain,baku,monaco}\`.

### What Already Works Well (MUST PRESERVE 100%):
1. All 4 user 2K UI images (`D:\tmp`) installed cleanly (`fmt=70`).
2. Full Day / Sunset / Night / Rain TOD unlocked (`allow_night_start = true`).
3. `0` trees, `0` floodlight poles, and `0` spectators on main track, pit lane, or Turn 1 blue runoff (`ExactPavementOracle`).
4. Native `baku.crowdplacement` standing/cheering animations (`4,204` trackside standing fans) + `1,060` Main Grandstand seated fans aligned flush to `usr_rc03_s04_haibin_gs.idf` benches.
5. Continuous red-white Pit Entry Divider Wall (`usr_rc22_pit_entry_wall`, `77.2m`, `0.0m` gaps) + solid `'SCON'` collision added into `TRN~` (`physics_terrain`).
6. Night Race static road & building illumination pipeline works via `eaid://ego_package/baked_maps_radiance` (`4096x4096x4` `BC6H_UF16`) + `lightmap_locations_radiance` + Bahrain Night IBL (`key0`, `key10`) + `WorldLightMap` (`BC6H_UF16`) + zero blinding static `SpotLight` hotspots.
7. Singapore/Monaco master asphalt (`core_track_surface_a_01_{dh,n,s}.tif` + `core_track_detail_a_01_{bm,s}.tif`) transplanted to `por_track_pit_01` / `por_gridbox_a_01` / `por_offtrack_e`.

---

## 2. User's Reference Video & Visual Standard
- **Reference Video**: `https://www.douyin.com/jingxuan/search/F1%202025%20%E6%B8%B8%E6%88%8F%20%E6%96%B0%E5%8A%A0%E5%9D%A1?aid=1fe99275-95ce-4d4a-8ea3-b794c8aef07f&modal_id=7581525880107748660&type=general`
- **User's Exact Night-Race Criteria**:
  - Track illumination abundant and soft; catchfence-mounted dedicated F1 lighting dense like Singapore GP.
  - Distant buildings do NOT self-illuminate — faint silhouette with internal lit windows and tasteful architectural light accents.
  - Trackside buildings receive natural physical diffuse light from street lighting with smooth bright-to-dark gradient (not flat/harsh self-emission).

---

## 3. The 7 New Playtest Issues to Solve Together (一步到位!)

### Issue 1: Floating Rectangular Rooftop LED Strips in Mid-Air ("很多屋顶出现矩形悬浮于空中的灯带，莫名其妙")
- **Root cause confirmed**: In `r22` (`usr_rc22_landmark_fixtures`), we generated world-axis AABB rectangles (`x0..x1, z0..z1, y_top`) for `usr_rc18_jingang4_hq`, `usr_codex_jinfeng148`, and `usr_rc16_tuodao_theatre_r06`. Because those are rotated / L-shaped / multi-tower meshes, their world AABB rectangles float in open air over lower podiums!
- **Requested verification**: Confirm removal of all AABB roof loops, and if any skyline trim is kept, whether it should ONLY hug verified actual roof perimeter vertices or be removed completely in favor of clean window glow + landmark uplights.

### Issue 2: Ground Road Lane Lines Became Too Faint / Nearly Invisible ("地面现在行车线这些变得很淡都几乎看不见")
- **What happened**: In `r21` (`object_alpha.nefx2`), `usr_rc03_s06_road_markings_01.material` showed a dark rectangular ribbon border around white/yellow lane lines because `alpha==0` pixels had RGB `(2, 1.5, 1.3)` + `me_energyConservingTransparency = 1`. In `r22`, we switched it to `object_mask.nefx2` (cloned from `pit_perch_myteam_a_07.material`, `me_alphaThreshold = 0.45`) and sharpened `usr_rc03_s06_road_markings_01_da.tif`. Now the user reports lane lines are **way too faint / nearly invisible**!
- **Questions for Codex to investigate in ERP**:
  1. Why did `usr_rc03_s06_road_markings_01` become faint? Inspect `usr_rc03_s06_road_markings_01.material`, `usr_rc03_s06_road_markings_01_da.tif` (actual painted pixels & alpha width!), AND `usr_rc03_s06_road_markings.idf` (`Y = 0.027m` vs terrain height `Y` — could `pit_perch_myteam_a_07.material`'s `object_mask.nefx2` OR `me_alphaThreshold=0.45` OR `me_diffuseTint` OR z-fighting/mipmap alpha erosion be killing thin lines?!).
  2. Compare against **official EA `singapore` / `monaco` / `baku` road line & road decal shaders** (`ts_painted_line.nefx2`, `decal_albedo_normal_surface.nefx2`, `object_alpha.nefx2` with `me_energyConservingTransparency = 0` & clean RGB, or `object_mask.nefx2` with low threshold + crisp high-contrast white/yellow paint!). What is the **100% verified EA-standard way** to make lane lines crisp, bright, high-contrast in BOTH Day and Night with ZERO dark border seam?

### Issue 3: Buildings Only Show Window Reflections — NO Visible Lit Interior Windows at Night! ("楼宇只看到窗户反光，看不到有室内亮灯的场景")
- **What happened**: In `r22`, we upgraded `359` true PBR window-glass building materials to `lightmap_object_opaque_windows.nefx2` (template: `jed_building_hotel_b_01.material`) with `16` generated `256x256` BC1 `*_lm.tif` maps and `me_selfIlluminationLevel = 680..880`. Yet in-game at Night, the user reports **only window reflections — NO visible lit interior windows!**
- **CRITICAL ENGINE QUESTIONS FOR CODEX TO SOLVE BY INSPECTING `singapore`, `jeddah`, `las_vegas`, `abu_dhabi`**:
  1. How does `lightmap_object_opaque_windows.nefx2` ACTUALLY work in F1 25?!
     - Does `me_selfIlluminationLevel = 680` get multiplied by something tiny (notice Singapore uses `1000..5000`, AND `sin_building_ferriswheel` uses `lights_animated.nefx2` at `5000..15000`, AND `jed_building_compound_f_01_window.material` uses `bulb_emissive.nefx2`!!)?
     - Does `lightmap_object_opaque_windows.nefx2` sample `me_lightMap` using **UV1** (which Shantou meshes don't have — or does `sin_building_cluster_a` actually have a 2nd UV or packed UV inside `vb`? Check `sin_building_cluster_a.idf` vertex buffer raw bytes vs `usr_rc18_jingang4_hq.idf`!)?
     - Or does `lightmap_object_opaque_windows.nefx2` gate emission by **`me_surfaceMap` / `me_diffuseMap` alpha** or **`me_glowLevel`** or **track `tod` / `WorldLightMap` / `baked_maps_radiance`**?
     - What is the **100% PROVEN shader + parameter combo** in F1 25 that makes building windows **visibly glow warmly at Night** while staying **completely clean/natural glass in Daytime** (zero yellow blocks in Daytime!)?

### Issue 4: Red Lanterns Look Pale Pinkish-White Instead of Rich Saturated Glowing Red ("灯笼显得红色很淡白，需要有饱满的灯笼亮灯的红色")
- **What happened**: `usr_rc22_landmark_fixtures_01.material` used `bulb_area.nefx2` with `me_colour = (1.0, 0.09, 0.03)` and `me_outputLevel = 5200.0`. Under F1 25's ACES filmic tonemapper, `5200` nits with `G=0.09` pushes the green channel above `1.0` and desaturates red toward pale pink/white!
- **Questions for Codex**: Inspect official EA red glowing materials in `singapore` / `las_vegas` / `jeddah` (`bulb.nefx2`, `bulb_area.nefx2`, `object_opaque.nefx2` with `me_glowLevel` + `me_glowColour` + red diffuse texture!) — what exact shader, `me_colour`, and `me_outputLevel` / `me_glowLevel` produces a **deep, rich, saturated glowing Chinese red lantern** both at Night and in Daytime?

### Issue 5: Trackside Dedicated F1 Floodlight Poles Still Look Sparse Compared to Singapore ("街道旁边的赛道专用照明灯怎么那么稀疏，参考新加坡的")
- **What happened**: In `r22`, we placed `sin_street_lamp_a/d` (slender single-head streetlamp poles!) with `>= 12.5m` check against existing ordinary streetlamps, resulting in sparse thin poles. Meanwhile, official `singapore-floodlights.layer` (`936` instances!) uses:
  - `sin_light_a.idf` (328), `sin_light_rig_frame_a.idf` (154 — overhead catchfence F1 lighting truss rigs!), `sin_light_b.idf` (146), `sin_street_lamp_a.idf` (126), `lightball_01_a.idf` (99)!
- **Questions for Codex**: Inspect the exact dimensions, pivot height, orientation, and catchfence attachment of Singapore's `sin_light_rig_frame_a.idf`, `sin_light_a.idf`, and `sin_light_b.idf` inside `singapore_common.erp` so we can transplant and mount **genuine Singapore F1 catchfence lighting rigs** densely and cleanly along Shantou's barriers (strictly `0` pavement intrusion, clean LOD/VRAM budget)!

### Issue 6: Podium Textures & Structural Design Need High-Craft Polish Including Rear Side ("颁奖台的纹理和机构设计整体要精致，包括背面")
- **What currently exists**: `objects_sponsors$core_podium_a` (`race_day_podium_a.idf`) + `dressing$umg_usr_rc03_s03_chaoshan_podium` (`pos=[305.7, 4.6, 668.4]`) + `shantou_n_dev-podium.layer`.
- **Questions for Codex**: Inspect `usr_rc03_s03_chaoshan_podium.idf` (front & rear geometry, UVs, textures, materials) AND compare against official EA podiums in `singapore_common.erp` / `baku_common.erp` / `monaco_common.erp` — what is rough/untextured on the front and back of `usr_rc03_s03_chaoshan_podium`, and how should we upgrade both its structure (front, sides, rear architectural cladding, stairs/railing/lighting/branding) and high-res PBR textures to EA standard?

### Issue 7: Pit Building / Garage Interior Layout Wrong — Driver Walks Through Wall Toward Rear Lounge After Race ("pit房好像里边的位置布局不太对，我看结束的时候车手在里边本来是要走入后边休息室，结果又是穿墙，内部的结构你要研究EA游戏里的标准")
- **What currently exists**: `dressing$umg_usr_rc03_s01_pit_complex` + `shantou_n_dev-vehicles.layer` + `shantou_n_dev-cutsceneplacement.layer` + `shantou_n_dev-objects_garages_f1.layer` (`0` insts!).
- **CRITICAL INVESTIGATION FOR CODEX**:
  1. Inspect **Official EA `baku_common.erp` / `bahrain_common.erp` / `singapore_common.erp` / `portimao`** pit garages:
     - How does F1 25 place the **interior garage bays, rear doorway/corridor, hospitality/driver lounge, and `garage_livery_*` + `cutsceneplacement` / `vehicles.layer` garage transforms**?
     - Why does Shantou's `shantou_n_dev-objects_garages_f1.layer` have `0` insts, and where is `usr_rc03_s01_pit_complex.idf`'s rear wall relative to `vehicles.layer` garage anchors & post-race cutscene driver walkout path?
  2. Give exact measured coordinates (in meters!) comparing Shantou's `usr_rc03_s01_pit_complex` garage bay depth / rear wall / doorway opening vs EA's standard garage interior bay depth & driver walkout doorway (`X, Y, Z` relative to garage anchor) so we fix the pit building interior & rear doorway to **exact EA standard with ZERO wall clipping**!

---

## 4. Deliverable Requested from Codex
Please run read-only forensic scripts against `shantou_n_dev.erp` and the official F1 25 ERPs (`singapore`, `jeddah`, `las_vegas`, `bahrain`, `baku`, `monaco`) — **do NOT modify `shantou_n_dev.erp` or install anything yet** — and return a crisp, verified, evidence-backed engineering blueprint covering **all 7 issues**, with:
1. Exact verified root cause for each issue (citing actual shader/material/geometry/coordinate measurements).
2. Exact recommended EA-native implementation for each of the 7 fixes so Antigravity & Codex can execute `r23` in ONE clean, verified pass.
