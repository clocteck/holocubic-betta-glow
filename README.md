# 幻彩斗鱼 · Betta Glow 0.3.2

由 claude 制作的 HoloCubic ESP32-S3 320×240 前台应用。五种半月斗鱼配色可选，支持投喂和本地声音检测。

![孔雀鎏金、琥珀暮紫和月光极冰的动画帧](preview.png)

## 安装和操作

将 `package/` 内的文件原样复制到 SD 卡的应用目录，例如 `/sd/apps/holocubic-betta-glow/`，然后在启动器重新扫描。更新时先退出应用，保留已有的 `settings.json`。

- 首次启动及切换配色时，进度条显示当前鱼的 168 帧加载进度。仅缓存当前配色，像素数据约占 3.35 MB。
- 短按机身 HOME 或用网页投喂。每次 1–8 粒。声控默认中档，可在网页关闭或调整。麦克风在设备本地计算音量，不保存或上传录音。
- 长按机身 HOME，或按 HID Pad 手柄的 SELECT / HOME 返回启动器。
- 网页提供简体中文、繁体中文、英语和日语。可在页面内单独切换语言。

## 性能与验证

0.3.2 在启动和换色时顺序读取 RGB565 横条，省略纯黑边缘，保留原始像素。设备不需要 zlib 解压。每个方向包含 36 帧直游和 48 帧转身。直游时鱼尾、胸鳍和尾鳍褶皱按同一周期回到起点。转身时按投影后的骨骼移动距离安排采样，尾尖移动越快的地方分配越多帧。正常游动只取缓存。打开应用路由下的 `state` 可以查看载入耗时 `load_ms`、最近采样帧率 `fps`、本次配色超过 55 ms 的帧间隔次数 `late` 和最大间隔 `max_ms`。

本地验证需要 Python 3、NumPy、lupa（Lua 5.4）和 Node.js。从仓库根目录运行以下命令。

```sh
python src/test_release.py
python src/test_motion.py
node src/test_pages.cjs
cd package
python ../src/test_swim.py
python ../src/test_runtime.py
```

`src/variants.py` 使用 NumPy 和 Pillow 从构建中间帧生成三种新配色，随后将三维渲染的原始帧编码为无损横条。重建原始素材可运行 `src/build.py`，另需 Chrome、npm 和 OpenCV。无需重建即可安装。

载入时间取决于 SD 卡和系统负载。商店详情、实体按键和手柄、后台音频服务的抢占与恢复仍需手动测试。

## 开源来源

鱼体、骨骼和渲染使用 Chase Lean 的 [Deskworlds / Bettascape](https://github.com/chaseleantj/deskworlds/tree/6c0676c400026191ac5aa0d95ca3976239c7658c/scenes/bettascape)，保留[原始 MIT 许可](package/LICENSE)。应用将渲染姿势打包为 RGB565 帧，在设备上控制游动与投喂。
