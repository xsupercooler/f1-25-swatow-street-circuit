# 已采用 B 布局 · 12m 灰盒工作副本

采用的是海侧西移布局及必要绿带/步道局部改造，尚未冻结横断面。当前海滨主路12m只是灰盒前提，并非真实双向全幅路基；等待外路缘审计后，应保持起点纵向位置，主要向海侧非对称拓宽，再同步推移 pit、车库、后护栏和所有锚点并重新量化距岸。

单入口为 `maintenance/f125-full-loop-20261128/pit-b-prepare.py`，使用既有 Python、原版 Mapeditor0.6.0 及只读 carrier 缓存。只写本工作副本和 pit-* 报告，不输出 ERP、不安装、不控制游戏。最终 pins 见 `maintenance/f125-full-loop-20261128/pit-b-delivery.json`。

`strecke.npz` 是实体中性网格。`definition.json` 含官方局部 seitenraum 覆盖，但它**不足以单独复现最终护栏**：脚本另将起线附近城市侧护栏局部改为10cm薄型临时护栏包络，最小路缘外5cm；旧映射广场交叠90.338㎡降为0。它是作者几何假设，未证明现状路缘、结构强度或游戏碰撞通过。主柏油三角形逐字节相同，证明见 main-asphalt-unchanged.json。

`placed-logik.json` 已按官方 AP21 顺序适配，zero world offset，main TS<=2m。PitBox12 元数据只在 plaetze_berechnen 之后补，避免官方 nb+1 再推到13；生成几何仍11停位/12模块，carrier元数据24grid/12pit。12停车锚点及各5.6×2m假设车体投影均在pit柏油，24 PitGarage朝向车道，F1Garage不镜像。它们是位置/朝向静态检查，不能等于停站服务成功。

`logic-fragments.json` 是小型官方序列化片段索引，标识仍为 portimao carrier；不得直接按这些旧资源名盲写当前 shantou ERP。整合时应由现有 world-build pipeline 消费中性实体，再用目标code的官方 writer写logic，同时应用 carrier-placements；generated模式必须清除旧 objects_garages* 实体，不能只换6个逻辑资源而把旧pit实体留下。若改用carrier车库，须调用garagen_versetzen并重新计算完整占地。

此B逻辑的主AI仍是原 B 中性基线。整合时先完成B，再重套已经验选的T10/T18/T25等主AI修订；检查route/link/pair_id、main brake IDs和pit909/910/911，避免覆盖最新驾驶修复。原版AP21：entry trigger约线前656m，limiter约线前650→310m；exit/inside_pit尾段到线前150m，因为包含100m出口AI延伸。

60kmh不能只靠Mapeditor tempolimit元数据。`maintenance/f125-full-loop-20261128/pit-b-limit60.assets.json` 提供六个legacy TrackDataSet的明确db.set补丁候选，需排在track.add之后，build后确认TrackPitData_0.pitSpeedLimit=60。没有引入modern registry track record。当前安装N仍80，未被本工具更改。

隔离筛查并非零交集：44,394主路样点中，2个最右边缘点同时满足pit中央TS与限速投影，外TS候选748点。坐标与分段详见pit-b-review.json。这不能直接认定tracker会误判；是进/出限速边缘的明确复测点。实体pit/车库加后护栏最近距旧映射岸线13.130m；只算pit/车库15.230m会漏掉后护栏。它不是可用绿地宽或测量净距。

root实机验收仍须在正常处罚下完成：主路不误入pit状态、实际入口减速、60起→crew停稳换胎/服务→放车→60止→正确合流、pit状态/计时器归零、正常GP轮胎与计圈。Return to Garage、传送、TT飞行圈均不能代替实体服务。当前副本未安装、未实机接受。
