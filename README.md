# Kirisame HDMI-CEC · A5

为 x86 迷你主机增加 USB-CEC 功能的 HDMI 直通载板。主机接 HOST / PC，电视接 TV，XIAO 的 USB-C 接主机。仅电视端 CEC 接到 XIAO D3，主机侧 CEC 默认断开。

![外壳及装配示意](enclosure/Assembly.jpg)

**首板验证阶段。** 设计目标为 4K60 HDR，实际链路、HDCP、USB 掉电行为和外壳配合尚未验证。3D 预览使用近似连接器和模块模型，选料以 BOM 为准。

## 文件

- [嘉立创 EDA 专业版工程](hardware/Kirisame-A5.epro2) · [原理图预览](hardware/A5.svg) · [板卡外观](docs/board.jpg)
- [双面 SMT 询价及装配说明](assembly/README.md) · [Gerber](assembly/A5-Pilot-Gerber.zip) · [BOM](assembly/A5-BOM.csv) · [CPL](assembly/A5-CPL.csv)
- [外壳与打印说明](enclosure/README.md) · [封闭盖](enclosure/A5-Closed.3mf) · [检修盖](enclosure/A5-Window.3mf)

## 硬件

44 × 24 mm，四层，目标叠层 JLC04161H-3313，L2 和 L3 均为地。压合顺序为 GTL、G1、G2、GBL。投板前核对物理叠层和 100 Ω 差分阻抗。板厂条件以实际订单为准。

HDMI 母座为 Molex 2086581001。R1 和 R3 默认空焊，XIAO 回流后手焊。PCB 无螺孔，外壳四角螺钉配合板边托台固定。底层丝印文字关闭额外镜像。

工程来自嘉立创 EDA 专业版 4.1.128，已清理导出文件中作者账号字段。生产文件含手焊及空焊位钢网调整，重新导出时请复核。归档工程的物理叠层在导入后需重新确认。

## 固件

使用上游 [mkopec/impulse-cec](https://github.com/mkopec/impulse-cec) 的 XIAO RP2350 或 XIAO ESP32-C6 构建，分别对应 GPIO5、GPIO21。固件单独获取，遵循上游许可。

板上署名为 Leo204_LKY & Kirisame Co.
