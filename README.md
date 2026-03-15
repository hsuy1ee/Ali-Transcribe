[中文](./README.md) | [English](./README.en.md)

# Ali-Transcribe

Ali-Transcribe 是一个面向 Windows 的按住说话转文字工具。应用在后台运行，长按全局热键开始录音，松开后调用阿里云 DashScope 语音识别，并将结果直接粘贴到当前输入框。

## 功能特性

- 长按热键录音，松开后自动结束识别并上屏
- 默认使用 `Caps Lock` 作为全局热键
- 短按保留原本的 `Caps Lock` 切换行为
- 基于 DashScope `Recognition` 的流式语音识别
- 识别失败时支持一次文件识别重试
- 识别文本通过剪贴板和 `Ctrl+V` 注入到当前焦点窗口
- 系统托盘菜单支持打开配置、重载配置、退出程序
- 提供录音状态悬浮指示点和 Windows 通知
- 本地 `config.json` 配置管理
- 提供 PyInstaller 打包脚本，可生成单文件 `exe`

## 适用场景

- 在聊天窗口、文档编辑器、表单输入框中快速语音输入
- 需要全局热键触发的桌面端语音转文字
- 希望使用阿里云 DashScope 作为识别后端的 Windows 工具

## 项目结构

```text
.
|-- main.py
|-- config.example.json
|-- build_exe.bat
|-- Ali-Transcribe.spec
`-- ali_transcribe/
    |-- app.py
    |-- asr_engine.py
    |-- audio_capture.py
    |-- config.py
    |-- hotkey_listener.py
    |-- network.py
    |-- notifier.py
    |-- text_injector.py
    |-- tray.py
    `-- ui/indicator.py
```

## 环境要求

- Windows
- Python 3.10 或更高版本
- 可用麦克风设备
- 阿里云 DashScope API Key

## 快速开始

1. 创建并激活虚拟环境。
2. 安装依赖：

```bash
pip install -r requirements.txt
```

3. 准备配置文件：

```bash
copy config.example.json config.json
```

4. 编辑 `config.json`，填入你的 `api_key`。
5. 运行程序：

```bash
python main.py
```

程序启动后会驻留在系统托盘。默认操作方式是长按 `Caps Lock` 说话，松开后将识别结果输入到当前光标所在位置。

## 配置说明

`config.example.json`：

```json
{
  "api_key": "YOUR_DASHSCOPE_API_KEY",
  "hotkey": "caps lock",
  "hold_threshold_ms": 300,
  "sample_rate": 16000,
  "indicator_enabled": true,
  "retry_times": 1,
  "bypass_proxy": true
}
```

字段说明：

- `api_key`：DashScope API Key
- `hotkey`：全局热键，默认 `caps lock`
- `hold_threshold_ms`：判定为长按的阈值，单位毫秒
- `sample_rate`：录音采样率，默认 `16000`
- `indicator_enabled`：是否显示录音悬浮指示点
- `retry_times`：流式识别失败后的文件识别重试次数
- `bypass_proxy`：是否绕过系统代理直连识别服务

## 打包为 EXE

安装依赖后可直接执行：

```bash
build_exe.bat
```

打包成功后，生成文件位于 `dist/Ali-Transcribe.exe`。

## 注意事项

- `keyboard` 全局键盘钩子在部分 Windows 环境下可能需要管理员权限
- 如果麦克风不可用，程序启动或录音时会报错
- 文本注入依赖剪贴板和 `Ctrl+V`，某些受限窗口可能无法正常写入
- 当前实现以 Windows 桌面环境为目标，不适用于 macOS 或 Linux