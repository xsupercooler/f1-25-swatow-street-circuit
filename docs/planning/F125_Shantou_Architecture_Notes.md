# 汕头赛道 F1 25 Mod 当前工作区

汕头赛道全长 **6.296 公里**，在海滨路人民广场南门外向东发车。正式离线场景、正在核验的下一版和建筑交付状态以 [进度地图](http://127.0.0.1:8767/) 和 [正式场景交接目录](handoffs/20261201-main2/) 为准。按街段优先补齐驾驶视角下可见的建筑与材质。 [沿街制作标准](AGENTS.md)

## 2026-12-04 主干接管入口

- [主干交接](handoffs/20261204-mainline/HANDOFF.md) · [当前资产索引](handoffs/20261204-mainline/ASSET-INDEX.json) · [目录与旧包恢复](handoffs/20261204-mainline/ASSET-MAP.md)
- 离线制作母版第 43 版，当前试玩第 26 版，试玩回退第 25 版。正式离线地图仍用既有 r84 指针。
- 登记建筑 36/249 栋通过离线验收。逐栋彩色证据见 [图册](../handoff/swatow-building-review-20261204/index.html)。游戏内验证状态见交接。

## 历史制作记录

### 2026-12-03 第 28 版隔离候选

第 28 版合入博爱路人行天桥、局部铺装、沿街立面和正始中学等 14 层变更，已通过隔离编译和回读，19 套比赛数据通过校验。逐栋美术验收和整圈实机驾驶、灯光仍待验证。当前试玩指针指向第 26 版。 [第 28 版源包清单](n-test/wide-v1/city-0.5.0-r84-swatow-night-textures.28/integration-entry.json) · [离线编译回执](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-28/offline-compile-receipt.json) · [当前试玩指针](handoffs/20261201-main2/CURRENT-ISOLATED-PLAYTEST.json)

第 28 版的比赛相关资源另有 541 项离线复核。原有 1,307 个碰撞瓦片逐字节保留，维修区隔墙另有 3 个碰撞瓦片。博爱路天桥和海滨看台已在两档静态驾驶视角中检出。实机仍需验证有效圈、手动进站、20 车完赛和帧率。 [比赛资源复核](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-28/compiled-race-evidence.json) · [天桥和看台可见性](assets/main2-production-20261201/r84-pit-and-street-edges/batch28-whole-lap-first-hits-reviewed-structures.json)

### 2026-12-03 早期离线测试记录

独立试玩包 `0.5.0-r84-swatow-night-textures.24` 将五处沿用赞德沃特的备用赛制标题及联赛说明改为 **Swatow**。实际编译保留第 23 版的赛道档案和菜单图片。游戏内的历史赛制显示待实机。 [第 24 版历史包恢复入口](handoffs/20261204-mainline/ASSET-MAP.md#按原位恢复旧包) · [显示字段核验](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-24/compiled-display-title-evidence.json) · [离线编译验收](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-24/offline-compile-receipt.json)

第 24 版为试玩版时，本机同时保留第 25 版独立候选配置。第 23 版的生成配置已清理，历史 ZIP、核验记录和原始资料继续留存。 [第 23 版清理凭据](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-23/retired-generated-profile.json) · [磁盘保留规则](AGENTS.md#磁盘保留)

第 25 版离线候选已编译，包含发车段的成熟榄仁和海滨南岸灰楼的远档窗带。实际编译档仅修改四项原生资源并增加三个私有资源，53 个游戏数据档逐字节沿用第 24 版。比赛复核确认只有登记中的一株树改变显示模型，树的碰撞状态和其他实例均保持。第 25 版尚未选作当前试玩，实际游戏表现待测。 [第 25 版离线候选](n-test/wide-v1/city-0.5.0-r84-swatow-night-textures.25/integration-entry.json) · [编译产物核验](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-25/offline-compile-receipt.json) · [比赛保护项回读](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-25/compiled-race-evidence.json)

第 25 版拥有单独的 Swofty 启动入口和原版安装基线。实际安装核对了 3,308 个文件，启动器仍需完成首次设置。点击 Play 前查看 D 盘空间预算，实机发车、有效圈和维修区检验须绑定第 25 版的实装回执。 [打开第 25 版候选启动器](assets/main2-production-20261201/r84-night-ready-texture-integration/Open-Swatow-Candidate-25.cmd) · [启动前检查](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-25/live-entry-preflight.json) · [安装基线](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-25/installation-before-playtest.json)

第 25 版计时赛录制入口会等待玩家启动游戏，核对赛道实装后提示可以开始驾驶。正常退出游戏后生成圈时回读，录制也可在窗口中按 Ctrl+C 停止。只有实装确认以后、同一游戏进程存续期间完成的有效圈才计入本轮。 [打开第 25 版计时赛录制](assets/main2-production-20261201/r84-night-ready-texture-integration/Record-Swatow-Candidate-25-TT.cmd)

第 24 版独立试玩配置中的六张选图已逐张解码，均与第 23 版审过的赛道渲染图一致，无旧标题占位图。图中可见海滨、维修区、小公园、人民广场与中山公园。实际编译的六个菜单归档中，属于汕头的十二处图片均与赛道源图逐字节相同，实际菜单显示仍待进游戏确认。 [六张编译图](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-23/swatow-menu-selection-preview.png) · [第 24 版独立配置回读](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-24/compiled-menu-copy-readback.json)

第 22 版更新旧城 U9562 临街上墙。两个 LOD 各有两个三角面复用已有暖灰泥，保留原墙形、贴图坐标、自然折口和深色墙脚。实际编码后的双机位静态对照中，格纹的周期信号减弱约 48%–65%，四幅图的目标外像素完全一致。已核验离线编译和具名回退。 [第 22 版测试包](n-test/wide-v1/city-0.5.0-r84-swatow-night-textures.22/shantou_n_dev_city_0.5.0-r84-swatow-night-textures.22.zip) · [旧城双档编码图](assets/main2-production-20261201/r84-night-branch4-oldtown-frontages/seat03-dot20-u9562-c235-two-wall-faces-plaster-native/preview/c235-current-vs-actual-encoded-native-dual-LOD.png)

第 21 版更新梅溪韩堤和中山南河的水纹。近级法线原样保留，中远距离格纹在静态斜视对照中减弱。赛道编译档只有两处水面绑定变化，并新加三个水面资源。已实际复核具名回退和完整编译档引用。水面运动和夜景效果待实机。 [第 21 版测试包](n-test/wide-v1/city-0.5.0-r84-swatow-night-textures.21/shantou_n_dev_city_0.5.0-r84-swatow-night-textures.21.zip) · [水面回退验收](assets/main2-production-20261201/r84-night-ready-texture-integration/a414-water-isolation/guard-independent-acceptance.json)

第 24 版在 Swofty 的插件名为 **Swatow Street Circuit**，编译菜单文字为 **China / Swatow**。其试玩 ZIP 实际存在 C 盘，通过 D 盘工作区里的目录联接访问。独立配置的 `default` 启用了赛道和载体。 [独立试玩启动器](assets/main2-production-20261201/r84-night-ready-texture-integration/Open-Swatow-Playtest.cmd) · [第 24 版独立试玩配置](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-24/profile-ready.json)

第 20 版合入外马路 570882027 临街墙。每档 24 个原三角面复用已有暖灰泥，保留屋檐、墙脚、贴图坐标和相邻建筑。需要复现第 20、21 版水面对照时，可从保留的 ZIP 重建试玩配置。 [第 20 版测试包](n-test/wide-v1/city-0.5.0-r84-swatow-night-textures.20/shantou_n_dev_city_0.5.0-r84-swatow-night-textures.20.zip) · [外马路双档对照](assets/antigravity-collab-20261130/412-night-waima-570882027-exact-wall-plaster-native/previews/a412-01-c52-and-far-eye-dualLOD-before-after-and-zero-spillover.png)

后续离线包可用同一核验工具复核菜单文字、已启用载体、原生赛道注册和本机文件。传入批号可生成新报告，已有封件用 `--check-only` 复验。 [离线包核验工具](assets/main2-production-20261201/r84-night-ready-texture-integration/verify_playtest_identity.py)

实机前用 `inspect_playtest_start.py --default-store D:/mod` 核对当前试玩配置、Steam 游戏版本和 Swofty 首次设置。第 24 版独立配置的 Swofty 首次设置待完成。常用的 `D:/mod` 默认配置仍保存旧维修区候选包，赛道和载体均关闭。 [本机启动前检查](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-24/live-entry-preflight.json) · [Swofty 1.10.63 的 Windows 首次设置说明](https://github.com/Swofty-Developments/SwoftyLauncher/blob/v1.10.63/docs/guide/windows.md)

第 24 和 25 版已重跑安装空间预检，按当前 Swofty 的安装预算，两版均达到 C 盘 50 GiB、D 盘 200 GiB 的留存目标。1,141 份已有载体贴图已归并重复占用，0.4.8 历史包转存到 C 盘并保留原路径和原字节。点击 Play 前以最近一次预检为准。 [第 24 版空间核验](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-24/live-entry-preflight.json) · [第 25 版空间核验](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-25/live-entry-preflight.json) · [Swofty 安装空间计算](https://github.com/Swofty-Developments/SwoftyLauncher/blob/v1.10.63/packages/core/src/install/apply.rs)

第 20 版曾在独立配置中验证赛道和载体的 1,207 个编译文件。历史回执保留，旧试玩副本已清理。 [历史试玩配置回执](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-20/profile-ready.json)

已只读复核本机 F1 25 实际安装。第 24 版编译使用的 3,308 个原版文件，包括游戏程序，与实际安装逐文件哈希一致。 [本机编译输入复核](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-24/installed-inputs-readback.json)

第 24 版另存了试玩前的安装基线。53 个覆盖目标均为原版，1,142 个新增文件与 12 个加载器输出都未出现在游戏目录。试玩时对同一 ZIP 使用 `inspect_playtest_installation.py --expect applied --record <回执>` 记录实装。由启动器完成恢复后，使用 `--expect restored --applied-receipt <回执>` 核对原版字节及新增文件清除。 [试玩前安装基线](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-24/installation-before-playtest.json) · [安装回读工具](assets/main2-production-20261201/r84-night-ready-texture-integration/inspect_playtest_installation.py)

第 20 版沿整圈 315 个驾驶眼位检查了两档模型，共投射 24,570 条静态视线。该轮扫描发现的旧城 U9562 上墙已在第 22 版修整。整圈画质仍待驾驶验收。 [整圈扫描复核](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-20/whole-lap-frontage-independent-readback.json)

中山路 c151 左侧的两片浅墙经双档原生归属核实，属于地块 1069469014 的现有灰泥，原两档都可读出竖向纹理，保留该墙面供整圈实机看。 [原生归属与双档画面](assets/main2-production-20261201/r84-night-branch4-oldtown-frontages/seat03-dot21-c151-left-shared-surface-ownership-readonly/integration-entry.json)

第 19 版合入中山北主墙 1069451469、北城 1069451470 五段连墙和举平路 582929200 临街灰墙。三处用成熟灰泥减弱成片泛白和重复格纹，两个 LOD 都保留实际墙形和原贴图坐标。三处每档绘制次数分别增加 2、10、2，实机帧率待验。 [第 19 版离线验收](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-19/offline-compile-receipt.json) · [举平路双档对照](assets/main2-production-20261201/r84-night-branch4-oldtown-frontages/seat03-dot17-a280-existing-juping-grey-wall-native/native-preview/c242-current-versus-cold-native-dual-LOD.png)

第 18 版合入新兴路左侧 571517922 的临街墙和原檐口。两个 LOD 各有 24 个三角面复用暖灰泥，减弱大白墙与相邻建筑的反差。 [第 18 版离线编译验收](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-18/offline-compile-receipt.json) · [新兴路左侧双档对照](assets/antigravity-collab-20261130/409-night-xinxing-571517922-left-frontage-plaster-native/previews/a409-01-s757-s792-dualLOD-before-after-and-zero-spillover.png)

第 17 版合入新兴路 573434652 东向转角墙，复用同栋北墙暖灰泥，使转角色调连贯。两个 LOD 各更新两个原三角面，保留原几何、贴图坐标与檐口。 [第 17 版离线编译验收](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-17/offline-compile-receipt.json) · [新兴路转角双档对照](assets/antigravity-collab-20261130/407-night-xinxing-573434652-corner-plaster-native/previews/a407-01-s742-s757-dualLOD-before-after-and-zero-spillover.png)

第 16 版合入中山路 1069451472 的临街墙暖灰泥。两个 LOD 各更新两个三角面，减弱近处的亮格和白墙反差，保留原几何、贴图坐标和同宿主已验收的两处墙面。 [第 16 版离线编译验收](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-16/offline-compile-receipt.json) · [中山路驾驶视角对照](assets/main2-production-20261201/r84-night-branch3-midcourse-frontages/seat03-2440-3100/09-night14-1472-272-273-warm-plaster-native/preview/c135-cold-dualLOD-board.png)

第 15 版合入公园路 573786110 的左侧转角墙，两个 LOD 各有两个三角面改用同栋暖灰泥，弱化近处的大方格，沿用原几何、贴图坐标及现有贴图。 [第 15 版离线编译验收](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-15/offline-compile-receipt.json) · [转角墙驾驶视角对照](assets/main2-production-20261201/r84-night-branch3-midcourse-frontages/seat01-1100-1770/07-night12-nl04left1-62-63-warm-plaster/preview/current12-vs-cold-native62-63-LOD0.png)

第 14 版合入新兴路右侧 571517897 骑楼立面，并补齐维修楼铭牌 `PIT LANE 6.296` 的两个字母。骑楼保留建筑轮廓和道路，以暖灰泥、石脚和卷闸分出楼层，双档沿用原绘制次数。 [第 14 版离线编译验收](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-14/offline-compile-receipt.json) · [新兴路骑楼双档对照](assets/antigravity-collab-20261130/404-night-xinxing-571517897-windowed-frontage/previews/a404-01-nt11-c27-and-far-near-driver-1p3m-dualLOD.png)

第 13 版合入新兴路左侧 571517925 的暖灰泥。每个 LOD 只调整外墙和女儿墙收口的连续 24 面，沿用现有贴图和原几何，保留相邻立面与道路。 [第 13 版离线验收](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-13/offline-compile-receipt.json) · [新兴路暖灰墙双档对照](assets/antigravity-collab-20261130/405-night-xinxing-571517925-warm-plaster-native/previews/a405-01-c30-c32-c34-dualLOD-before-after-and-zero-spillover.png)

第 24 版实际编译文件中，与正式 r84、发车格、计时门、维修区进出线和 15 号弯相关的 541 项资源均已复核，维修区配置为 60 km/h。正常发车、有效计时圈、旗语限界、实际维修和 20 车比赛仍待实机。 [第 24 版比赛资源核验](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-24/compiled-race-evidence.json) · [第 14 版编译成品中的维修区标牌](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-14/pit-lane-sign-compiled.png)

第 24 版独立试玩配置的实物回读确认三个连续计时区、闭合的主线 AI 路径、接回主线的维修区支路，以及十个落在限速区间内的维修工位。实际生效的 `f1` 数据行配置 49 圈及 60 km/h 维修区限速。部分赛季专用行没有单列圈数、油耗和油量字段，赞德沃特来源行也没有这些字段，实机应从 2025 F1 正常菜单核对。 [比赛逻辑与实际生效数据](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-24/compiled-race-flow-readback.json)

赛后回读工具用历史真实遥测复算出三个完整有效圈，并在另一场历史比赛识别到玩家停车维修、计数增加和驶回主路。第 24 版的实机判定需同场记录及对应实装回执。 [计时圈工具回归](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-24/timed-lap-checker-historical-regression.json) · [进站工具回归](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-24/player-pit-checker-historical-regression.json)

发车输入对照使用同一版本、模式、车位和画质，分别测试英文键盘和中文拼音。对照可在同一游戏进程完成，也可在一组卡死退出后用受控重启完成另一组。记录工具通过了 19 个合成样本，第 24 版空白表已核验实际试玩包。按键结果和卡死原因留待实机。 [第 24 版发车记录模板](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-24/start-input-capture.template.json) · [发车对照说明](assets/main2-production-20261201/r84-night-branch4-oldtown-frontages/seat02-current-version-runtime-capture-validation/README.md)

旧修正包的计时赛停车对照已重新对齐按键、键盘布局和帧日志。拼音候选框出现后的完整一分钟仍记录到 1,392 帧。英文阶段的显卡剩余显存为 118–119 MiB，拼音这一分钟为 644–665 MiB，两段虽然画质设置相同，显存状态已有变化。会话退出码为 0，退出诊断同时记录了一次访问冲突。红灯熄灭时的同车位对照仍待当前版实测。 [旧实测交叉核对](assets/main2-production-20261201/r84-night-ready-texture-integration/playtest-profile-20/historical-start-input-evidence.json)

第 20 版的海滨远岸三窗灰楼已核对两套模型和脚下地形。近、远两档均有连续支撑，灰色基座在远档露出更多。旧回放的相机位置未留档，画面里的灰块仍待实机重新定位。原建筑和地形保留。 [远岸灰楼支撑复核](assets/main2-production-20261201/r84-night-branch4-oldtown-frontages/seat03-dot20-haibin-farshore-grey-block-attribution/integration-entry.json)

海滨南岸 06 号灰楼的远档窗带已制成第 24 版独立候选，补齐临海墙上随切档消失的三扇窗。候选与具名回退已冷读验证，待回放确认切档和雾效后再决定合入。 [远档窗带对照](assets/main2-production-20261201/r84-southshore-06-far-window-continuity/front-comparison.png)

发车后约 96 米，红瓦亭旁的海侧原树位已有成熟榄仁替换候选。近远两档沿用原平面位置与朝向，树脚按实际草地降低 3.4 厘米。树冠投影距主赛车道约 4.9 米，四组可见对照中变化只发生在两套树的轮廓内。候选复用已编译模型，带具名回退，默认关闭。远档增加 838 个原生三角面，实际切档和帧率待实机。 [道路近档对照](assets/main2-production-20261201/r84-haibin-start-tree-020/road-c03-lod0.png) · [候选和回退](assets/main2-production-20261201/r84-haibin-start-tree-020/integration-entry.json)

上述两处海滨改动已对第 24 版原始试玩 ZIP 生成联合薄补片，替换四项原资源并新增三个私有资源。回退恢复原档的资源顺序和内容，晚加入的外部引用会阻止误删新版贴图。联合补片默认关闭，供下一版编译。 [原始 ZIP 的联合补片和具名回退](assets/main2-production-20261201/r84-night-ready-texture-integration/coastal-tree-and-far-windows-source-candidate/integration-entry.json) · [独立回退检查](assets/main2-production-20261201/r84-night-ready-texture-integration/coastal-tree-and-far-windows-source-candidate/independent-source-rollback-and-dependencies.json)

海滨湾沿用第 7 版加入的低频水纹，可作为第 20 版与第 21 版的回放对照。1.3 米驾驶眼位的静态采样未直接击中两处改动水面。回放可从赛道里程约 1941 米、2161 米的高机位分别核对中山南河和梅溪韩堤。 [旧水面复核](assets/antigravity-collab-20261130/413-night-haibin-meixi-water-normal-readback/integration-entry.json) · [双档回放机位坐标](assets/main2-production-20261201/r84-night-ready-texture-integration/a414-water-isolation/water-replay-view-locations.json)

小公园亭后砖角楼、南侧骑楼和安平转角骑楼在第 20 版都使用原立面。历史双档预览确认三份未合入的返件把原有深窗、檐带或柱脚压成了墙面色。已把逐栋反馈和六张对照图发给 Gemini。 [三栋当前材质与双档反馈](../handoff/gemini-mac-buildings-r03/local-audit/night20-smallpark-held-facades-driver-feedback/evidence.json) · [Google Drive 投递回读](../handoff/gemini-mac-buildings-r03/local-audit/night20-smallpark-held-facades-driver-feedback/drive-readback.json)

第 12 版将民权路 1069451466 首排低墙的规则方格替换为现有细灰泥，每个 LOD 仅改八个面，保留原几何、贴图坐标、墙色和邻墙。 [第 12 版离线验收](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-12/offline-compile-receipt.json) · [民权路双档车眼](assets/main2-production-20261201/r84-night-branch4-oldtown-frontages/seat01-dot10-independent-anomaly-3100-3950/native-r01/preview/current11-vs-cold-native15-near-far-dualLOD.png)

第 11 版将 15 份重复图片改为引用逐字节相同的原生图片。嵌装贴图数据减少约 16.7 MiB，ZIP 小约 9.3 MiB。原图和引用可通过具名逆包恢复，实机显存和帧率待验。 [第 11 版离线验收](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-11/offline-compile-receipt.json)

第 11 版实际编译档的 348 项碰撞、限界、维修区、AI 和相关资源与正式 r84 的内容一致，维修区配置仍为 60 km/h。发车到公园路前的 6 个代表车眼已做双 LOD 对照，新兴路 571517897 的大块重复窗格是当前待改善点。旧日志有焦点变化、显存预算压力和异常记录，但没有与两次首次按 `W` 卡死同步的记录。下一次实机先固定版本、模式、车位和画质，对照英文和拼音输入。 [比赛资源核验](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-11/compiled-r84-gameplay-continuity.json) · [双档车眼对照](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-11/early-lap-road-views/early-lap-frontages.png) · [发车输入对照计划](assets/main2-production-20261201/r84-night11-start-input-and-crash-evidence/CONCLUSION-AND-AB.zh-CN.md)

第 10 版把中山路靠进弯方向的大白墙改为有浅色收边和竖向分段的灰泥墙，并用同一种暖灰花岗岩接顺新兴路约 60 米的路侧铺装。 [第 10 版离线验收](assets/main2-production-20261201/r84-night-ready-texture-integration/offline-batch-10/offline-compile-receipt.json)

第 9 版补入公园路粉灰外墙、韩堤首排墙面和外马路两处公共铺装。鮀岛影剧院保留第 8 版的石墙和屋檐材质，恢复原玻璃与立体窗梃，消除了两套窗格重叠。 [影剧院双档对照](assets/main2-production-20261201/r84-night-ready-texture-integration/ag400-theatre-glazing-and-side-wall/theatre-480-directed.png)

第 8 版加入新兴路首排住宅和鮀岛影剧院主体饰面，包含前一版的内湾水面法线、维修区路面 PBR 和公园路与月眉交界的灰泥立面。 [新兴路双档对照](assets/main2-production-20261201/r84-night-ready-texture-integration/ag398-rev2-remaining-frontages/current-road-review/host1-aimed.png)

### 2026-12-02 离线检查点

**r84** 已通过六区和八项离线校验并发布到进度地图，保留 347 个布置实例和 103 项比赛资源。正式场景已选 31 项局部制作成果，地图登记 25 项精确局部范围，8 栋整栋纹理已有独立核定。新合入升平路、公园路、民族路与月眉路四处局部材质。 [r84 选定记录](handoffs/20261201-main2/CURRENT-FORMAL-R84.json) · [r84 编排和验收封件](assets/main2-production-20261201/controller-review/r83-following-four-offline-validation/seal-r01/integration-entry.json)

r84 基线离线测试包已封存，六个成员及完整轨道 ERP 均已冷读核验，涉及 22,195 个原生资源和 999 个场景实例。Gemini Mac R02 的 50 栋建筑按逐栋验收和合入状态登记。 [r84 离线测试包](n-test/wide-v1/city-0.5.0-r84-offline.1/shantou_n_dev_city_0.5.0-r84-offline.1.zip) · [测试包验收](n-test/wide-v1/city-0.5.0-r84-offline.1/integration-entry.json) · [Gemini 独占清单](handoffs/20261201-main2/GEMINI-MAC-BUILDINGS-R02-RESERVATIONS.json)

Gemini Mac 协作走 `G:\我的云端硬盘\RacingGame\Gemini生产信箱`。R03 一次放行 71 栋，Mac 协调者记录实际席位，子 Agent 用本地台账自行领单、逐栋交付和续领。单台 Mac 的 Blender 生产按栋串行。Windows 每 3 分钟收取回件，重开双 LOD 验证地脚、外形和贴图。作者源、隔离原生和正式吸纳各按实证更新地图。 [R03 独占清单](handoffs/20261201-main2/GEMINI-MAC-BUILDINGS-R03-RESERVATIONS.json) · [R03 信箱协议](../handoff/gemini-mac-buildings-r03/MAILBOX.zh-CN.txt) · [Gemini 开工说明](../handoff/gemini-mac-buildings-r03/START-GEMINI.zh-CN.txt)

`0.5.0-r84-gemini109-candidate.1` 隔离测试包已封，包含 R02 的 50 栋、R03 的 59 栋和 9 项局部制作。R03 与上一批相比新增 26 栋，13 组宿主完成 52 组登记车眼近远模型对照，选定范围以外像素一致。从 ZIP 取出实际赛道文件重开后，103 项受保护的碰撞、赛道、维修区和 AI 资源，以及 245 项相关 TrackInfo 和 AI 资源均与正式 r84 一致。游戏内驾驶、贴图和帧率待实机复验。 [隔离测试包](n-test/wide-v1/city-0.5.0-r84-gemini109-candidate.1/shantou_n_dev_city_0.5.0-r84-gemini109-candidate.1.zip) · [实际包读回](n-test/wide-v1/city-0.5.0-r84-gemini109-candidate.1/cold-packaged-gameplay-continuity.json)

`0.5.0-r84-gemini109-landmarks-fixtures.1` 在上述 109 栋和 9 项局部制作的基础上加入潮汕体育馆入口、人民广场轴线铺装、广场轮渡站房三处材质，以及三盏路灯和海滨同益路口一组信号灯。四处街具按摆位记录写入候选场景，保留三盏旧灯原有实例编号。三组 1.3 米路眼各核双 LOD，街具范围之外像素一致。实际 ZIP 已重新取包，103 项比赛保护资源和 245 项相关资源与 r84 完全一致，联合包具名回退恢复正式父档的完整 SHA-256。候选默认关闭，实机待验。 [联合测试包](n-test/wide-v1/city-0.5.0-r84-gemini109-landmarks-fixtures.1/shantou_n_dev_city_0.5.0-r84-gemini109-landmarks-fixtures.1.zip) · [车眼对照](assets/main2-production-20261201/controller-review/r84-landmarks-and-street-fixtures-combined/fixture-road-views/integration-evidence.json) · [组合验收](assets/main2-production-20261201/controller-review/r84-landmarks-and-street-fixtures-combined/integration-entry.json) · [实际包读回](n-test/wide-v1/city-0.5.0-r84-gemini109-landmarks-fixtures.1/cold-packaged-gameplay-continuity.json)

`0.5.0-r84-swatow-street-fixtures-review.1` 更新海滨段 5 盏原位路灯，在新兴路口附近增加独立摄像杆和侧置交通信号灯，并在中山中路增加「金凤坛东」公交站牌。站名有交通运输部门通告可查，游戏内杆脚按街景、历史站台和赛道现有场地选位。信号灯为静态景观。八张道路对照中，街具轮廓之外像素一致。ZIP 重开后，103 项比赛资源和 245 项相关资源与正式 r84 一致。实机驾驶和帧率待验。 [离线审看包](n-test/wide-v1/city-0.5.0-r84-swatow-street-fixtures-review.1/shantou_n_dev_city_0.5.0-r84-swatow-street-fixtures-review.1.zip) · [信号灯对照](assets/main2-production-20261201/controller-review/r84-city-with-ferry-road-and-bus-signs/road-views/xinxing_fixtures-s302-lod0.png) · [金凤坛东站牌](assets/main2-production-20261201/controller-review/r84-city-with-ferry-road-and-bus-signs/supplemental-native-views/jinfeng_altar_east_right-lod0.png) · [实际包读回](n-test/wide-v1/city-0.5.0-r84-swatow-street-fixtures-review.1/cold-packaged-gameplay-continuity.json) · [公交站名来源](https://www.shantou.gov.cn/jtj/zwgk/tzgg/content/post_2584836.html)

街具审看版已在独立库通过 Swofty 1.10.63 编译。编译产物保留赛道包的 26,491 个原生资源及其全部 38,996 个压缩数据片段，另外增加 6 个兼容场景资源。已生成 19 套赛道配置和 9 组选图登记，编译后的菜单文字为 **Swatow**。共享纹理改用专用 mipmap 声明，1,141 个文件和落点逐一核对。另有 89 条原厂外置贴图在本机按原名找不到，游戏内回退待验。该构建留在独立库。 [Swofty 构建验收](n-test/wide-v1/city-0.5.0-r84-swatow-street-fixtures-isolated-swofty-r01/integration-entry.json)

`0.5.0-r84-swatow-street-fixtures-review.2` 将计时赛 **SWATOW** 立体字样并入赛道 ZIP。Swofty 编译产物只新增本赛道的四项前端美术资源，赛道档案、比赛数据库及现有游戏资源放置与上一版一致。已从编译归档解码字样，赛道切换后的游戏内显示待验。 [当前测试包](n-test/wide-v1/city-0.5.0-r84-swatow-street-fixtures-review.2/shantou_n_dev_city_0.5.0-r84-swatow-street-fixtures-review.2.zip) · [编译验收](n-test/wide-v1/city-0.5.0-r84-swatow-street-fixtures-review.2/integration-entry.json) · [实际解码的字样](n-test/wide-v1/city-0.5.0-r84-swatow-street-fixtures-review.2/compiled-swatow-time-trial.png)

海侧 B 维修区保留原进出站和停站位置，颁奖层保留原动画、镜头、灯光和特效。历史实机已拍到换胎，作为本轮对照使用。 [原赛道档案读回](n-test/wide-v1/city-0.5.0-r84-swatow-street-fixtures-review.2/pit-and-podium-readback.json) · [旧版换胎实机](../maintenance/f125-full-loop-20261128/n-city034-01-evidence/034-l7-pit-state2.png) · [旧版颁奖实机](../maintenance/f125-full-loop-20261128/n-city031-01-evidence/podium-background.jpg)

`PIT-R01` 与 `PODIUM-R01` 的 Gemini 双档作者源已回收。海侧维修楼加入 01–12 工位、檐口、玻璃、设备及 SWATOW 标识；颁奖台加入名次台、红色海湾线和转播背景。原颁奖支柱侵入维修通道，合入前改为草地上的四脚悬挑，舞台位置与动画锚点沿用原值。 [制作标准](../handoff/gemini-swatow-race-facilities-r01/PROMPT.zh-CN.md) · [任务投递记录](../handoff/gemini-swatow-race-facilities-r01/dispatch-receipt.json)

`0.5.0-r84-swatow-race-facilities-candidate.1` 已在独立 Swofty 工作目录完成编译。维修楼和领奖台均在实际编译档案中可读，四个机位的双档静态对照显示，新增设施范围以外像素一致。赛道碰撞、比赛数据、停站和颁奖动画资源与上一版一致。候选默认关闭，可用于首次实机测试。先跑一个有效计时圈，再用短程正赛验进站限速、停站换胎、出站和前三完赛的颁奖镜头。设施灯带已保留模型和白色饰面，自发光尚未接入；动态灯光、遮挡与动画等实机确认。 [隔离测试包](n-test/wide-v1/city-0.5.0-r84-swatow-race-facilities-candidate.1/shantou_n_dev_city_0.5.0-r84-swatow-race-facilities-candidate.1.zip) · [隔离编译验收](n-test/wide-v1/city-0.5.0-r84-swatow-race-facilities-candidate.1/isolated-build-verification.json)

维修楼与颁奖台的灯带自发光补丁已单独封存。三项私有材质只改两组发光参数，并核对已安装游戏的原生渲染路径与近远档灯片的三角面。亮度沿用一个原厂维修区材质作起点，实机曝光和泛光仍待调校。首轮候选 ZIP 与实机配置仍使用原材质。 [灯带补丁和具名回退](n-test/wide-v1/city-0.5.0-r84-swatow-race-facilities-candidate.1/luminaire-preview/integration-entry.json)

沿街立面保留前版成果。中山中路 1069451470、1069451472、1069469014 三个地块的 8 个原墙面已添加窗格、金属阳台格栅、砖带、卷闸和少量空调细节。近档加浅凸窗台，远档沿用同一立面图样。1470 和 9009 先前验收的灰泥墙均保留。 [中山中路立面对照](assets/main2-production-20261201/controller-review/r84-city-with-zhongshan-frontage-detail/road-views/zhongshan-frontages-s2901-lod0.png)

中山中路根据 H-053 街景里靠人行道的紧凑树冠布置 5 株榕树，树脚落在现有草地上。树冠距可见铺装和主赛车道边界的最小平面间隔分别为 0.95 米和 2.95 米。四个道路机位的近远档对照中，新增树木轮廓之外的像素一致。 [中山中路树木对照](assets/main2-production-20261201/controller-review/r84-city-with-zhongshan-road-trees/road-views/zhongshan-s2901-forward-lod0.png)

海滨路沿用上一版原位换树的 17 株成熟榄仁。树位平面坐标与朝向保留，树脚按草地高度微调。五组驾驶视点的近远档对照中，树木可见轮廓外像素一致，上一批 15 株换树的树冠与主赛车道边界最小平面间隔为 4.83 米。换树后每株近档减少 1,612 面，远档增加 838 面。 [海滨树木对照](assets/main2-production-20261201/controller-review/r84-city-with-coastal-tree-avenue/road-views/coastal-s122-lod0.png)

镇平地块 1069107248 和 1069107249 保留各自既有饰面，在其余墙面补窗、线脚和底商卷闸。双档道路对照中，共同可见的原饰面像素一致。一处斜视机位的新增线脚在两档各遮挡 11 个原墙边缘像素。人民广场东侧保留赛车红《潮线 · 6.296》和可拆 F1 标牌，选图、赛事名及六张预览图统一使用 **Swatow**。阳台罩新点位和实机驾驶待验。 [镇平立面对照](assets/main2-production-20261201/controller-review/r84-city-with-north-pair-protected-walls/road-angle-and-existing-finish-proof.json) · [美陈预览](assets/main2-production-20261201/r84-peoples-square-tidal-line-red-event-sculpture-r02/preview/actual-grass-near-oblique-three-states-two-LODs.png) · [计时赛字模](n-test/wide-v1/city-0.5.0-r84-swatow-coastal-trees-review.1/swatow_time_trial_banner_0.1.1.zip)

### 历史实机记录

<!-- current-runtime-20261128 -->
历史测试版 **0.4.9-streets.1** 补齐小公园出口右侧两栋沿街建筑和局部地面，并续接约 37.91 米弯曲低位步道。该版完成 **4 个有效计时圈**，最快 **2:16.514**。 [0.4.9 开发包](n-test/wide-v1/city-0.4.9-streets.1-r01/shantou_n_dev_city_0.4.9-streets.1.zip) · [海滨实机画面](../maintenance/f125-full-loop-20261128/n-city049-tt-01-evidence/049-coast-near-high.png) · [小公园出口实机画面](../maintenance/f125-full-loop-20261128/n-city049-tt-01-evidence/049-tt-right-parcel-18797.png)

0.4.8 已完成 2025 组别晴天正午 **20 车各 5 圈**的大奖赛，测试 AI 驾驶玩家席以第 5 名完赛，最快 **2:20.806**。本机 1080p 高设置关闭光追和帧生成，赛中 660 秒采样平均 194.82 FPS，最慢 1% 保守下界为 80.10 FPS。海滨 1 号弯手动调头和赛道限界仍待专项复测。 [正赛与海滨实机记录](../maintenance/f125-full-loop-20261128/n-whole-loop-massing-and-promenade.zh-CN.md) · [1 号弯实机收据](../maintenance/f125-full-loop-20261128/n-city045-runoff-01-evidence/runoff-runtime-receipt.json)

0.4.9 的右侧临街体量和局部草坡已拍到，迎车视角的外墙细节和剩余草坡仍待制作。高台和低位步道的岸线全景已拍，低位步道接缝仍待近看。 [原生读回](n-test/wide-v1/city-0.4.9-streets.1-r01/readiness.json) · [0.4.9 实机收据](../maintenance/f125-full-loop-20261128/n-city049-tt-01-evidence/runtime-receipt.json)

开发版 **0.4.4** 已加入公园路、小公园、同平路、海滨路首批 **50 栋沿街建筑量体**。同一静态评估口径下，历史地图可判读的首排街段覆盖率从 15.10% 提升到 27.91%。开发版还包括海滨路 281、689 墙材和已实机对照的远岸绿楔修复。 [0.4.4 开发包](n-test/wide-v1/city-0.4.4-r02/shantou_n_dev_city_0.4.4.zip) · [整圈首排建筑与海滨建模](../maintenance/f125-full-loop-20261128/n-whole-loop-massing-and-promenade.zh-CN.md)

海滨路按内海湾重建，向东直行经新兴路口的前约 110 米接入 1 号弯直冲缓冲区。端墙以东保持真实海滨路两幅道路的走向，后续场景制作区段已锁线。该阶段已合入人民广场后排的 22 个原位地块及岸边 35.43 米高台样段，保留广场、码头和公园实际开口。 [海湾处理前后平面图](assets/n-landmark-integration/haibin-open-bay-r01/bay-before-after.png) · [陆侧天际线预览](assets/n-landmark-integration/haibin-city-depth-r01/preview/cityward-same-camera-before-after.png) · [制作流程](project/production.json)

海侧 B 维修区已有 0.3.4 的换胎、限速、车组和出站证据，手动进站仍需验证。飞驰圈独立候选延后交接，测试 AI 接管后完成有效计时圈，纯手动交接继续复测。 [维修区长赛](../maintenance/f125-full-loop-20261128/n-city034-dry12-runtime-result.zh-CN.md) · [计时赛 A/B](../maintenance/f125-full-loop-20261128/pit-tt037-ab-final-summary.zh-CN.md)
<!-- /current-runtime-20261128 -->

正式 Mod 采用 N 路线，整圈合并双向车道、移除中央隔离障碍并局部修整旧城急弯。沿街场景以地标轮廓和真实墙面观感验收。首版目标为 2025 组别白天干地、20 车、1080p 高画质、平均 60 FPS 和最慢 1% 55 FPS。 [路线制作输入](project/track.json) · [场景与性能验收](project/production.json)

按路段并行补齐整圈建筑，持续核对地块、屋顶、层高和街巷开口。合包并获准测试后，按整圈驾驶观感和比赛问题集中复查。月眉路约 1.95 公里处经过中山公园南门入口方向，正门牌楼纳入重点地标。 [中山公园入口核位](reference/official-sources/zhongshan-park-main-gate-20261129.json) · [小公园用户实拍要求](reference/landmark-photos-20261128/user-smallpark-20261129/README.md)

历史 r77 里程碑包含科技馆后塔的双档屋冠、民族路上部首道梁接缝修正，以及公园路 573434614 的六面定制墙材。八项离线检查覆盖六区和 103 项比赛资源。 [整圈制作与实况记录](../maintenance/f125-full-loop-20261128/n-whole-loop-massing-and-promenade.zh-CN.md) · [r77 场景清单](../maintenance/f125-full-loop-20261128/n-whole-route-native-scene-r77/scene-assembly.json) · [r77 整圈离线收据](../maintenance/f125-full-loop-20261128/n-whole-route-native-scene-r77/offline-verification-receipt.json)

首测几何清单 r08 的 95 个待核点位均有证据可追溯，边界和身份仍需逐点确认。红亭三件已通过同档临时合装、现场几何复核和具名撤回，V17 天隙与真实门洞仍待核。新兴路的量体组合继续保留现用模型。 [首测几何清单 r08](../maintenance/f125-full-loop-20261128/n-first-test-geometry-readiness-r77-r08/open-geometry-evidence.json) · [首测检查工具 r06](../maintenance/f125-full-loop-20261128/pit-r77-firsttest-readiness-cli-r06/integration-entry.json) · [红亭同档验收记录](../maintenance/f125-full-loop-20261128/n-c133-r77-isolated-pair-trial-r01/integration-entry.json)

r77 的隔离导出 `0.5.0-r77export.1` 已复核完整 ERP、ZIP 与内嵌轨道文件，保留 347 条布置与 103 项玩法资源。首测仍等福平 19 栋南翼的地面控制和其余几何签核。升平路 9936 的两层五跨东立面已编译成独立双档原生模型，米制 UV 经半精度冷读仍无退化。实景贴图、背面、场地接合与旧体替换待核。 [r77 实包复核](../maintenance/f125-full-loop-20261128/n-r77export1-package-binding-review-r01/integration-entry.json) · [9936 原生 UV 读回](../maintenance/f125-full-loop-20261128/asset-cla179-shengping9936-native-uv-r01/integration-entry.json)

r77 盘点时，242 个非开敞沿街登记地块中，236 个已关联在用模型。至少 39 个登记地块有可追溯的定制材质，含局部定制，其中 38 个已关联在用模型。r77 新计入公园路 573434614，冻结 r58 的整栋定制统计为 5 个地块。 [r77 沿街台账](../maintenance/f125-full-loop-20261128/n-whole-route-native-scene-r77/frontage-decisions.json) · [r77 独立材质归属](assets/codex-frontage-parallel-20261130/r77-a-material-attribution-census-delta-r01/registered-custom-attribution39.json) · [r58 定制贴图统计](assets/antigravity-collab-20261130/91-r58-building-texture-progress-audit/REPORT.zh-CN.md)

r77 的 165 个主体和地标模型实例中，162 个在近远两档各有至少一处带颜色变化的底色贴图。17 个独立附加件另计，两档均达到同样条件。此项普查包含共用和临时贴图，按原生实例统计。定制材质按登记地块追溯到本楼或局部立面。 [r77 原生贴图普查](../maintenance/f125-full-loop-20261128/n-whole-route-native-scene-r77/whole-loop-native-material-census.json)

工具链为 Mapeditor 0.6.0 和隔离的 Swofty `shantou-n-dev` 开发配置。N 生产几何保留原比例，最新搭载全宽路线的城市包与约 1.868 公里导入样板均有独立实机记录。 [全宽几何和净空](project/full-width-adaptation.json) · [导入样板实测](../maintenance/f125-full-loop-20261128/smoke-normal-gp-observation.json)

参考工作区已有 [352个计划参考点和32个制作批次](reference/README.md)，历史相机及355个旧楼源候选分别登记，不代表街景重采或建模已完成。[新文字观察索引](reference/observations/index.json)现有8处有限相机观察，涵盖海滨、月眉、韩堤、民权—瑞平、福平及镇平—同平；日期为2020年10/11月、2023年7月，月眉当前选中日期未可靠核实。实际相机WGS84未知项保留null，无整街采集验收。另有[北西官方参考](reference/official-sources/README.md)与[博物馆核位](reference/official-sources/museum-exterior-location-20261128.json)。用户已明确恢复街景采集，本批8个手工相机文字观察已保存，无街景全景像素下载或保存。

中山纪念亭、皇后骑楼、安平路拱廊和南生百货已有城市版驾驶画面。后续用近景和远档同时复查纹理、楼脚接地与街道比例。 [小公园实机记录](../maintenance/f125-full-loop-20261128/n-city037-material-and-runtime.zh-CN.md) · [实机验收模板](../maintenance/f125-production-20261128/in-game-acceptance-template.md)

已校验 Portimão 1.0.2 原始 ZIP 的 1,145 个条目，原档在 `toolchain/carrier/portimao-1.0.2/portimao.zip`。导入缓存按需重建。 [模板准备与校验](toolchain/carrier/README.zh-CN.md)

下列路线调研内容保留依据，采用状态以本节及正式Mod制作输入为准。

更新：2026-11-28。当前目标是把汕头赛道制作为 F1 25 的独立新增赛道，复用本机 F1 25 与 Swofty。用户本日后续允许取舍中段路线以适配现有编辑器，保留海滨路人民广场门口发车，不整体缩小真实街道。

用户最新要求将赛道扩展到6–7公里，并保留一段约1公里长直。当前建议N公园路北西双S环，约6.445公里，比此前G增加约1.927公里；保留人民广场南门外海滨路向东发车、金凤坛和小公园。招商路口至新兴路口的海滨主段约1.089公里，跨过起终点。新增长度来自公园路、月眉路和北西街区连续转向，不靠大华路长直延伸。50/100米弦两种分析均约21组主要方向变化，最长近直约1.018–1.038公里，100米弦口径的次近直约339米；这些是几何估计，不是驾驶或刹车区验收。M约6.313公里作为较紧凑备选。E长直过多已撤回推荐，G仅作此前短版对照。

- [实施调研报告 PDF](汕头赛道_F1_25_Mod实施调研报告.pdf)
- [最新路线优化分析 PDF](汕头赛道_路线优化分析.pdf)
- [最新6–7公里候选完整折线](../maintenance/f125-route-expansion-20261128/route-candidates-6to7km.json)
- [最新驾驶节奏、格位及空间估算](../maintenance/f125-route-expansion-20261128/expanded-route-comparison.json)
- [中文比较说明](../maintenance/f125-route-expansion-20261128/expanded-route-notes.txt)
- [此前短版候选与比较依据](../maintenance/f125-route-options-20261128/route-candidates-technical.json)
- [可检索报告 HTML](实施调研报告.html)
- [当前资产索引](current-assets.json)
- [本次清理收据](../maintenance/f125-transition-20261128/cleanup-receipt.json)
- [本机安装证据](../maintenance/f125-transition-20261128/local-f125-evidence.json)
- [研究来源与源码核实](../maintenance/f125-transition-20261128/agent_research.md)

资产索引记录各项原位源文件、开发包与验证证据。 [当前资产索引](current-assets.json)

社区和本机均已有独立新增赛道机制。N以原比例旋转19.449度，在每侧80米道路/场景/维修区总走廊预算加20米边界下，完整空间预算约1.542×1.611公里，适配1.944×2.032公里模板交集，宽高总余约403×421米。编辑器限制的是占地，不是圈长上限。南门向东发车线后约740米，可覆盖默认20车161.8米的纵向预算。仍需核实窄路净宽、横坡、圆角、相邻路段隔离、维修区真实足迹、AI与游戏驾驶；包络通过不能代表这些已通过。南门由百度地图核实，具体线位仍是OSM投影近似。原Godot route.json仍为9.96公里历史参考，未被覆盖；已采用N的制作输入在project/track.json，技术小环shantou_dev与生产N分开验证。

本次删除 69 个核实可退役历史文件，合计 962,946,415 字节（约 0.897 GiB）。其中 61 个自动备份的现行 `.blend` 已经 Blender 只读列库验证，当前文件 SHA 保持；20 个尚不能判定被替代的冻结交接备份继续保留。11 月 15 日释放的 72.71 GiB 不计入本次。

源资产按每项的最新有效版本及必要依赖保留。未验候选与已安装旧工程的组合资产分别标识。共享硬链接和迁移工作区按现行依赖保留。

2026-11-29 按用户要求退役旧 Godot 独立游戏和深圳赛道。汕头原路线对照数据和 35 份唯一的参考 JSON 已逐 SHA-256 保全。旧 Godot 导出恢复索引已随恢复包退役。 [清理与保全记录](../maintenance/retire-godot-shenzhen-20261129/README.zh-CN.md)
