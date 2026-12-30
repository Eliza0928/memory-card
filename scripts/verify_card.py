"""Decode a finished card, check its opening and save a numbered proof sheet."""
import json
import math
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps


def _run(args):
    try:
        result = subprocess.run(args, capture_output=True, check=True)
    except FileNotFoundError as exc:
        raise RuntimeError(f"需要装好 {args[0]} 并加入 PATH") from exc
    except subprocess.CalledProcessError as exc:
        msg = exc.stderr.decode("utf-8", errors="replace")[-1200:]
        raise RuntimeError(f"{args[0]} 校验失败，退出码 {exc.returncode}\n{msg}") from exc
    return result.stdout, result.stderr.decode("utf-8", errors="replace")


def verify(movie, cover, expected_frames, frame_indices, sheet, audio, width, height, fps=24):
    """Return JSON-ready measurements; only write the JPEG if all checks pass.

    frame_indices contains sorted, unique, zero-based frame numbers. The main video
    track must contain the actual cover starting at time zero, independent of tags.
    """
    movie, cover, sheet = map(Path, (movie, cover, sheet))
    if sheet.exists() or sheet.is_symlink():
        raise FileExistsError(f"保留已有校样，请另选路径 {sheet}")
    for src in (movie, cover):
        if not src.is_file():
            raise FileNotFoundError(f"缺少文件 {src}")
    ids = list(frame_indices)
    if (not 1 <= len(ids) <= 32 or not all(isinstance(i, int) for i in ids)
            or ids[0] != 0 or ids != sorted(set(ids)) or ids[-1] >= expected_frames):
        raise ValueError("请选择 1 至 32 个有效帧号，从 0 起严格递增")
    if fps <= 0 or min(width, height) <= 0:
        raise ValueError("画幅和帧率必须为正数")
    duration = expected_frames / fps
    probe, _ = _run(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                     "-of", "json", str(movie.resolve())])
    info = json.loads(probe)
    videos = [s for s in info["streams"] if s["codec_type"] == "video"
              and not s.get("disposition", {}).get("attached_pic")]
    sounds = [s for s in info["streams"] if s["codec_type"] == "audio"]
    if len(videos) != 1 or len(sounds) != int(bool(audio)):
        raise ValueError(f"需 1 条主画面及 {int(bool(audio))} 条音轨，实有 {len(videos)} 和 {len(sounds)} 条")
    v = videos[0]
    if (v["width"], v["height"]) != (width, height) or v.get("sample_aspect_ratio", "1:1") not in ("1:1", "N/A"):
        raise ValueError(f"目标 {width} × {height} 方形像素，实际 {v['width']} × {v['height']}，像素比 {v.get('sample_aspect_ratio')}")
    if any(s.get("rotation", 0) % 360 for s in v.get("side_data_list", [])):
        raise ValueError("存在额外的旋转元数据，请先将方向写入画面")
    if v.get("pix_fmt") != "yuv420p":
        raise ValueError(f"需 yuv420p，实际为 {v.get('pix_fmt')}")
    rate = float(Fraction(v["avg_frame_rate"]))
    seconds = float(info["format"]["duration"])
    if (abs(rate - fps) > .001 or abs(float(v.get("start_time", 0))) > .5/fps
            or abs(float(v["duration"]) - duration) > .5/fps
            or abs(seconds - duration) > max(.5/fps, .025)):
        raise ValueError(f"请核对主画面起点、帧率及片长，目标 {fps} fps / {duration:.3f} 秒，实际 {rate:.3f} fps / {seconds:.3f} 秒")
    if sounds and float(sounds[0].get("duration", 0)) <= 0:
        raise ValueError("音轨为空")

    # The first output decodes every packet to a null sink. Its progress count
    # measures real frames, not the header. Only sampled RGB pixels enter Python.
    tw = 252
    th = round(tw * height / width)
    select = "+".join(f"eq(n,{i})" for i in ids)
    graph = (f"[0:{v['index']}]split=2[all][pick];[pick]select='{select}',"
             f"scale={tw}:{th}:flags=lanczos,format=rgb24[small]")
    pixels, progress = _run([
        "ffmpeg", "-v", "error", "-nostdin", "-xerror", "-nostats", "-progress", "pipe:2",
        "-i", str(movie.resolve()), "-filter_complex", graph, "-map", "[all]", "-map", "0:a?",
        "-fps_mode", "passthrough", "-f", "null", "-",
        "-map", "[small]", "-fps_mode", "passthrough", "-f", "rawvideo", "pipe:1"])
    counts = [int(line.split("=")[1]) for line in progress.splitlines() if line.startswith("frame=")]
    if not counts or counts[-1] != expected_frames or "progress=end" not in progress:
        raise ValueError(f"未完整解码，实测 {counts[-1] if counts else 0} 帧，预期 {expected_frames} 帧")
    frame_size = tw * th * 3
    if len(pixels) != frame_size * len(ids):
        raise ValueError("抽帧数量不符，请核对镜头时间")
    with Image.open(cover) as src:
        src = ImageOps.exif_transpose(src)
        if abs((src.width / src.height)/(width / height) - 1) > .01:
            raise ValueError("独立封面与主画面宽高比不符")
        reference = np.asarray(src.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS), dtype=np.float32)
    frames = np.frombuffer(pixels, dtype=np.uint8).reshape(len(ids), th, tw, 3)
    error = np.abs(frames[0] - reference)
    mae = float(error.mean())
    changed = float((error.mean(axis=2) > 30).mean())
    if mae > 9 or changed > .05:
        raise ValueError(f"视频第一帧与独立封面不符，平均色差 {mae:.2f}/255。请将封面写入主视频开头，单独的封面标签不能代替首帧。")

    rows = math.ceil(len(ids) / 5)
    cols = math.ceil(len(ids) / rows)
    gap, foot = 12, 34
    proof = Image.new("RGB", (cols*(tw+gap)+gap, rows*(th+foot+gap)+gap), "#1b171e")
    draw = ImageDraw.Draw(proof)
    font = ImageFont.load_default(size=16)
    for k, n in enumerate(ids):
        row, col = divmod(k, cols)
        missing = max(0, (row + 1)*cols - len(ids))
        x, y = gap + col*(tw+gap) + missing*(tw+gap)//2, gap + row*(th+foot+gap)
        proof.paste(Image.fromarray(frames[k]), (x, y))
        minutes, remain = divmod(n / fps, 60)
        draw.text((x+2, y+th+7), f"{int(minutes):02d}:{remain:06.3f}", "#f5e9d7", font=font)
        draw.text((x+tw-2, y+th+7), f"#{n:04d}", "#d6b682", font=font, anchor="ra")
    sheet.parent.mkdir(parents=True, exist_ok=True)
    with sheet.open("xb") as out:
        proof.save(out, format="JPEG", quality=95, subsampling=0)
    return dict(frames=counts[-1], width=width, height=height, fps=rate, duration=seconds,
                video=v["codec_name"], pix_fmt=v["pix_fmt"], audio=sounds[0]["codec_name"] if sounds else None,
                cover_mae=round(mae, 3), sample_frames=ids, sheet=str(sheet))
