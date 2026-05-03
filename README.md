# 视频分析 (Video Analyzer)

[![GitHub](https://img.shields.io/badge/GitHub-LEOWHC/video--analyzer--skill-blue?logo=github)](https://github.com/LEOWHC/video-analyzer-skill)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

本地视频文件深度分析工具，基于 WorkBuddy Agent Skill 框架。

对本地视频执行多维度分析：**抽帧 + 关键帧提取 + 语音转录 + OCR文字识别 + 多模态视觉理解**，适用于教程学习、产品演示解析、工作流逆向等场景。

## ✨ 核心能力

| 功能 | 说明 |
|------|------|
| 🎬 抽帧分析 | 按时间间隔抽取视频帧，支持关键帧(I帧)提取 |
| 🎤 语音转文字 | 基于 Whisper（支持 mlx-whisper Apple Silicon 加速）|
| 🔍 OCR文字识别 | 对视频帧执行 OCR，提取画面中的文字内容 |
| 📊 元信息解析 | 提取分辨率、编码、码率、时长等完整视频信息 |
| 👁️ 多模态视觉理解 | 结合 AI 视觉能力对帧画面进行深度理解（需配合 Agent 使用）|

## 📦 安装依赖

```bash
# 核心依赖：ffmpeg（抽帧/元信息/音频提取）
brew install ffmpeg

# 语音转文字（二选一）
pip install openai-whisper          # 通用版本
pip install mlx-whisper             # Apple Silicon 加速版本（推荐 M 系列芯片）

# OCR 文字识别
brew install tesseract
pip install pytesseract Pillow

# 仅需 OCR 中文支持时，安装 tesseract-lang 包
```

> 缺少任意依赖时，脚本会自动跳过对应功能，不影响其他分析模块运行。

## 🚀 快速开始

### 基本用法

```bash
python3 scripts/analyze_video.py <video_path> \
  --interval 10 \
  --keyframes \
  --ocr \
  --transcribe \
  --whisper-model base \
  --output-dir ./output
```

### 参数说明

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `video_path` | 必填 | 本地视频文件路径 |
| `--interval N` | `10` | 抽帧间隔（秒），教程类建议 5-10，长视频建议 30 |
| `--keyframes` | 关 | 提取 I 帧关键帧（适合场景切换检测）|
| `--ocr` | 关 | 对帧图片执行 OCR 文字识别 |
| `--transcribe` | 关 | 语音转文字 |
| `--whisper-model` | `base` | Whisper 模型大小：`tiny`/`base`/`small`/`medium`/`large` |
| `--output-dir` | `视频同目录/video_analysis/` | 输出目录 |

### 输出结构

```
output/
├── metadata.json          # 视频元信息（时长/分辨率/编码等）
├── analysis_summary.json  # 分析摘要
├── audio.wav             # 提取的音频文件（如启用转写）
├── transcript.txt         # 语音转写文本（如启用转写）
├── frames/               # 定时抽取的帧图片
│   ├── frame_00001.jpg
│   └── ...
├── keyframes/            # 关键帧图片（如启用）
│   ├── keyframe_00001.jpg
│   └── ...
└── ocr_results.json      # OCR 识别结果（如启用）
```

## 🤖 配合 Agent 使用

本技能设计为 WorkBuddy Agent Skill，完整工作流包括：

1. **脚本分析** — 运行 `analyze_video.py` 完成抽帧/OCR/转写
2. **结果读取** — Agent 读取 `metadata.json`、`transcript.txt`、`ocr_results.json`
3. **视觉理解** — Agent 用多模态能力逐批读取帧图片，理解画面内容
4. **综合报告** — 结合所有信息生成结构化分析报告

触发关键词：`分析本地视频`、`视频抽帧`、`本地视频分析`、`视频内容分析`

## 🆚 与 video-analyzer 的区别

| 维度 | 本技能 (视频分析) | video-analyzer |
|------|------------------|----------------|
| 输入 | 本地文件路径 | 网络视频 URL |
| 视觉理解 | ✅ 逐帧画面分析 | ❌ 仅文字转录 |
| OCR | ✅ 帧级文字识别 | ❌ |
| 适用场景 | 教程、产品演示、工作流逆向 | 短视频内容摘要 |

## 📋 要求

- Python 3.8+
- ffmpeg（必须）
- 网络环境（首次使用 Whisper 需下载模型）

## 📄 License

MIT License — 自由使用、修改和分发。

## 💡 小提示

- **教程类视频**：`--interval 5` 提高抽帧密度，结合 `--ocr` 提取界面文字
- **长视频（>20分钟）**：先用 `--interval 30` 快速浏览，再对感兴趣区段细看
- **Apple Silicon 用户**：安装 `mlx-whisper` 可大幅提升转写速度
