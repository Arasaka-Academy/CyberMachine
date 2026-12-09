# CyberMachine R7 横放 OLED 前盖试配版

[四颗螺丝固定 OLED 的新版前盖](horizontal-oled-direct.md)

本前盖配合 R7 横放杯头螺丝版框体和已有五仓盘笼。前盖通过四颗 M3 × 10 杯头螺丝固定，四边限位筋插入前盖背面盲槽。前盖与后板厚 6 mm，端面外缘均做 1.2 mm × 45° 倒角。后板蜂窝外口做 0.4 mm × 45° 倒角。 [框体与五金](horizontal-screws.md)

![加厚前的 OLED 前盖安装效果与 PCB 压片](horizontal-oled/CyberMachine-r7-horizontal-oled-preview.png)

## 模组与开窗

商品图标注白光 SH1107 OLED，4 针 I²C，128 × 128 像素。模组外廓为 46 × 34 × 11 mm，可视区为 28.86 × 28.86 mm，发光区为 26.86 × 26.86 mm。

前盖开 28.2 × 28.2 mm 方窗。屏幕横向居中，窗中心距壳底 39 mm。玻璃面低于前盖正面 0.8 mm，窗框与玻璃之间预留 0.25 mm。PCB 从背面装入。四个独立压片和软垫将 PCB 边缘压在止挡上，排针侧留出接线通道。

商品图未标注发光区中心相对 PCB 的偏移、玻璃外形及准确装配厚度。试配模型按 PCB 居中、板厚 1.6 mm、PCB 正面到玻璃面 2.3 mm 建模。实物试装时测量这些尺寸，并检查压片和止挡所接触的 PCB 区域。

## 试装

1. 先将模组从前盖背面放入。确认四个止挡接触 PCB，并检查玻璃与窗框的间隙及窗口是否遮挡像素。
2. 前盖背面装四颗 M3 热熔铜套，按外径约 Ø4.2 mm、长 4 mm 选型。铜套口低于柱端约 0.1 mm。压片配四颗 M3 × 6 螺丝。各接触点放一小片绝缘软垫，设计压缩厚度约 0.5 mm。
3. 排针朝侧面布置，线束在下舱留可拔插的余量。由前盖开口方向拉开盖板后拔开接头，随后抽拉托架。

## 打印与验证

P1S、0.4 mm 喷嘴、PETG、0.20 mm 层高、4 道墙。一盘包含前盖一件和压片四件。Bambu Studio 2.8.2.61 已独立重开和切片，软件估时约 2 小时 41 分、耗料 87.87 g，未生成支撑。

总成 STEP 已回读。量规与前盖、盘笼、托架和风扇通过数字干涉检查。按 20 mm 深的模组接线包络，距盘笼 3.075 mm、底扇 17.7 mm、闭合托架 7.475 mm。换装后通风经机箱底部和背部，前盖减少 34.61 cm² 名义开孔面积。屏幕实物配合、插头余量与整机温升待测。

总成采用底扇居中沉头通孔框体。需要补打框体时，选杯头螺丝版两盘工程的第 1 盘。 [框体打印工程](horizontal-screws/CyberMachine-r7-horizontal-screws-p1s-petg.3mf)

[试配 3MF](horizontal-oled/CyberMachine-r7-horizontal-oled-fit-p1s-petg.3mf) · [总成 STEP](horizontal-oled/CyberMachine-r7-horizontal-oled-assembly.step) · [前盖 STL](horizontal-oled/CyberMachine-r7-horizontal-oled-lid.stl) · [压片 STL](horizontal-oled/CyberMachine-r7-horizontal-oled-pcb-clamp.stl) · [验证记录](horizontal-oled/verification.json)

```sh
uv run --python 3.14 --with cadquery-ocp-novtk==8.0.1.1.0 --with numpy --with trimesh==5.2.2 --with networkx \
  python hardware/enclosure/r7/horizontal_oled.py --output outputs/r7-horizontal-oled --slice
```

[参数 CAD](horizontal_oled.py)

[PROTOCOL]: Update this header on change, then check AGENTS.md
