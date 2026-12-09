# CyberMachine R7 OLED 沉头蜂窝前盖

前盖与一体后板厚 6 mm，前后端面外缘均做 1.2 mm × 45° 倒角。前后板蜂窝外口均做 0.4 mm × 45° 倒角。四壁厚 4 mm，整机本体为 152 × 191 × 152 mm。

屏幕横向居中，窗中心距壳底 39 mm。窗口为 28.2 × 28.2 mm。玻璃面向内移 0.95 mm，低于盖板正面 1.75 mm。窗框薄边由 0.55 mm 加厚至 1.50 mm，玻璃与窗框留 0.25 mm 轴向间隙。

![OLED 沉头蜂窝前盖装机效果图](horizontal-oled-direct/CyberMachine-r7-horizontal-oled-direct-preview.png)

[蜂窝倒角局部特写](horizontal-oled-direct/CyberMachine-r7-horizontal-oled-direct-honeycomb-detail.png)

前盖用四颗 M3 × 10、90° 沉头螺丝锁到原框体铜套上。四孔中心距 140 × 140 mm，通孔 Ø3.9 mm，沉头口 Ø6.2 mm。以 Ø6.0 mm 螺丝头校核，头部名义低于正面 0.10 mm，旋入铜套 3.90 mm。螺丝长度含头。 [框体与铜套](horizontal-screws.md)

硬盘笼正前方的矩形通风区约为 123.46 × 75.15 mm（外口范围）。60 个六边孔沿 11 列交错排列。单孔采用壳底同款规格，对角宽 12 mm，孔间筋宽 2.4 mm，倒角后最小外侧筋宽 1.6 mm。前盖名义通风面积为 56.09 cm²。

## 模组安装

将白光 4 针 SH1107 OLED 从前盖背面放入。让 PCB 四角贴住一体螺丝座。用四颗 M2 × 4 塑料自攻螺丝穿过 PCB 安装孔，拧入前盖盲孔。四角轻拧至 PCB 贴合。线束从排针侧引入下舱，留出拆盖拔插余量。

试配模型按商品图估算孔距为 41.4 × 29.4 mm，安装孔径约 2.3 mm。PCB 厚度暂按 1.6 mm。盲孔名义为 Ø1.65 × 2.7 mm，螺丝伸入塑料 2.4 mm，距孔底 0.3 mm。盲孔底至前盖表面留 1.35 mm 实料。实物到手后核对四孔中心距、板厚、焊盘和玻璃位置，再确定螺丝规格。

## 打印与验证

P1S 试配盘只含前盖一件。采用 0.4 mm 喷嘴、PETG、0.20 mm 层高和 4 道墙。Bambu Studio 重开后切片无警告，未生成支撑。软件估算约 2 小时 41 分、77.30 g。

总成采用底扇居中沉头通孔框体。需要补打框体时，选横放螺丝版两盘工程的第 1 盘。 [框体打印工程](horizontal-screws/CyberMachine-r7-horizontal-screws-p1s-petg.3mf)

STEP 回读与装配干涉检查通过。屏幕和接线包络距盘笼、底扇和闭合托架的最小名义净空分别为 3.08、16.75 和 7.48 mm。实物孔位、锁紧强度与整机温升待测。

## SATA 盘笼试配

实装发现托架到达导轨止挡时，硬盘 SATA 端距原厂插槽入口约 4.20 mm。试配件把十个导轨止挡、五个锁槽及把手让位同步向主板方向延伸 6.50 mm。按实物齐平基准估算，插片尖端越过槽口约 2.30 mm。此值用于试插。实际插合深度和锁舌位置以实物为准。

首仓试件保留靠该仓的四个侧面热熔铜套孔。装在具有 5 mm 安装台的框体上，配 18 mm 铜柱。在断电状态下对照裸盘自然插到底的位置，检查托架插入深度和闭柄锁止。确认后再上电验盘。

以下命令生成试配 STL、STEP 与校核记录至 `outputs/r7-sata-trial/`。 [参数 CAD](horizontal_sata_trial.py)

```sh
uv run --python 3.14 --with cadquery-ocp-novtk==8.0.1.1.0 --with numpy --with trimesh==5.2.2 --with networkx \
  python hardware/enclosure/r7/horizontal_sata_trial.py
```

[试配 3MF](horizontal-oled-direct/CyberMachine-r7-horizontal-oled-direct-fit-p1s-petg.3mf) · [前盖 STL](horizontal-oled-direct/CyberMachine-r7-horizontal-oled-direct-lid.stl) · [总成 STEP](horizontal-oled-direct/CyberMachine-r7-horizontal-oled-direct-assembly.step) · [验证记录](horizontal-oled-direct/verification.json)

```sh
uv run --python 3.14 --with cadquery-ocp-novtk==8.0.1.1.0 --with numpy --with trimesh==5.2.2 --with networkx \
  python hardware/enclosure/r7/horizontal_oled_direct.py --output outputs/r7-horizontal-oled-direct --slice
```

[参数 CAD](horizontal_oled_direct.py)

## 平后板换装壳体

沿用原五仓盘笼、八颗侧壁沉头螺丝和 OLED 前盖。取下盘笼后，从后板外侧穿入四颗沉头螺丝，将 18 mm 铜柱直接锁在 6 mm 平后板内面，再从抽盘面装主板。主板贴合面距后板外面 24 mm。

后板整体向盘笼方向移 11.50 mm。主板随之比凸台版向盘笼靠近 6.50 mm。七组 I/O 开口跟随主板移位。底面 1225 风扇按新外廓居中，沿用沉头通孔对锁。合上前盖后，外廓为 152 × 179.50 × 152 mm（宽 × 深 × 高）。

按实物硬盘 SATA 端与原止挡齐平计算，五仓均预计越过槽口 2.30 mm，距 CAD 槽底 1.70 mm。已检查原厂主板、I/O 量规、盘笼抽拉和紧固件。USB-A 开口后缘距后板内面 0.51 mm。实际插片横向对位、啮合深度和闭柄锁止仍需实装。

外壳单盘采用 P1S、0.4 mm 喷嘴、0.20 mm 层高和 4 道墙。Bambu Studio 独立重开切片无盘级警告，软件估算约 14 小时 2 分、519.89 g PETG。

[外壳单件 3MF](horizontal-flat-rear/CyberMachine-r7-horizontal-flat-rear-shell-p1s-petg.3mf) · [外壳 STL](horizontal-flat-rear/CyberMachine-r7-horizontal-flat-rear-shell.stl) · [外壳 STEP](horizontal-flat-rear/CyberMachine-r7-horizontal-flat-rear-shell.step) · [装配 STEP](horizontal-flat-rear/CyberMachine-r7-horizontal-flat-rear-assembly.step) · [几何报告](horizontal-flat-rear/geometry-verification.json) · [切片报告](horizontal-flat-rear/slice-verification.json)

```sh
uv run --python 3.14 --with cadquery-ocp-novtk==8.0.1.1.0 --with numpy --with trimesh==5.2.2 --with networkx \
  python hardware/enclosure/r7/horizontal_flat_rear.py --slice
```

[参数 CAD](horizontal_flat_rear.py)

[PROTOCOL]: Update this header on change, then check AGENTS.md
