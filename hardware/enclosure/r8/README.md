# CyberMachine R8 方形一体机箱

R8 基于用户提供的 `radxa-taco-case.stl` 和 `radxa-taco-case-front-panel.stl`。附件与 danherbert 发布的同名文件字节一致。衍生设计沿用原作的 Creative Commons Attribution-ShareAlike 许可。 [原作](https://www.thingiverse.com/thing:7364694) · [原许可声明](../r5/LICENSE.txt)

![R8 硬盘侧开盖、五个盘体量规和内置风扇](CyberMachine-r8-preview.png)

## 结构与基准

| 项目 | R8 |
| --- | --- |
| 外廓 | 机箱 148 × 148 × 138 mm。装脚垫后名义总高 147.2 mm |
| 内部 | 140 × 140 × 128 mm，四壁名义厚 4 mm，主板侧底板和硬盘侧盖各厚 5 mm |
| 竖向圆角 | 四角外侧 R6、内侧 R2，两弧同心。盖板外角 R5.8，沿壳外缘内收 0.2 mm |
| 水平外沿圆角 | 上盖顶面四边连续 R1.2。机箱底面四边连续 R0.5，保留脚座整个贴合面 |
| 主板 | Taco V1.61，四根 18 mm 铜柱直装，移除原塑料限位 |
| 风扇 | 120 × 120 × 25 mm，直接贴合 I/O 对面的一体前壁平面，由四颗贯通螺丝对锁 |
| 蜂窝 | 前壁和 I/O 后壁各 19 个尖顶朝上的蜂窝孔。两阵同尺寸、同高度。底板 19 孔居中 |
| 检修 | 朝 SATA 和硬盘的面开口。四角用 45° 三角座、M3 热熔铜套和沉头螺丝锁盖 |
| 脚垫 | 四个圆锥台脚座，贴壳端 Ø19 mm，接地端 Ø10 mm，高 7 mm。各贴一片 Ø10 × 2 mm TPU |

原壳外高 130 mm，包含 2 mm 底面。将原底面换成 5 mm 硬盘侧盖，再增设 5 mm 主板侧底板。外高为 130 − 2 + 5 + 5 = 138 mm。

沿 I/O 的对侧增加深度。将原件绕 Y 旋转 180° 后平移至底板贴地。底板内面为 Z5，铜柱与 PCB 接触面为 Z23。保留原 I/O 后壁外表面、各个开口的高度和按钮中心。加宽后的壳体内侧给 PCB 后沿及接口外壳做局部避让。HDMI 口的局部两侧增加让位。按钮沉框内增加 0.55 mm 圆形加强圈，保留 Ø4 mm 开孔。

原独立前板与底板、侧壁合为单件。原 LED 窗和前板连接孔随风扇前壁重做取消。三面蜂窝外口均做 0.4 mm × 45° 倒角。外口最小筋宽 1.6 mm，喉口筋宽 2.4 mm，六边形孔内的圆角为 R0.4。前后喉口尖点名义宽 12 mm，底板喉口尖点宽 11 mm。底板四角设实料区，安装时保持底板蜂窝与承托面之间有进风空间。

底板蜂窝外口距最近的主板沉头孔 24.12 mm。按 Ø5.5 mm 铜柱底面量规，内侧最小净距为 24.37 mm。

## 五金与装配

| 位置 | 五金和配合 |
| --- | --- |
| 主板 | 4 根 18 mm M2.5 铜柱。底板通孔 Ø2.8 mm、沉头口 Ø5.2 mm，使用 M2.5 × 8 沉头螺丝固定母牙端。主板侧用铜柱配套螺丝 |
| 风扇 | 孔距 105 × 105 mm，四个 Ø4.5 mm 通孔，外侧 Ø8.4 mm、90° 沉头。按 M4 对锁件留孔。对锁件按 29 mm 夹持厚度核对 |
| 硬盘侧盖 | 4 个配 Ø4.2 mm 底孔的 4 mm 长 M3 热熔铜套。使用 M3 × 8、90° 沉头螺丝。盖板 Ø3.4 mm 通孔、Ø6.2 mm 沉头口 |
| 脚座 | 4 个长 4 mm 的 M3 热熔铜套。脚座盲孔 Ø4.2 × 4.5 mm。底板通孔 Ø3.4 mm，内侧沉头口 Ø6.2 mm、90°。使用 M3 × 8 沉头螺丝 |

从脚座大端压入热熔铜套，使铜套端面齐平。将 TPU 圆片用约 0.2 mm 厚的双面胶贴在小端。将脚座贴住机箱外底面，再从机箱内部拧入四颗沉头螺丝。

装硬盘侧盖铜套和底板铜柱。风扇从硬盘侧开口沿前壁垂直装入。风扇框贴紧前壁内侧平面。沉头螺丝从前壁外侧穿入，在风扇内侧对锁。开口的两个前角略作让位，保留盖板铜套座。主板从开口放入，横移使接口进入后壁，再固定到铜柱。安装盘体支架与硬盘后，用四颗沉头螺丝锁盖。

## 文件与验证

- [CAD 源码](design.py) · [实心盖总成 STEP](CyberMachine-r8-assembly.step) · [一体壳 STL](CyberMachine-r8-shell.stl) · [实心盖 STL](CyberMachine-r8-lid.stl) · [脚座 STL](CyberMachine-r8-foot.stl) · [TPU 圆片 STL](CyberMachine-r8-foot-pad.stl)
- [P1S PETG 三盘 3MF](CyberMachine-r8-p1s-petg.3mf) · [P1S TPU 圆片 3MF](CyberMachine-r8-feet-p1s-tpu.3mf)
- 以原厂 V1.61 STEP 校核主板与后壁。用 1225 风扇及五个 7 mm 厚硬盘量规核对移动包络。盘尾距盖内面约 1.25 mm，基于 100.45 mm 盘长和 2.30 mm 试插深度。盘体支架沿用实际装机件，其尺寸、SATA 插深、铜套公差和散热需实物验证。 [原厂 STEP](../../../references/radxa-taco/radxa_taco_3d_stp_v1.61.stp) · [R7 试插基准](../r7/horizontal-oled-direct.md#sata-盘笼试配)
- P1S、0.4 mm 喷嘴、0.20 mm 层高、4 道墙。PETG 壳体底板贴板，三盘均关闭支撑。盖板平放。脚座以小端贴板，盲孔朝上。TPU 圆片平放，使用 TPU 工程。 [验证记录](verification.json)

正六边形尖顶上缘与层面成 30°。无支撑切片保留少量蜂窝尖顶桥接。后壁 I/O 方孔的最大几何跨距为 16.15 mm。蜂窝和 I/O 的实物成型待验证。

## OLED 蜂窝盖板

实心盖与 OLED 蜂窝盖均厚 5 mm。两种盖板用同一组四角沉头螺丝换装。

OLED 窗中心左右居中，距风扇侧外壁 48.8 mm。窗口为 28.2 × 28.2 mm，背面 PCB 槽为 47 × 35 mm。四个 M2 自攻盲孔沿用 R7 的试配孔距 41.4 × 29.4 mm。PCB 孔距和玻璃偏移以实物为准。 [R7 模组尺寸](../r7/horizontal-oled-direct.md)

窗口朝硬盘的一侧排 11 列，共 49 个蜂窝孔。孔尖点宽 12 mm，与前后壁规格一致。外口采用 0.4 mm × 45° 倒角。外口最小筋宽 1.6 mm，喉口最小筋宽 2.4 mm。蜂窝外口距 PCB 槽至少 6.02 mm。

按 R7 的 20 mm 接线包络校核。模组与风扇、硬盘各有约 2.28 mm 净距。盖板带模组垂直提起 45 mm 无干涉。OLED 盖板外面贴板，PCB 槽朝上，单盘 PETG 切片无支撑。

[OLED 盖板 CAD](oled_lid.py) · [装配预览](CyberMachine-r8-oled-preview.png) · [总成 STEP](CyberMachine-r8-oled-assembly.step) · [盖板 STL](CyberMachine-r8-oled-lid.stl) · [盖板单盘 3MF](CyberMachine-r8-oled-lid-p1s-petg.3mf) · [OLED 验证记录](oled-verification.json)

运行 `cad run hardware/enclosure/r8/design.py` 打开合盖和装配两种视图。I/O 沉框负形从原 FreeCAD 工程的 `Pocket` 与 `Fillet` 两个实体作差提取。矩形端口与按钮孔取自 `Sketch003`。

[PROTOCOL]: Update this header on change, then check AGENTS.md
