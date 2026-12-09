# CyberMachine R6 五盘上抽机箱

将 R5 壳体绕 Y 轴翻转 180°，向上加高 41 mm。原顶盖成为 L 形前底板。Taco V1.61 位于下舱，CM5 散热面朝下，SATA 插座朝向五条竖直盘位。原底板改为五个 17.4 × 80.4 mm 抽盘口。相邻孔之间的连筋在直壁处宽 4.1 mm，顶面宽 2.1 mm。 [R5 与原作许可](../r5/README.md)

![盘笼顶部缺口和底部铜套台间隙的剖面对比](CyberMachine-r6-tray-135-rectangular-entry-preview.png)

## 套筒与托架

- Dell 参考 STL 五盘导轨宽 16 mm，节距 18 mm，两侧槽底间距 77.4 mm。R6 取槽宽和槽底间距，按 Taco 的 21.5 mm SATA 节距排布五盘。导轨上端带斜面，底端有落座台阶，前后开窗给硬盘通风。
- 实物试装反馈显示，盘笼入口上壁限制插入。左右侧壁各开一个 72.5 × 16 mm 的矩形缺口。缺口从 Y−37.5 mm 延伸到 Y+35.0 mm，缺口底为 Z151 mm。
- 盘笼底边采用原版直边。盘笼水平前抽时，计入 ±0.35 mm 横向偏移，前板下方两个铜套台包络的最小名义净空为 0.10 mm。首盘前后两处落座台阶各有约 36.24 mm² 接触面积。
- 左右各用四颗 M3 × 6、90° 沉头螺丝，从壳体外侧穿入。孔中心为 Y±28 mm、Z52/140 mm，每侧孔距为 56 × 88 mm。壳体通孔 Ø3.4 mm，沉头口 Ø6.2 mm。套筒的八个铜套孔均为 Ø4.2 mm 通孔。长 2.5 mm 的 M3 热熔铜套从外侧压入，外端与盘笼外壁齐平。
- 每处侧锁在壳壁与套筒之间加一片 0.30 mm 的 M3 薄垫片，外径至多 8 mm。锁紧前先对齐八孔，再交叉紧固。按 Ø6 mm 沉头量规，螺丝锁紧后伸入铜套约 2.30 mm。套筒后角已让开壳内圆角，横向偏移 ±0.35 mm 的装配姿态均通过检查。按实际五金试熔和试锁，确认端面、牙长和托架抽拉阻力。
- 壳体外廓为 121.2 × 92.2 × 171 mm，脚垫及外置风扇另计。以 SATA 落座基准 Z33.3 mm 起算，闭柄托架长 135 mm，名义顶面位于 Z168.3 mm，比壳顶低 2.7 mm。闭合把手按 10 mm 高的量规建模。抽盘口两侧留 1 mm 导入斜面，10 mm 宽的量规可从上方进入握位两端。套筒以五块 7 mm 厚的 2.5 英寸硬盘为基准。 [08FKXC 兼容托架尺寸图](https://ae-pic-a1.aliexpress-media.com/kf/Sffbdd7e217354ec8a0c6ebe023ed6ee4i.jpg)
- 四个 Ø21 mm 圆脚座移到 X±42.5 mm、Y−31.5/+28 mm。Ø6.2 mm 铜柱螺丝退出量规与脚座最小净空 0.54 mm。在箱外从 L 形前底板内侧拧紧脚座，再装回前底板。沿用 R5 的脚座与双面胶 TPU 垫。散热器外廓、风向和桌面进风净空待实测。 [R5 脚座和 TPU 文件](../r5/README.md#圆形脚垫)

- 前板上方改用两颗 M3 × 6 螺丝固定到盘笼。孔中心为 X±54 mm、Z164 mm。使用长 3 mm 的 M3 热熔铜套，底孔 Ø4 × 3.1 mm。螺丝名义旋入深度为 2.3 mm。前板下方用原 M3 × 8 螺丝。

先将五只托架逐一解锁并向上抽出。断开线束并取下前置风扇。完全旋出底部铜柱螺丝、前面板固定螺丝和八颗侧面沉头螺丝。沿正面拆下带脚座的 L 形前底板，再把套筒从前方水平抽出。

### 托架锁止槽

Dell 参考架的锁止槽距入口 8–13 mm。槽宽 7 mm，以导轨槽底为基准深 4 mm。五个槽位于盘笼前壁内侧，槽区为 Z158–163 mm。盘笼前后沿为 Z167 mm，锁肩上方留 4 mm 实体。前板上方直接锁在盘笼上，为盘笼向前抽出腾出空间。

将 Dell 托架的锁舌朝向 L 形前底板。托架落座后，原装锁舌伸入锁止槽，上提时由锁肩承力。抽盘前操作托架原装释放机构，收回锁舌再上提。首盘试配使用新版导轨和新版抽盘口，先清理槽内支撑，再确认锁合后轻提有挡止、解锁后可顺畅抽出。最后检查 SATA 插合终点。槽位按参考架和名义托架头定位，实际锁舌行程、锁肩强度和 SATA 插合均待试装。

## 通风孔与 1225 风扇

- 前后各 37 个蜂窝孔，孔阵中心为 Z84 mm。盘笼前后各五个六边长窗，每窗宽 13.6 mm。开窗范围为 Z44–128 mm。
- 盘笼每侧两个宽 24 mm 的六边长窗，开窗范围为 Z65–124 mm。窗之间留 6 mm 竖筋。窗顶部以两条 45° 斜边合拢，消除侧面方窗的水平跨距。
- 单面蜂窝与盘笼通风窗的正投影重合约为 2,172 mm²。
- 左右各 6 个蜂窝孔。单行中心为 Z15 mm。孔上缘距 PCB 下表面 1.84 mm。底面蜂窝给下舱通风。
- 1225 风扇装在 I/O 对面的 L 形前底板外侧。风扇轴心为 Z84 mm，四孔中心距为 105 × 105 mm。格栅、盘笼窗口与名义叶轮扫掠环的正投影重合约为 1,708 mm²。装盘后的实际风量与温升待实测。
- 后壁下方留给 I/O 插头和线缆，上方的蜂窝孔用于通风。

## 模型与验证

[整机四盘 3MF](CyberMachine-r6-tray-135-rectangular-entry-p1s-petg.3mf) · [首盘试配 3MF](CyberMachine-r6-tray-135-rectangular-entry-first-bay-fit-p1s-petg.3mf) · [总成 STEP](CyberMachine-r6-tray-enclosure.step) · [套筒 STEP](CyberMachine-r6-sleeve.step) · [壳体 STL](CyberMachine-r6-shell.stl) · [前底板 STL](CyberMachine-r6-front-base.stl) · [套筒 STL](CyberMachine-r6-sleeve.stl) · [首盘导轨试件 STL](CyberMachine-r6-single-bay.stl) · [首盘抽盘口试件 STL](CyberMachine-r6-first-bay-opening.stl) · [数字验证](verification.json)

STEP 回读核对了实体数量、外廓和体积。STL 网格闭合。锁舌量规检查覆盖五盘落座、锁止、收回及解锁后连续抽拉。八处沉头孔、前板上方两处铜套座、套筒水平前抽路径和原厂 STEP 的 730 个实体通过干涉检查。

Bambu Studio 按 P1S、0.4 mm 喷嘴、0.20 mm 层高、PETG、4 道墙重开并切片。六盘均无盘级警告。五处锁止槽和首盘试件均有槽壁及锁肩桥接刀路。整机四盘估算 17 小时 35 分、503.44 g。整机第 3 盘为盘笼，单盘估算 6 小时 7 分、154.60 g。TPU 防滑垫沿用 R5 工程。

首盘导轨试件包含矩形缺口、锁止槽和落座台阶。试件带四个左侧铜套通孔及一个前板铜套座。抽盘口试件包含实际倒角和锁舌让位。两件合计估算 3 小时 5 分、49.39 g。已打印本系列外框和前底板时，可单独重打盘笼。铜套台的实物净空和首盘落座待复试。

参数源码读取正式 R5 STEP，并逐个检查 Taco V1.61 原厂实体。参考架尺寸取自用户提供的 `obj_2_架子.stl`。文件 SHA-256 为 `6e620fc0ce167d3903d5317861656aa56a21979ea2e61e1885eb1dc005ccb46f`。 [参数源码](design.py)

```sh
uv run --python 3.14 --with cadquery-ocp-novtk==8.0.1.1.0 --with numpy --with trimesh==5.2.2 --with networkx \
  python hardware/enclosure/r6/design.py
```

默认输出写入 `outputs/r6/`。

## 9025 风扇前板

9025 总成采用本版矩形入口盘笼和共用外框。风扇安装在 I/O 对面，中心位于 X0、Z84 mm。1225 版换装 9025 风扇时，可单独更换 L 形前底板。

- 设计按 **92 × 92 × 25 mm** 风扇，四孔中心距 **82.5 × 82.5 mm**。前板厚 **3.5 mm**。蜂窝改为 19 孔，单孔名义尖角对角距 14 mm。孔间筋宽 2.4 mm。
- 前板设四个 Ø4 × 3.1 mm 热熔铜套座及 Ø3.4 mm 通孔。配用长 3 mm 的 M3 铜套、四颗 M3 × 30 螺丝和 2.5 mm 垫柱。按名义尺寸，螺丝旋入 2.5 mm，尖端距内壁 1 mm。安装前核对实物孔距、风扇厚度及孔型。
- 实体、网格和装配干涉检查通过。仓库中的前板 3MF 用 Bambu Studio 独立重切。现有配置为 P1S、0.4 mm 喷嘴、PETG、0.20 mm 层高、2 道墙和 15% 填充。估时 3 小时 5 分，用料 71.71 g。切片无盘级警告。实际装配与温升待试验。

[前板 3MF](CyberMachine-r6-9025-front-base-p1s-petg.3mf) · [前板 STL](CyberMachine-r6-9025-front-base.stl) · [前板 STEP](CyberMachine-r6-9025-front-base.step) · [9025 总成 STEP](CyberMachine-r6-9025-tray-enclosure.step) · [效果图](CyberMachine-r6-9025-preview.png) · [参数源码](front_fan_9025.py) · [验证记录](fan-9025-verification.json)

## 历史设计

梯形缺口版保留先前的四盘工程、首盘试配及对比图。 [旧整机 3MF](CyberMachine-r6-tray-135-through-insert-p1s-petg.3mf) · [旧试配 3MF](CyberMachine-r6-tray-135-through-insert-first-bay-fit-p1s-petg.3mf) · [旧剖面对比](CyberMachine-r6-tray-135-through-insert-preview.png)

齐平盘笼版记录了入口上壁下切前的结构。 [齐平盘笼效果图](CyberMachine-r6-tray-135-uniform-rim-preview.png)

风道调整版采用高出台阶的锁止横梁。 [风道调整版效果图](CyberMachine-r6-tray-135-airflow-preview.png)

首版 135 mm 盘笼采用五个独立锁止座。 [首版效果图](CyberMachine-r6-tray-135-preview.png)

早期 146 mm 壳体的锁止槽剖面及整机预览。 [锁止槽剖面](CyberMachine-r6-latch-section.png) · [倒置机箱和侧锁套筒](CyberMachine-r6-preview.png) · [脚座与侧锁孔修复](CyberMachine-r6-repair.png)

2026-12-02 搁置 I/O 面的外置风扇和凸盖方案。当前 R6 采用上文的总成和壳体，风扇装在 L 形前底板。带后壁四个底座安装孔的壳体和三盘 3MF 随凸盖方案保留为历史资料。 [历史几何及切片记录](rear-fan-verification.json)

[PROTOCOL]: Update this header on change, then check AGENTS.md
