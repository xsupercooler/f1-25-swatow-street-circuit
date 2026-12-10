# Portimão carrier 获取与校验

Mapeditor 0.6.0所需的作者原始Portimão1.0.2 ZIP已由用户下载并归位，manifest、路径和全1145项ZIP CRC检查通过。该载体已用于独立shantou_dev技术包构建。原ZIP保留，构建所需解压缓存按需生成、复用或重建，不应把原ZIP当缓存清理。

当前原包：`portimao-1.0.2/portimao.zip`。本地SHA256：`abecd1d52680177cb3fc914c5514cb999647a54f57bce1a1b37db8943f0b88f3`。

- 作者：PavelGames。
- 官方页面：https://www.overtake.gg/downloads/algarve-international-circuit-portimao-for-f1-25.87333/
- 版本历史：https://www.overtake.gg/downloads/algarve-international-circuit-portimao-for-f1-25.87333/history
- 本项目选定版本：1.0.2，作者页记录发布日期为2026年10月23日、大小约2.9 GB。
- 保留源：`portimao.zip`原样保留；工具需要时可在受管构建缓存解压，避免长期保留无用解包副本。
- 本项目唯一目标位置：`portimao-1.0.2/portimao.zip`。

2026年11月28日，作者历史页明确要求登录或注册账户后下载。未绕过登录或访问控制，未购买服务，也未从非作者镜像获取文件。本次原包已通过用户自己的OverTake账户正常下载、核对并归位；下列作者链接保留来源追溯，后续重新获取仍使用正常渠道。

如需重新核对现有原包，可执行本目录 `Inspect-Carrier.ps1`。脚本只读检查根目录 manifest.json、track_code、version、ERP条目、文件大小并计算SHA-256，不解压、不改游戏，也不修改启动器。

```powershell
& './Inspect-Carrier.ps1' -Path './portimao-1.0.2/portimao.zip'
```

本地SHA-256用于后续身份固定；作者页未提供可核实的预期摘要，因此本地摘要本身不代表作者签名。本次亦已通过Mapeditor载体检查并用于技术样板构建；这不代表N路线或比赛功能验收。

Mapeditor原始检查说明：https://github.com/sticktor/F1MapEditor/blob/v0.6.0/Mapeditor/src/mapeditor/traeger.py
