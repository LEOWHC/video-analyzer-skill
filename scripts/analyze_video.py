#!/usr/bin/env python3
"""本地视频分析脚本 - 抽帧 + 元信息提取

用法:
    python3 analyze_video.py <video_path> [--interval 10] [--keyframes] [--output-dir ./output]

输出:
    - frames/: 抽取的帧图片
    - metadata.json: 视频元信息
    - transcript.txt: 语音转文字结果(如有whisper)
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path


def run_cmd(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    """运行命令并返回结果"""
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def get_video_metadata(video_path: str) -> dict:
    """用 ffprobe 提取视频元信息"""
    cmd = [
        "ffprobe", "-v", "quiet", "-print_format", "json",
        "-show_format", "-show_streams", video_path
    ]
    result = run_cmd(cmd, check=False)
    if result.returncode != 0:
        return {"error": f"ffprobe failed: {result.stderr}"}

    data = json.loads(result.stdout)
    meta = {}

    # 格式信息
    fmt = data.get("format", {})
    meta["duration_seconds"] = float(fmt.get("duration", 0))
    meta["size_mb"] = round(int(fmt.get("size", 0)) / 1024 / 1024, 2)
    meta["format"] = fmt.get("format_name", "unknown")

    # 流信息
    for stream in data.get("streams", []):
        codec_type = stream.get("codec_type")
        if codec_type == "video":
            meta["video_codec"] = stream.get("codec_name", "unknown")
            meta["width"] = int(stream.get("width", 0))
            meta["height"] = int(stream.get("height", 0))
            meta["fps"] = stream.get("r_frame_rate", "0")
            meta["bit_rate"] = int(stream.get("bit_rate", 0))
        elif codec_type == "audio":
            meta["audio_codec"] = stream.get("codec_name", "unknown")
            meta["sample_rate"] = int(stream.get("sample_rate", 0))
            meta["channels"] = int(stream.get("channels", 0))

    return meta


def extract_frames(video_path: str, output_dir: str, interval: int = 10) -> list[str]:
    """按时间间隔抽取帧"""
    frames_dir = os.path.join(output_dir, "frames")
    os.makedirs(frames_dir, exist_ok=True)

    pattern = os.path.join(frames_dir, "frame_%05d.jpg")
    cmd = [
        "ffmpeg", "-i", video_path,
        "-vf", f"fps=1/{interval}",
        "-q:v", "2",  # 高质量JPEG
        "-y", pattern
    ]
    result = run_cmd(cmd, check=False)

    # 收集生成的帧文件
    frames = sorted([
        os.path.join(frames_dir, f)
        for f in os.listdir(frames_dir)
        if f.endswith((".jpg", ".png"))
    ])
    return frames


def extract_keyframes(video_path: str, output_dir: str) -> list[str]:
    """抽取关键帧(I帧)"""
    keyframes_dir = os.path.join(output_dir, "keyframes")
    os.makedirs(keyframes_dir, exist_ok=True)

    pattern = os.path.join(keyframes_dir, "keyframe_%05d.jpg")
    cmd = [
        "ffmpeg", "-i", video_path,
        "-vf", "select=eq(pict_type\\,I)",
        "-vsync", "vfr",
        "-q:v", "2",
        "-y", pattern
    ]
    result = run_cmd(cmd, check=False)

    keyframes = sorted([
        os.path.join(keyframes_dir, f)
        for f in os.listdir(keyframes_dir)
        if f.endswith((".jpg", ".png"))
    ])
    return keyframes


def extract_audio(video_path: str, output_dir: str) -> str | None:
    """提取音频轨道"""
    audio_path = os.path.join(output_dir, "audio.wav")
    cmd = [
        "ffmpeg", "-i", video_path,
        "-vn", "-acodec", "pcm_s16le",
        "-ar", "16000", "-ac", "1",
        "-y", audio_path
    ]
    result = run_cmd(cmd, check=False)
    if result.returncode == 0 and os.path.exists(audio_path):
        return audio_path
    return None


def transcribe_audio(audio_path: str, output_dir: str, model: str = "base") -> str | None:
    """用 whisper 转录音频"""
    transcript_path = os.path.join(output_dir, "transcript.txt")

    # 尝试 mlx-whisper (Apple Silicon 优化)
    try:
        import mlx_whisper
        result = mlx_whisper.transcribe(audio_path, path_or_hf_repo=f"mlx-community/whisper-{model}")
        text = result.get("text", "")
        if text.strip():
            with open(transcript_path, "w", encoding="utf-8") as f:
                f.write(text)
            return transcript_path
    except (ImportError, Exception):
        pass

    # 回退到 openai-whisper
    try:
        import whisper
        model_obj = whisper.load_model(model)
        result = model_obj.transcribe(audio_path)
        text = result.get("text", "")
        if text.strip():
            with open(transcript_path, "w", encoding="utf-8") as f:
                f.write(text)
            return transcript_path
    except (ImportError, Exception):
        pass

    return None


def ocr_frames(frames: list[str], output_dir: str) -> list[dict]:
    """对帧图片做 OCR (需要 tesseract)"""
    ocr_results = []
    try:
        import pytesseract
        from PIL import Image

        for frame_path in frames:
            img = Image.open(frame_path)
            text = pytesseract.image_to_string(img, lang="chi_sim+eng")
            if text.strip():
                ocr_results.append({
                    "frame": os.path.basename(frame_path),
                    "text": text.strip()
                })
    except ImportError:
        pass

    if ocr_results:
        ocr_path = os.path.join(output_dir, "ocr_results.json")
        with open(ocr_path, "w", encoding="utf-8") as f:
            json.dump(ocr_results, f, ensure_ascii=False, indent=2)

    return ocr_results


def generate_summary(output_dir: str, metadata: dict, frame_count: int,
                     keyframe_count: int, transcript: str | None,
                     ocr_results: list[dict]) -> str:
    """生成分析摘要"""
    summary_path = os.path.join(output_dir, "analysis_summary.json")
    summary = {
        "video_info": {
            "duration": f"{metadata.get('duration_seconds', 0):.1f}s",
            "resolution": f"{metadata.get('width', 0)}x{metadata.get('height', 0)}",
            "format": metadata.get("format", "unknown"),
            "video_codec": metadata.get("video_codec", "unknown"),
            "size_mb": metadata.get("size_mb", 0),
        },
        "analysis": {
            "frames_extracted": frame_count,
            "keyframes_extracted": keyframe_count,
            "has_transcript": transcript is not None,
            "ocr_text_blocks": len(ocr_results),
        }
    }
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    return summary_path


def main():
    parser = argparse.ArgumentParser(description="本地视频分析工具")
    parser.add_argument("video_path", help="视频文件路径")
    parser.add_argument("--interval", type=int, default=10, help="抽帧间隔(秒)")
    parser.add_argument("--keyframes", action="store_true", help="同时提取关键帧")
    parser.add_argument("--ocr", action="store_true", help="对帧做 OCR 文字识别")
    parser.add_argument("--transcribe", action="store_true", help="语音转文字")
    parser.add_argument("--whisper-model", default="base", help="whisper 模型 (tiny/base/small/medium/large)")
    parser.add_argument("--output-dir", default=None, help="输出目录(默认: 视频同目录下 video_analysis/)")
    args = parser.parse_args()

    video_path = os.path.abspath(args.video_path)
    if not os.path.exists(video_path):
        print(f"错误: 视频文件不存在: {video_path}", file=sys.stderr)
        sys.exit(1)

    # 输出目录
    if args.output_dir:
        output_dir = os.path.abspath(args.output_dir)
    else:
        output_dir = os.path.join(os.path.dirname(video_path), "video_analysis")
    os.makedirs(output_dir, exist_ok=True)

    print(f"🎬 分析视频: {video_path}")
    print(f"📁 输出目录: {output_dir}")

    # 1. 提取元信息
    print("\n📊 提取视频元信息...")
    metadata = get_video_metadata(video_path)
    meta_path = os.path.join(output_dir, "metadata.json")
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    print(f"  时长: {metadata.get('duration_seconds', 0):.1f}s")
    print(f"  分辨率: {metadata.get('width', 0)}x{metadata.get('height', 0)}")

    # 2. 抽帧
    print(f"\n🖼️  每{args.interval}秒抽取一帧...")
    frames = extract_frames(video_path, output_dir, args.interval)
    print(f"  抽取 {len(frames)} 帧")

    # 3. 关键帧
    keyframes = []
    if args.keyframes:
        print("\n🔑 提取关键帧...")
        keyframes = extract_keyframes(video_path, output_dir)
        print(f"  提取 {len(keyframes)} 个关键帧")

    # 4. 语音转文字
    transcript = None
    if args.transcribe:
        print("\n🎤 提取音频...")
        audio_path = extract_audio(video_path, output_dir)
        if audio_path:
            print(f"  音频提取成功: {audio_path}")
            print(f"📝 使用 whisper ({args.whisper_model}) 转录...")
            transcript = transcribe_audio(audio_path, output_dir, args.whisper_model)
            if transcript:
                print(f"  转录完成: {transcript}")
            else:
                print("  ⚠️ 转录失败 (whisper 未安装或模型未下载)")
        else:
            print("  ⚠️ 音频提取失败")

    # 5. OCR
    ocr_results = []
    if args.ocr:
        print("\n🔍 OCR 文字识别...")
        ocr_results = ocr_frames(frames, output_dir)
        print(f"  识别到 {len(ocr_results)} 个文本块")

    # 6. 生成摘要
    summary_path = generate_summary(
        output_dir, metadata, len(frames), len(keyframes), transcript, ocr_results
    )

    print(f"\n✅ 分析完成!")
    print(f"  摘要: {summary_path}")
    print(f"  帧图片: {os.path.join(output_dir, 'frames/')}")
    if keyframes:
        print(f"  关键帧: {os.path.join(output_dir, 'keyframes/')}")
    if transcript:
        print(f"  转录: {transcript}")
    if ocr_results:
        print(f"  OCR结果: {os.path.join(output_dir, 'ocr_results.json')}")


if __name__ == "__main__":
    main()
