# 动物细胞｜结构与功能

两版均以间期动物细胞为例，适合对照观察。细胞器大小和颜色经过教学简化。动画中的移出与重组用于展示结构位置。

## V2.0 静态模型

[下载 Blender 工程](V2.0/AnimalCell-V2.blend) · [查看建模源码](V2.0/AnimalCell-V2.py) · [无文字原图](V2.0/Cell-V2.png)

在 Blender 的场景选择器中切换「斜切面」和「局部放大」。按 F12 渲染带中文标注的图。若需隐藏标注，关闭相应标注集合的渲染开关。

<img src="V2.0/Cell-V2.png" alt="无文字动物细胞剖面" width="620">

## V2.1 字幕讲解动画

[下载 MP4](V2.1/AnimalCell-V2.1.mp4) · [下载 Blender 动画工程](V2.1/AnimalCell-V2.1.blend) · [查看动画源码](V2.1/AnimalCell-V2.1.py)

20 秒，1280 × 720，24 帧/秒，中文字幕，无语音。按空格播放，在第 401 帧可同时观察细胞核、粗面内质网、线粒体、光面内质网、高尔基体和中心体。

![六种结构移出后的展示画面](V2.1/AnimalCell-V2.1-preview.png)

## 从源码生成

可直接打开上述工程。重新生成时使用 Blender 5.3，Windows 系统需有微软雅黑常规和粗体字库。在本目录下运行以下命令，使用空的 build 目录避免覆盖已有文件。

```powershell
New-Item -ItemType Directory build
Copy-Item V2.0/AnimalCell-V2.py,V2.1/AnimalCell-V2.1.py build/
Set-Location build
blender -b --factory-startup --python-exit-code 1 -P AnimalCell-V2.py
Copy-Item Cell-V2-build/AnimalCell-V2.blend .
blender -b --factory-startup --python-exit-code 1 -P AnimalCell-V2.1.py
blender -b AnimalCell-V2.1.blend -a
ffmpeg -n -framerate 24 -start_number 1 -i Cell-sequence/f%04d.png -c:v libx264 -crf 15 -preset fast -pix_fmt yuv420p -movflags +faststart AnimalCell-V2.1.mp4
```

仅重建动画时，可将 V2.0 的静态工程与 V2.1 脚本放在同一个空目录，再从第二条 Blender 命令开始。合成 MP4 需要 FFmpeg。
