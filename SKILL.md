---
name: 视频分析
description: >
  本地视频文件深度分析技能。支持任意本地视频文件的抽帧、关键帧提取、元信息解析、
  语音转文字(whisper)、OCR文字识别。适用于需要"看到"视频画面内容的深度分析场景，
  如教程视频学习、产品功能解析、工作流逆向等。与 video-analyzer 技能互补：
  video-analyzer 处理网络视频链接(URL)，本技能处理本地视频文件路径。
  触发关键词：分析本地视频、视频抽帧、视频内容分析、本地视频分析、
  看视频内容、视频OCR、视频转录、分析视频文件、帧提取。
  当用户提供本地文件路径（.mp4/.mov/.avi/.mkv/.webm）并要求分析内容时使用此技能。
---

# 本地视频分析器

## 核心能力

对本地视频文件执行多维度深度分析：抽帧视觉理解 + 语音转录 + OCR文字提取 + 元信息。

## 工作流

### Step 1: 运行分析脚本

```bash
python3 <skill_dir>/scripts/analyze_video.py <video_path> \
  --interval 10 --keyframes --ocr --transcribe \
  --output-dir <output_dir>
```

参数说明：
- `--interval N`：每隔 N 秒抽一帧（默认 10，教程类建议 5-10，长视频建议 30）
- `--keyframes`：提取 I 帧关键帧（适合场景切换检测）
- `--ocr`：对帧做文字识别（需要 tesseract）
- `--transcribe`：语音转文字（需要 whisper）
- `--whisper-model`：whisper 模型大小 tiny/base/small/medium/large（默认 base）

### Step 2: 读取分析结果

1. 读取 `metadata.json` — 了解视频基本信息（时长、分辨率、编码）
2. 读取 `analysis_summary.json` — 分析结果概览
3. 读取 `transcript.txt` — 语音转录全文（如有）
4. 读取 `ocr_results.json` — OCR 识别的文字块（如有）

### Step 3: 视觉理解（核心步骤）

用 Read 工具逐批读取帧图片（支持多模态视觉理解）：

- 优先读取关键帧（`keyframes/`），数量少但覆盖场景切换
- 再按需读取定时帧（`frames/`），补充细节
- 对于长视频（>20分钟），先每隔 30 秒取帧快速浏览，再对感兴趣的部分细看

读取策略：
- 每次 Read 1-3 张图片，避免上下文过载
- 对每帧记录：画面内容、界面元素、文字信息、操作步骤
- 教程类视频重点关注：软件界面、操作流程、参数设置

### Step 4: 综合分析输出

结合视觉理解 + 转录文本 + OCR 结果，生成结构化分析报告：

```markdown
# 视频分析报告

## 基本信息
- 文件/时长/分辨率/编码

## 内容概要
- 视频主题与核心内容

## 关键发现
- 逐条列出视频中的关键信息

## 详细分析
- 时间线式的逐段分析

## 提取的技术细节
- 工具名称、参数、工作流步骤等
```

## 环境依赖

| 工具 | 用途 | 安装 |
|------|------|------|
| ffmpeg/ffprobe | 抽帧+元信息+音频提取 | `brew install ffmpeg` |
| openai-whisper | 语音转文字 | `pip install openai-whisper` |
| mlx-whisper | Apple Silicon 加速转写 | `pip install mlx-whisper` |
| tesseract + pytesseract | OCR 文字识别 | `brew install tesseract` + `pip install pytesseract` |
| Pillow | 图片处理 | `pip install Pillow` |

缺少依赖时脚本会自动跳过对应功能，不影响其他分析。

## 与 video-analyzer 技能的区别

| 维度 | 本技能 (视频分析) | video-analyzer |
|------|------|------|
| 输入 | 本地文件路径 | 网络视频 URL |
| 视觉理解 | ✅ 逐帧画面分析 | ❌ 仅文字转录 |
| OCR | ✅ 帧级文字识别 | ❌ |
| 适用场景 | 教程、产品演示、工作流逆向 | 短视频内容摘要 |
