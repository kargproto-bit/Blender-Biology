# F01 实验室玻璃发酵罐

用 Blender Python 从空场景生成台式玻璃发酵罐，以及一段 5 秒的循环展示动画。罐体刻度、液体和气泡仅作视觉示意。气泡由关键帧驱动，未进行流体仿真。

## 生成可编辑工程

已在 Blender 5.3 上测试。进入 `Bioengineering/Fermentation/Lab-Fermenter` 目录运行以下命令。若 Blender 未加入 PATH，请将 `blender` 换成本机可执行文件路径。脚本只在后台模式运行，不依赖 MCP、外部模型或贴图。再次运行前请另存对生成文件所做的修改。

```sh
blender -b --factory-startup --python-exit-code 1 -P src/model.py -P src/animate.py
```

- `src/model.py` 生成 `outputs/Fermenter.blend`，包含 8 个集合和 283 个对象。
- `src/animate.py` 读取静态工程并生成 `outputs/Fermenter-Animated.blend`。打开动画工程后按空格播放。视口中隐藏了 Glass vessel 和 Sample，最终渲染会显示它们。

## 渲染与导出

动画为 640 × 800，24 帧/秒。第 121 帧用于闭合循环，导出第 1–120 帧。只想检查第一帧时，将第二条命令的 `-a` 改为 `-f 1`。最后一步需要支持 libx264 的 FFmpeg。

```sh
blender -b outputs/Fermenter.blend -f 1
blender -b outputs/Fermenter-Animated.blend -a
ffmpeg -n -framerate 24 -start_number 1 -i outputs/frames/f%04d.png -frames:v 120 -vf "format=yuv444p,split[a][b];[a]median=radius=1[m];[m][b]blend=all_expr=0.55*A+0.45*B,hqdn3d=3:3:2:2,unsharp=5:5:0.3,format=yuv420p" -c:v libx264 -crf 15 -movflags +faststart outputs/Fermenter.mp4
```

工程默认使用 OpenImageDenoise。原始视频渲染使用了 NVIDIA OptiX，硬件与降噪方式会影响反光和细节。

## 检查循环

```sh
blender -b outputs/Fermenter-Animated.blend --python-exit-code 1 -P src/check_loop.py
```

检查脚本逐帧读取相机、转轴和 74 个气泡，核对转轴总圈数以及循环边界的位置和缩放。
