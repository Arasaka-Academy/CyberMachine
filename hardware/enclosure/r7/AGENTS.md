# r7/
> L2 | Parent: /AGENTS.md

README.md 记录尺寸、装配顺序、五金和逐盘估算。
design.py 以 SATA 为基准生成竖放版，提供共用导轨、锁槽和沉头固定几何。轴向行程参数供横放试配使用。
horizontal.py 生成横放壳和前盖基体。支持原安装台和可定位的平后板，随主板和后板调整 I/O 与底扇。
horizontal_oled.py 生成 OLED 压片版，并校核各版屏幕深度的装配净空。
horizontal_oled_direct.py 生成 6 mm 倒角四角沉头前盖、加厚窗框和带 0.4 mm 外口倒角的盘笼前蜂窝。屏幕用四颗 M2 螺丝固定。
horizontal_sata_trial.py 根据托架止挡试装反馈生成横放版五仓盘笼和可固定的首仓试件。
horizontal_flat_rear.py 以已有盘笼止挡定位主板，生成 18 mm 铜柱直装外壳与单盘 3MF。
taco.py 将原厂 STEP 的主板、固定孔和 I/O 投入同一坐标系。
package.py 生成 P1S 整机、试配、螺丝前盖及脚座换装工程，并重切 PETG 和 TPU 各盘。
horizontal.md 记录横放磁吸版的外廓、五金、装配和验证。horizontal/ 保存对应交付文件。
horizontal-screws.md 记录横放杯头螺丝版的前盖接合与换装流程。horizontal-screws/ 保存对应交付文件。
horizontal-oled.md 记录 OLED 压片版试配。horizontal-oled/ 保存模型。
horizontal-oled-direct.md 记录 OLED 螺丝版试配。horizontal-oled-direct/ 保存模型。
horizontal-flat-rear/ 保存平后板换装外壳、验证总成、单盘 3MF 和报告。
CyberMachine-r7-assembly.step 保存壳体、顶盖、盘笼、脚座、沉头螺丝及铜套量规。
CyberMachine-r7-shell.stl、CyberMachine-r7-lid.stl、CyberMachine-r7-cage.stl 保存三个主体打印网格。
CyberMachine-r7-foot.stl 保存与 TPU 垫配合的圆脚座网格。
CyberMachine-r7-bay-fit.stl 保存首仓导轨、隔层和锁止槽试件。
CyberMachine-r7-p1s-petg.3mf 保存整机四盘。
CyberMachine-r7-first-bay-fit-p1s-petg.3mf 保存首仓试配盘。
CyberMachine-r7-preview.png 显示装机、内置风扇剖视和五仓盘笼。
verification.json 记录沉头和铜套净空、网格、切片和锁肩刀路。

[PROTOCOL]: Update this header on change, then check AGENTS.md
