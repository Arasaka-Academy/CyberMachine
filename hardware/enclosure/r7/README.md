# CyberMachine R7 方形五盘上抽机箱

[R7 横放磁吸版](horizontal.md) · [R7 横放杯头螺丝版](horizontal-screws.md) · [R7 OLED 螺丝版](horizontal-oled-direct.md) · [R7 OLED 压片版](horizontal-oled.md)

R7 的机箱外廓为 **152 × 152 × 179 mm**。四个脚垫另加约 8 mm。底板和四壁一体成型。顶盖四面各用两颗沉头螺丝，盘笼左右各用四颗沉头螺丝。

![R7 整机、内置风扇剖视图和五仓盘笼](CyberMachine-r7-preview.png)

## 结构与装配

- 壳体四壁、底板和顶盖的名义面厚均为 **4 mm**。顶盖内侧的螺钉座和盘笼限位块按功能加厚。机箱前后采用蜂窝通风，底板设下舱蜂窝。Taco V1.61 固定在底板的四个立柱上，SATA 接头朝上。
- 外壁的 16 颗螺丝统一用 **M3 × 8、90° 沉头**。壳体通孔 Ø3.4 mm，沉头口 Ø6.2 mm。按 Ø6.0 mm 头径，螺丝头名义低于外壁 0.10 mm。顶盖八个 Ø4.2 × 4.2 mm 盲孔和盘笼八个 Ø4.2 mm 通孔均配长 4 mm 的 M3 热熔铜套。
- 盘笼加宽至 **142.8 mm**，与左右各留 0.60 mm 装配间隙。每侧四孔孔距为 **75 × 90 mm**，高度 Z58/148 mm。铜套从盘笼外侧热熔压入，外端与盘笼表面齐平。每处外壁固定点在壳体和铜套座之间加一片外径至多 7 mm、厚 0.50 mm 的 M3 金属薄垫片。锁紧后螺丝名义进入铜套约 3.60 mm。
- 盘笼四壁的名义厚度为 **5 mm**。四片 **3.2 mm** 隔层分出五个独立盘位。导轨宽 16.4 mm，按 15.4 mm 托架量规预留横向总间隙 1.0 mm。每仓有前后导轨、落座台阶和 Dell 锁止槽。按 **135 mm** 闭柄长度建模，闭柄顶部距机箱顶面约 4.7 mm。
- 盘笼沿 Z 轴落到底部斜托，前向定位块和后侧名义间隙分别为 0.55 mm 和 1.125 mm。顶盖后侧插耳有独立避让口，盖内限位块距盘笼顶面 0.30 mm。
- **120 × 120 × 25 mm** 风扇装在 I/O 对侧墙内，四孔中心距 105 × 105 mm。墙内侧设四个 Ø4.1 mm 盲孔，深 3.2 mm，设计配用长 3 mm 的 M3 热熔铜套。按 25 mm 框厚，使用四颗 M3 × 30 螺丝和约 2.5 mm 的头下垫片，名义旋入 2.5 mm。风扇与盘笼间留 30.08 mm。风扇按前进后出布置，线束从风扇下沿接入主板舱。
- 底面四角保留 Ø21 × 6.4 mm 圆脚座。脚座装长 4 mm 的 M3 热熔铜套，从壳内用 M3 × 8、90° 沉头螺丝固定。Ø18.2 × 2 mm TPU 垫用双面胶贴入脚座凹槽。

先装热熔铜套，再从顶部固定脚座和风扇。主板立柱采用 Ø3.5 × 4.2 mm 底孔，配短款 M2.5 铜套及 M2.5 × 5 螺丝。将主板放到四柱上，锁紧并接好风扇线。放入空盘笼前对齐八片薄垫片，可在垫片侧边用薄胶带临时定位。先松配八颗盘笼螺丝，确认各孔对准后左右交替锁紧。再装顶盖和对应的八片薄垫片，锁紧四面螺丝，逐盘插入托架。拆盘笼前抽出全部托架，再拆顶盖和盘笼螺丝。

七组后 I/O 开口按 Taco V1.61 原厂 STEP 定位。接口前缘距外壳外表面约 5.60–6.95 mm，实物插头包胶待试配。 [原厂 STEP](../../../references/radxa-taco/radxa_taco_3d_stp_v1.61.stp)

## 打印

Bambu Studio 2.8.2.61 独立重开整机和首仓试配。使用 P1S、0.4 mm 喷嘴、PETG、0.20 mm 层高、4 道墙和纹理 PEI。壳体底面贴板，顶盖外面贴板，盘笼直立。壳体和盘笼切片含树状支撑，试装前清理导轨和锁止槽。

| 盘 | 零件 | 估时 | 估料 |
| --- | --- | ---: | ---: |
| 1 | 四壁与底板一体壳 | 14 小时 45 分 | 527.90 g |
| 2 | 上抽顶盖 | 1 小时 49 分 | 58.11 g |
| 3 | 五仓盘笼 | 10 小时 26 分 | 301.23 g |
| 4 | PETG 圆脚座 ×4 | 34 分 | 9.41 g |
| 独立试配盘 | 首仓导轨、隔层和左侧铜套孔 | 3 小时 31 分 | 96.78 g |
| 独立 TPU 盘 | TPU 防滑垫 ×4 | 18 分 | 2.68 g |

整机四盘共约 **27 小时 33 分、896.65 g PETG**。TPU 垫沿用 R5 工程，用外置料架供料。首仓试件用于核对导轨间隙、卡扣锁合与释放及铜套底孔。实际螺丝头形、热熔铜套配合、SATA 插合、装配强度和温升待实物验证。

[整机 3MF](CyberMachine-r7-p1s-petg.3mf) · [首仓试配 3MF](CyberMachine-r7-first-bay-fit-p1s-petg.3mf) · [TPU 垫 3MF](../r5/print/CyberMachine-r5-p1s-tpu-feet.3mf)

## 文件与验证

STEP 回读核对实体数量、外廓和体积。五种打印网格均为闭合单件。按原厂主板的 730 个实体和竖向 USB-C 开放壳检查干涉。顶盖插耳、盘笼、风扇和主板均通过名义竖直装卸包络检查。盘笼铜套孔距托架抽拉包络至少 11.10 mm，顶盖铜套孔至少 4.96 mm。整机及试配共五盘无盘级警告，五个锁槽和试件均有锁肩桥接刀路。

[总成 STEP](CyberMachine-r7-assembly.step) · [一体壳 STL](CyberMachine-r7-shell.stl) · [顶盖 STL](CyberMachine-r7-lid.stl) · [盘笼 STL](CyberMachine-r7-cage.stl) · [圆脚座 STL](CyberMachine-r7-foot.stl) · [首仓试件 STL](CyberMachine-r7-bay-fit.stl) · [验证记录](verification.json)

```sh
uv run --python 3.14 --with cadquery-ocp-novtk==8.0.1.1.0 --with numpy --with trimesh==5.2.2 --with networkx \
  python hardware/enclosure/r7/design.py --output work/r7/cad
python3 hardware/enclosure/r7/package.py work/r7/cad --output work/r7/slice
```

[参数 CAD](design.py) · [主板和 I/O 基准](taco.py) · [切片工程生成器](package.py)

[PROTOCOL]: Update this header on change, then check AGENTS.md
