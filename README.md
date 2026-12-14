# Kirisame HDMI-CEC

> 电视遥控器都拿起来了，为什么还得找键盘？

给接电视的 x86 小主机补个 HDMI-CEC。板子串在主机和电视之间，音视频直通，电视那头的 13 脚交给 XIAO，再走 USB-C 跟主机说话。

![A5 装配效果图](enclosure/Assembly.jpg)

`HOST / PC` 接主机，`TV` 接电视，USB-C 接回主机。**别插反，主机那头的 CEC 默认断开。**

XIAO RP2350 和 ESP32-C6 二选一，固件刷 [mkopec/impulse-cec](https://github.com/mkopec/impulse-cec)。

A5，44 × 24 mm，四层。4K60 HDR 和外壳都还等实物验证。

[嘉立创 EDA 工程](hardware/Kirisame-A5.epro2) · [原理图](hardware/A5.svg) · [打板和贴片](assembly/) · [打印外壳](enclosure/)

Leo204_LKY & Kirisame Co.
