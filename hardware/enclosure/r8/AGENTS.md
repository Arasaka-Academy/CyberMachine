# r8/
> L2 | Parent: /AGENTS.md

README.md 记录附件基准、I/O 避让、五金、装配顺序和验证边界。
design.py 生成圆角壳体与盖板。前后蜂窝尖顶朝上，三面外口倒角 0.4 mm。装配视图显示风扇和五个盘体量规。
oled_lid.py 复用实心盖接口，生成 OLED 窗口、49 孔蜂窝及模组试配视图。
CyberMachine-r8-io-bezel-tool.step 保存原后壁 I/O 沉框的负形，供设计源文件切除。
CyberMachine-r8-assembly.step 保存带四个脚座和四片 TPU 圆片的合盖总成。
CyberMachine-r8-shell.stl 和 CyberMachine-r8-lid.stl 保存两个独立打印网格。
CyberMachine-r8-foot.stl 保存单个带热熔铜套孔的圆锥台脚座。
CyberMachine-r8-foot-pad.stl 保存单片 Ø10 × 2 mm TPU 圆片。
CyberMachine-r8-p1s-petg.3mf 保存三盘零支撑设置。三盘分别放壳体、硬盘侧盖和四个脚座。
CyberMachine-r8-feet-p1s-tpu.3mf 保存四片 TPU 圆片的单盘工程。
CyberMachine-r8-preview.png 显示硬盘侧开口、风扇、五个盘体量规及脚垫。
CyberMachine-r8-oled-assembly.step 保存装有 OLED 蜂窝盖的整机实体。
CyberMachine-r8-oled-lid.stl 和 CyberMachine-r8-oled-lid-p1s-petg.3mf 保存外面贴板的单件盖板。
CyberMachine-r8-oled-preview.png 显示 OLED 窗口与盖板蜂窝。
oled-verification.json 记录盖板倒角、模组装配和单盘切片。
verification.json 记录导出回读、固定孔与蜂窝净距、脚座工具净空及切片结果。

[PROTOCOL]: Update this header on change, then check AGENTS.md
