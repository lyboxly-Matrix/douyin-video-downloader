# 抖音视频下载器 1.0

Windows 独立桌面工具，从本机浏览器播放缓存识别抖音视频并下载完整 MP4。支持多画质、暂停续传、完整性校验与下载记录，以及液态玻璃 / Fluent 界面切换。

**[下载最新 EXE / 便携包](https://github.com/lyboxly-Matrix/douyin-video-downloader/releases/latest)**

直接下载 `DouyinVideoDownloader.exe` 即可运行；便携包另外包含中文说明和第三方许可证。发布文件的 SHA-256 校验值见同一 Release 的 `SHA256SUMS.txt`。

双击 EXE → 粘贴链接 → 识别 → 下载。无需安装 Python、FFmpeg 或其他运行环境。

新视频首次需要先在 Edge、Chrome 或 Codex 内置浏览器打开并播放几秒。“打开视频”使用系统默认浏览器；如果默认浏览器不是上述三种，请改用其中一种播放。程序从本机播放缓存读取视频详情，以视频 ID 精确匹配，再下载完整 MP4；缓存不必已经包含整段视频。

默认选择最高画质，可在下拉框切换。支持进度、暂停续传、下载记录和重复文件校验。关闭程序会先停止工作并保留分片；下次粘贴同一链接重新识别、选择相同画质和保存目录，即可续传。地址过期时重新播放并识别。

默认自动查找 Edge、Chrome 默认/其他配置目录以及 Codex 浏览器的 Chromium 块式缓存。浏览器使用其他缓存格式、无痕模式、不保存视频详情或自定义数据目录时可能无法识别，可在设置中添加 Cache_Data 目录。仅支持缓存详情中可直接下载的抖音 MP4，不提供 DRM 解密、直播录制或全站通用解析。

EXE 旁的“抖音下载器数据”保存设置、记录、运行日志；该目录不可写时使用 `%LOCALAPPDATA%\DouyinCacheDownloader`。默认视频位于 EXE 旁的“视频”目录，也可选择其他位置。保存目录中的 `.抖音下载临时` 保存续传分片，完成校验后自动移除本次分片。移动 EXE 时保留数据目录；续传需要保留原保存目录。

源代码：Python 3.11 / PySide6。创建独立虚拟环境，在源码目录运行 `python -m pip install -r requirements.txt`，再运行 `python app.py`。构建执行 `python build.py`，产物位于上一级 `exe-build/dist`。构建脚本隔离 PATH，避免第三方 Qt/ICU DLL 混入。

`app.py --selftest` 是开发检查入口，会启动本地 HTTP 测试服务，并检查当前电脑中目标示例视频的缓存。不要用于日常下载。第三方许可证见 licenses 与 THIRD_PARTY_NOTICES.md。

界面：深色液态玻璃主题（无边框自绘标题栏、霓虹渐变按钮、液态进度条）。界面代码在 theme.py（配色与样式表）、title_bar.py（标题栏/窗口按钮）、glass_button.py（矢量图标与玻璃按钮），下载逻辑仍全部在 core.py。

界面风格（2026-10-12 新增）：程序有两套可即时切换的界面，下载逻辑完全共用。
- 液态玻璃（经典）：原深色界面，保持不变；标题栏最小化按钮左侧有“调色板”图标按钮（提示“切换到 Fluent 风格”），点击即切换。
- Fluent：布局与经典界面完全相同（视频链接 / 视频与下载进度 / 下载记录三张卡片），换成 Windows 11 Fluent 控件与半透明卡片、Win11 标题栏按钮。默认材质 Acrylic（毛玻璃：透出并模糊窗口背后的桌面，Windows 10 1803+ / 11），可选 Acrylic Thin（更通透）、Mica（Windows 11，仅淡淡的壁纸色调）或无；不支持时自动改用纯色背景；支持浅色 / 深色 / 跟随系统，强调色固定为 Windows 蓝（浅色 #0067C0 / 深色 #4CC2FF），不随系统强调色变化。材质、主题、额外缓存目录与 Windows 颜色设置在 Fluent 的“设置”对话框里；标题栏同一位置的调色板按钮（提示“切换到液态玻璃风格”）切回经典。设置对话框里还有“透明度”与“磨砂感”两个滑块（0–100，拖动时实时预览，底部“恢复默认”回到 50 / 30）：透明度同时调节窗口 Acrylic 着色与卡片、输入框的不透明度，仅 Acrylic / Acrylic Thin 可调（Mica / 无 时置灰）；磨砂感向左更清透，向右叠加乳白（深色为灰）薄雾与细腻颗粒、卡片更“雾”。注意：系统 Acrylic 的模糊半径由 Windows 固定，程序无法让模糊本身更强，磨砂感是通过薄雾与颗粒模拟的。Fluent 下所有按钮为苹果风格：平时只显示图标与文字，悬停浮出带弹性的毛玻璃气泡，按下有挤压与涟漪；“下载”“完成”为 Windows 蓝渐变玻璃胶囊；禁用时变淡且无气泡；Windows 标题栏按钮保持原样。
- 切换无需重启，会保留链接、已识别的视频、画质与保存目录；识别或下载进行中不允许切换（会提示）。选择保存在 设置.json 的 `ui_style`（classic / fluent）、`fluent_material`（acrylic / acrylic_thin / mica / none，旧版 Fluent 默认的 mica 会自动迁移为 acrylic 一次）、`fluent_theme`（system / light / dark）、`fluent_transparency` / `fluent_frost`（0–100，默认 50 / 30）；老用户默认仍为经典界面。
- 临时指定界面启动：`python app.py --ui=fluent` 或 `--ui=classic`（不写入设置）。
- 代码：common.py（共用行为 Behavior、Job、EdgeResizer、配置读取），ui_fluent.py（Fluent 窗口与设置对话框），fluent_theme.py（Fluent 配色与样式表），fluent_button.py（Fluent 苹果风格按钮），win_backdrop.py（Acrylic / Mica 背景材质、系统强调色）；经典界面仍在 app.py、theme.py、title_bar.py、glass_button.py。
