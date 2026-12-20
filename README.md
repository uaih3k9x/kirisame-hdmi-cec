# Kirisame HDMI-CEC

> 电视遥控器都拿起来了，为什么还得找键盘？

给接电视的 x86 小主机补个 HDMI-CEC。板子串在主机和电视之间，音视频直通，电视那头的 13 脚交给 XIAO，再走 USB-C 跟主机说话。

![A5 装配示意图](enclosure/Assembly.jpg)

`HOST / PC` 接主机，`TV` 接电视，USB-C 接回主机。**别插反，主机那头的 CEC 默认断开。**

XIAO RP2350 和 ESP32-C6 二选一，固件刷 [mkopec/impulse-cec](https://github.com/mkopec/impulse-cec)。

A5，44 × 24 mm，四层。已完成实板焊接，使用 HDMI 2.0 线材测试。

| 测试项目 | 实测结果 |
| --- | --- |
| 4K 60 Hz 视频直通 | 正常 |
| 4K 60 Hz HDR 视频直通 | 正常 |
| HDMI-CEC | 正常 |

外壳提供 PA12 封闭版 [底壳](enclosure/Base.stl) 和 [上盖](enclosure/Lid.stl)，各打印一件。上图为装配示意，新版外壳待实物试装。

[嘉立创 EDA 工程](hardware/Kirisame-A5.epro2) · [原理图](hardware/A5.svg) · [打板和贴片](assembly/) · [外壳打印与装配](enclosure/)

Leo204_LKY & Kirisame Co.
