# Ali-Transcribe 目录说明

## 1. `__pycache__` 文件夹是做什么的？`*.pyc` 是什么？

- `__pycache__` 是 Python 自动生成的“字节码缓存目录”。
- 里面的 `*.pyc` 文件是把 `.py` 源码编译后的字节码，用来加快下次导入模块的速度。
- 这些文件不是你手写的业务代码，可以删除；删除后 Python 会在下次运行时重新生成。
- 例如：`main.cpython-314.pyc` 表示给 CPython 3.14 使用的缓存文件。

## 2. `ali_transcribe` 中每个 `.py` 文件做什么？以及其中的 `__pycache__` 和 `ui`

### `ali_transcribe` 各 Python 文件（简要）

- `ali_transcribe/__init__.py`
  - 包初始化文件，用于标记这是一个 Python 包。

- `ali_transcribe/app.py`
  - 应用主编排层。
  - 负责启动热键监听、系统托盘、录音、流式识别、结果上屏、通知、配置重载与退出流程。

- `ali_transcribe/asr_engine.py`
  - 语音识别引擎封装（DashScope）。
  - 处理流式识别、回调结果收集、失败重试（文件识别）、文本后处理和“无语音”判断。

- `ali_transcribe/audio_capture.py`
  - 麦克风采集模块。
  - 基于 `sounddevice` 按块读取 16k PCM 音频并放入队列供识别线程消费。

- `ali_transcribe/config.py`
  - 配置模型与读写管理。
  - 定义 `AppConfig` 默认项，负责 `config.json` 加载、容错（坏配置备份）和保存。

- `ali_transcribe/hotkey_listener.py`
  - 长按热键监听器。
  - 识别“短按/长按”行为：长按触发录音开始，松开触发录音结束；短按则回传原按键。

- `ali_transcribe/network.py`
  - 代理策略处理。
  - 按配置清理 `HTTP_PROXY/HTTPS_PROXY` 等环境变量，强制直连（`NO_PROXY=*`）。

- `ali_transcribe/notifier.py`
  - 通知模块。
  - 优先使用 Windows Toast 通知；失败时回退到控制台输出。

- `ali_transcribe/text_injector.py`
  - 文本注入模块。
  - 将识别文本复制到剪贴板并发送 `Ctrl+V` 粘贴到当前输入框。

- `ali_transcribe/tray.py`
  - 系统托盘模块。
  - 创建托盘图标和菜单（打开配置、重载配置、退出），并提供打开配置文件的方法。

- `ali_transcribe/ui/indicator.py`
  - 录音状态悬浮点 UI。
  - 使用 `tkinter` 在光标/插入点附近显示小圆点，提示“正在录音”。

### `ali_transcribe/__pycache__`

- 与根目录同理，是 `ali_transcribe` 包内各模块的字节码缓存。
- 不属于业务源码，可删可再生。

### `ali_transcribe/ui` 文件夹

- 放 UI 相关代码。
- 当前主要是 `indicator.py`（录音状态指示器）。
- 其中 `ui/__pycache__` 也是该子模块的字节码缓存目录。

## 3. `build` 文件夹是做什么的？

- `build` 是打包过程的“中间产物目录”，通常由 PyInstaller 生成。
- 里面常见内容：
  - `Analysis-00.toc`、`PYZ-00.toc`、`EXE-00.toc`：打包分析与构建索引文件。
  - `base_library.zip`、`PYZ-00.pyz`：打包进去的 Python 运行时/模块集合。
  - `Ali-Transcribe.pkg`：可执行程序使用的打包数据。
  - `warn-Ali-Transcribe.txt`：打包告警信息。
  - `xref-Ali-Transcribe.html`：依赖关系/交叉引用信息。
- 一般真正要分发给用户的是 `dist` 目录中的可执行文件，`build` 更多是构建过程临时产物。
