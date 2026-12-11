#!/usr/bin/env python3
"""Export reviewed artwork and an optional MP4 as a checked WeChat upload pack."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

from PIL import Image, ImageOps


def require(condition, message):
    if not condition:
        raise ValueError(message)


def source_path(item, base):
    path = Path(item["source"]).expanduser()
    path = (base / path).resolve() if not path.is_absolute() else path.resolve()
    require(path.is_file(), f"Source does not exist: {path}")
    return path


def image_spec(item):
    role = item["role"]
    require(role in {"cover", "vertical", "landscape"}, f"Unknown role: {role}")
    if role in {"cover", "vertical"}:
        require(not ({"size", "max_bytes"} & item.keys()),
                f"{role} uses the recorded fixed platform specification")
        return ((650, 250), 79999) if role == "cover" else ((720, 1280), 200000)
    size = item.get("size", [1280, 720])
    require(len(size) == 2 and all(type(n) is int and n > 0 for n in size),
            "Landscape size must contain two positive integers")
    limit = item.get("max_bytes", 200000)
    require(type(limit) is int and limit > 0, "max_bytes must be positive")
    return tuple(size), limit


def export_image(item, source, target):
    size, limit = image_spec(item)
    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened)
        rgba = image.convert("RGBA")
        require(rgba.getchannel("A").getextrema() == (255, 255),
                f"Composite a complete opaque background first: {source}")
        ratio_error = abs(image.width / image.height / (size[0] / size[1]) - 1)
        require(ratio_error <= .005,
                f"Review and crop {source.name} to {size[0]}:{size[1]} first; no automatic crop")
        image = image.convert("RGB").resize(size, Image.Resampling.LANCZOS)
        for quality in range(95, 49, -1):
            image.save(target, "JPEG", quality=quality, subsampling=0, optimize=True)
            if target.stat().st_size <= limit:
                break
        require(target.stat().st_size <= limit,
                f"Artwork exceeds {limit} bytes at JPEG quality 50: simplify texture before retrying")
    with Image.open(target) as check:
        check.load()
        require(check.format == "JPEG" and check.mode == "RGB" and check.size == size,
                f"Export failed decode verification: {target.name}")
    return {"file": target.name, "role": item["role"], "format": "JPEG",
            "size": list(size), "bytes": target.stat().st_size,
            "max_bytes": limit, "jpeg_quality": quality}


def inspect_video(item, source):
    ffmpeg = shutil.which("ffmpeg")
    require(ffmpeg is not None, "FFmpeg is required to validate the video")
    require(source.suffix.lower() == ".mp4", "Export a compatible MP4 before packaging")
    info = subprocess.run([ffmpeg, "-hide_banner", "-i", str(source)],
                          capture_output=True, text=True).stderr
    video = re.search(r"Video: (\w+)[^\n]*?\b(\d{2,5})x(\d{2,5})\b[^\n]*", info)
    duration = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", info)
    require(video is not None and duration is not None, "Cannot read video dimensions/duration")
    codec, width, height = video.groups()
    size = [int(width), int(height)]
    seconds = int(duration[1]) * 3600 + int(duration[2]) * 60 + float(duration[3])
    require(codec == "h264", "Default upload profile uses H.264; transcode before packaging")
    audio = re.search(r"Audio: (\w+)", info)
    require(audio is None or audio[1] == "aac", "Default audio profile uses AAC")
    if "size" in item:
        require(size == item["size"], f"Video size {size} differs from requested {item['size']}")
    if "duration_seconds" in item:
        require(abs(seconds - float(item["duration_seconds"])) <= .1,
                f"Video duration {seconds} differs from requested duration")
    if "max_bytes" in item:
        require(source.stat().st_size <= item["max_bytes"], "Video exceeds requested byte limit")
    decoded = subprocess.run([ffmpeg, "-v", "error", "-xerror", "-i", str(source),
                              "-f", "null", "-"], capture_output=True, text=True)
    require(decoded.returncode == 0, f"Video decode failed: {decoded.stderr[-1500:]}")
    rate = re.search(r"([\d.]+) fps", video[0])
    return {"format": "MP4", "size": size, "duration_seconds": seconds,
            "fps": float(rate[1]) if rate else None, "video_codec": codec,
            "audio_codec": audio[1] if audio else None, "bytes": source.stat().st_size}


def safe_name(name, extension):
    require(isinstance(name, str) and name not in {"", ".", ".."}
            and "/" not in name and "\\" not in name, "Output name must be a plain filename")
    require(Path(name).suffix.lower() == extension, f"Output name must end in {extension}")
    return name


def build(manifest_path, output, full_set=False):
    manifest_path = Path(manifest_path).expanduser().resolve()
    output = Path(output).expanduser().resolve()
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    images, video = data.get("images", []), data.get("video")
    require(images or video, "Manifest contains no deliverables")
    roles = Counter(item["role"] for item in images)
    if full_set:
        require(roles["cover"] == 1 and roles["vertical"] == 3
                and roles["landscape"] >= 1 and video,
                "Full set requires 1 cover, 3 verticals, >=1 landscape, and 1 video")
    require(not output.exists(), f"Output already exists; choose a new batch directory: {output}")
    items, counts, names = [], Counter(), set()
    for item in images:
        size, limit = image_spec(item)
        role = item["role"]
        counts[role] += 1
        name = safe_name(item.get("name", f"{role}-{counts[role]:02}.jpg"), ".jpg")
        require(name not in names, f"Duplicate output name: {name}")
        names.add(name)
        items.append((item, source_path(item, manifest_path.parent), name))
    video_source = source_path(video, manifest_path.parent) if video else None
    video_info = inspect_video(video, video_source) if video else None
    video_name = safe_name(video.get("name", "promotion.mp4"), ".mp4") if video else None
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="wechat-marketing-", dir=output.parent) as temp:
        stage, records = Path(temp) / "upload", []
        stage.mkdir()
        for item, source, name in items:
            records.append(export_image(item, source, stage / name))
        if video:
            shutil.copyfile(video_source, stage / video_name)
            records.append({"file": video_name, "role": "video", **video_info})
        report = {"profile": "wechat-recorded-2026-11-10", "files": records,
                  "visual_review": "Agent must inspect final images and video separately"}
        (stage / "manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                                              encoding="utf-8")
        with ZipFile(stage / "wechat-marketing-upload.zip", "w", ZIP_DEFLATED) as archive:
            for record in records:
                archive.write(stage / record["file"], record["file"])
            archive.write(stage / "manifest.json", "manifest.json")
        with ZipFile(stage / "wechat-marketing-upload.zip") as archive:
            require(archive.testzip() is None, "ZIP integrity check failed")
        stage.rename(output)
    return {"output": str(output), "archive": str(output / "wechat-marketing-upload.zip"),
            "files": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--full-set", action="store_true")
    args = parser.parse_args()
    try:
        result = build(args.manifest, args.output, args.full_set)
    except (ValueError, KeyError, OSError, TypeError) as error:
        parser.exit(1, f"Export failed: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
