# CyberMachine R7 横放杯头螺丝版

I/O 朝上，五个 Dell 托架从正面抽拉。壳体和前盖合装为 **152 × 191 × 152 mm（宽 × 深 × 高）**。计入杯头后深 192.8 mm。装上背部 1225 风扇和脚垫后，外廓约为 **152 × 217.8 × 168 mm**。

[沿用本框体的 1.5 寸 OLED 螺丝版前盖](horizontal-oled-direct.md)

![加厚前的装机效果、盘笼和框口铜套](horizontal-screws/CyberMachine-r7-horizontal-screws-preview.png)

![后板蜂窝外口 0.4 mm 倒角](horizontal/CyberMachine-r7-horizontal-rear-bevel-04.png)

## 前盖与五金

| 部位 | 规格 |
| --- | --- |
| 前盖 | 6 mm 厚，前盖与后板外缘均做 1.2 mm × 45° 倒角，四壁厚 4 mm。19 个蜂窝通风孔，外口做 0.4 mm × 45° 倒角，最小外侧筋宽 1.6 mm。名义开孔面积 34.61 cm² |
| 后板蜂窝 | 37 个蜂窝孔外口做 0.4 mm × 45° 倒角。孔间筋宽 2.4 mm，外口最小筋宽 1.6 mm |
| 主板铜柱 | 四个 Ø9 × 5 mm 安装台配 18 mm 铜柱。各台设 Ø2.9 mm 沉头通孔 |
| 杯头螺丝 | 4 颗黑色 M3 × 10 内六角杯头，ISO 4762。长度从头下承压面量起。配 2.5 mm 内六角扳手 |
| 前盖通孔 | 四孔中心距 140 × 140 mm。孔径 Ø3.9 mm，头部圆沉孔 Ø6.6 × 1.2 mm。头下剩余 4.8 mm 厚，杯头高出正面约 1.8 mm |
| 框体铜套 | 4 颗 M3 热熔铜套，按外径约 Ø4.2 mm、长 4 mm 建模。框体座孔深 4.5 mm，带导入角。将铜套口压至框口接合面下 0.2 mm |
| 螺丝尾部 | 座孔底部接 Ø3.4 mm 避让孔，距框口接合面总深 6.0 mm。螺丝尖端距盲孔底名义余量 0.8 mm |
| 定位与承压 | 框口四边限位筋插入前盖背面盲槽。四角铜套座保留至少 1.6 mm 孔侧和孔底实料 |
| 底面风扇 | 四个 Ø4.5 mm 孔贯穿 4 mm 壳底，孔距 105 × 105 mm。底扇中心距后外表面 92.5 mm，框体底面前后各留 32.5 mm。外侧设 Ø8.4 mm、90° 沉头口，在风扇内侧用螺母对锁 |

## 装配

1. 将四颗前盖铜套从框体正面沿螺丝轴向热熔压入。让铜套冷却，再穿入螺丝确认螺纹畅通。
2. 按横放版顺序安装主板、底扇、脚座和五仓盘笼。已有横放版盘笼、脚座、薄垫片及盘笼侧壁沉头螺丝可沿用。 [横放版装配说明](horizontal.md)
3. 将前盖盲槽对准框口四条限位筋。先将四颗杯头各旋入几圈，再对角拧紧。拆下四颗杯头并沿抽盘轴取下前盖，即可抽拉托架。

## 打印与验证

两盘工程使用 P1S、0.4 mm 喷嘴、PETG、0.20 mm 层高及 4 道墙。框体背板贴打印板，使用树状支撑。前盖外表面贴板，无需支撑。

| 盘 | 零件 | 软件估时 | PETG |
| --- | --- | ---: | ---: |
| 1 | 一体框体 | 14 小时 55 分 | 552.71 g |
| 2 | 杯头螺丝蜂窝前盖 | 2 小时 32 分 | 81.54 g |
| 合计 | | 17 小时 27 分 | 634.25 g |

总成 STEP 已回读。框体和前盖 STL 均为闭合单件。盘笼、首仓试件及脚座 STL 与横放版逐字节一致。框口四角距盘笼装入包络的最小名义净空为 0.513 mm。Bambu Studio 2.8.2.61 独立重开工程并切片，两盘均无盘级警告。实物铜套配合和锁紧强度待试装。

[两盘 3MF](horizontal-screws/CyberMachine-r7-horizontal-screws-p1s-petg.3mf) · [总成 STEP](horizontal-screws/CyberMachine-r7-horizontal-screws-assembly.step) · [框体 STL](horizontal-screws/CyberMachine-r7-horizontal-screws-shell.stl) · [前盖 STL](horizontal-screws/CyberMachine-r7-horizontal-screws-lid.stl) · [验证记录](horizontal-screws/verification.json)

```sh
uv run --python 3.14 --with cadquery-ocp-novtk==8.0.1.1.0 --with numpy --with trimesh==5.2.2 --with networkx \
  python hardware/enclosure/r7/horizontal.py --screws --output outputs/r7-horizontal-screws
python3 hardware/enclosure/r7/package.py outputs/r7-horizontal-screws --horizontal-screws
```

[参数 CAD](horizontal.py) · [3MF 生成器](package.py)

[PROTOCOL]: Update this header on change, then check AGENTS.md
