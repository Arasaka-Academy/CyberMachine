# r6/
> L2 | Parent: /AGENTS.md

README.md：135 mm 托架的装配基准、锁止、首盘试配与前置风扇位置。
design.py：设计盘笼矩形入口与八个铜套通孔，校验铜套台净空、锁止和抽拉。
CyberMachine-r6-tray-enclosure.step：壳体、套筒、脚座与五盘包络总成。
CyberMachine-r6-sleeve.step：左右各四孔、五盘各一处锁止槽的套筒实体。
CyberMachine-r6-shell.stl、CyberMachine-r6-front-base.stl：倒置壳体与前底板打印网格。
CyberMachine-r6-sleeve.stl：带矩形入口与五处锁止槽的盘笼打印网格。
CyberMachine-r6-single-bay.stl、CyberMachine-r6-first-bay-opening.stl：首盘导轨、左侧铜套座和抽盘口试配网格。
CyberMachine-r6-tray-135-rectangular-entry-p1s-petg.3mf：矩形入口盘笼版四盘打印工程。
CyberMachine-r6-tray-135-rectangular-entry-first-bay-fit-p1s-petg.3mf：矩形入口及抽盘口的两盘试配工程。
CyberMachine-r6-tray-135-rectangular-entry-preview.png：顶部缺口对比及底部铜套台间隙剖面。
verification.json：顶部缺口变更范围、铜套台前抽净空、锁止量规、通风投影和切片结果。

## 9025 风扇前板

front_fan_9025.py：读取 R6 总成 STEP，重做蜂窝与 82.5 mm 风扇孔位，校验装配界面。
CyberMachine-r6-9025-front-base.step、CyberMachine-r6-9025-front-base.stl：9025 前板实体与打印网格。
CyberMachine-r6-9025-tray-enclosure.step：换装 9025 前板的 R6 总成。
CyberMachine-r6-9025-front-base-p1s-petg.3mf：9025 前板单盘打印工程。
CyberMachine-r6-9025-preview.png：9025 前板装机效果图。
fan-9025-verification.json：孔位、蜂窝、网格及单盘切片结果。

## 早期版

CyberMachine-r6-tray-135-through-insert-p1s-petg.3mf、CyberMachine-r6-tray-135-through-insert-first-bay-fit-p1s-petg.3mf：梯形缺口版的整机与试配工程。
CyberMachine-r6-tray-135-through-insert-preview.png：梯形缺口版盘笼入口与铜套孔的对比图。
CyberMachine-r6-tray-135-uniform-rim-p1s-petg.3mf、CyberMachine-r6-tray-135-uniform-rim-first-bay-fit-p1s-petg.3mf：齐平盘笼版的整机与试配工程。
CyberMachine-r6-tray-135-uniform-rim-preview.png：齐平盘笼版渲染。
CyberMachine-r6-tray-135-airflow-p1s-petg.3mf、CyberMachine-r6-tray-135-airflow-first-bay-fit-p1s-petg.3mf：高横梁版的整机与试配工程。
CyberMachine-r6-tray-135-airflow-preview.png：高横梁版渲染。
CyberMachine-r6-tray-135-p1s-petg.3mf、CyberMachine-r6-tray-135-first-bay-fit-p1s-petg.3mf：首版 135 mm 五凸座的整机与试配工程。
CyberMachine-r6-tray-135-preview.png：首版 135 mm 五凸座渲染。
CyberMachine-r6-latch-p1s-petg.3mf、CyberMachine-r6-latch-first-bay-fit-p1s-petg.3mf：146 mm 壳体版的打印与试配工程。
CyberMachine-r6-latch-section.png：146 mm 壳体版的锁止槽剖面与两种锁舌量规姿态。
CyberMachine-r6-preview.png：锁止槽改版前的五盘落座与单盘上抽渲染。
CyberMachine-r6-repair.png：脚座位置和侧锁孔的修复对比图。

## 搁置的 I/O 面风扇方案

rear_fan.py：生成后壁开孔壳体、风扇底座和凸盖，校验五金与拆装净空。
CyberMachine-r6-rear-fan-assembly.step：带后置 1225 风扇量规、底座和独立凸盖的机箱总成。
CyberMachine-r6-rear-fan-shroud.step：两侧敞开的蜂窝凸盖实体。
CyberMachine-r6-rear-fan-shell.stl：预开四个后置风扇底座安装孔的壳体。
CyberMachine-r6-rear-fan-mount.stl：风扇和凸盖的共用安装底座。
CyberMachine-r6-rear-fan-shroud.stl：蜂窝面朝下的凸盖打印网格。
CyberMachine-r6-rear-fan-detachable-p1s-petg.3mf：新版壳体、底座和凸盖的三盘打印工程。
CyberMachine-r6-rear-fan-installed.png：机箱装好风扇凸盖的渲染图。
CyberMachine-r6-rear-fan-service.png：风扇留在底座、凸盖向后取下的渲染图。
rear-fan-verification.json：几何净空、拆罩包络、网格和三盘切片结果。

[PROTOCOL]: Update this header on change, then check AGENTS.md
