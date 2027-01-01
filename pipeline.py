import json
import subprocess
import sys
from pathlib import Path

OUTPUT = Path("output")
LOUDNESS = "loudnorm=I=-16:TP=-1.5:LRA=11"


def run(*args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True,
                          encoding="utf-8", errors="replace", **kwargs)


def duration(path):
    return float(run("ffprobe", "-v", "error", "-show_entries",
                     "format=duration", "-of", "csv=p=0", str(path)).stdout)


def stamp(seconds):
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def make_part(number, shot):
    video, audio = shot["video"], shot["audio"]
    if Path(video).suffix.lower() in (".png", ".jpg", ".jpeg"):
        # A still image stays on screen as long as its narration
        source = ["-loop", "1", "-framerate", "30", "-i", video]
        length = duration(audio)
    else:
        source = ["-i", video]
        length = max(duration(video), duration(audio))
    part = OUTPUT / f"part{number}.mov"
    filters = (
        "[0:v]scale=1280:720:force_original_aspect_ratio=decrease,"
        "pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,"
        f"tpad=stop_mode=clone:stop_duration={length}[v];[1:a]apad[a]")
    run("ffmpeg", "-y", *source, "-i", audio, "-filter_complex", filters,
        "-map", "[v]", "-map", "[a]", "-t", str(length),
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(part))
    return part    

def measure(path):
    log = run("ffmpeg", "-hide_banner", "-i", str(path), "-vn", "-af",
              f"{LOUDNESS}:print_format=json", "-f", "null", "-").stderr
    return json.loads(log[log.rindex("{"):log.rindex("}") + 1])


def main():
    manifest = sys.argv[1] if len(sys.argv) > 1 else "manifest.json"
    shots = json.loads(Path(manifest).read_text(encoding="utf-8-sig"))["shots"]
    for shot in shots:
        for key in ("video", "audio"):
            if not Path(shot[key]).is_file():
                sys.exit(f"Missing file: {shot[key]}")
    OUTPUT.mkdir(exist_ok=True)

    parts, blocks, start = [], [], 0
    for number, shot in enumerate(shots, 1):
        part = make_part(number, shot)
        end = start + duration(part)
        parts.append(part)
        blocks.append(f"{number}\n{stamp(start)} --> {stamp(end)}\n{shot['caption']}\n")
        start = end

    (OUTPUT / "captions.srt").write_text("\n".join(blocks), encoding="utf-8")
    (OUTPUT / "parts.txt").write_text("".join(f"file '{p.name}'\n" for p in parts))
    run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "parts.txt",
        "-vf", "subtitles=captions.srt:force_style='Fontsize=24,Outline=2,MarginV=30'",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le",
        "joined.mov", cwd=OUTPUT)

    m = measure(OUTPUT / "joined.mov")
    correction = (
        f"{LOUDNESS}:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
        f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
        f":offset={m['target_offset']}")
    release = OUTPUT / "release.mp4"
    run("ffmpeg", "-y", "-i", str(OUTPUT / "joined.mov"), "-af", correction,
        "-ar", "48000", "-c:v", "copy", "-c:a", "aac", str(release))

    video = json.loads(run(
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height,r_frame_rate", "-of", "json", str(release)
    ).stdout)["streams"][0]
    seconds = duration(release)
    level = float(measure(release)["input_i"])
    checks = [
        ("Resolution", (video["width"], video["height"]) == (1280, 720),
         f"{video['width']}x{video['height']}"),
        ("FPS", video["r_frame_rate"] == "30/1", video["r_frame_rate"]),
        ("Duration 15-30s", 14.95 <= seconds <= 30.05, f"{seconds:.2f}s"),
        ("Loudness", abs(level + 16) <= 1.5, f"{level} LUFS"),
    ]
    for name, passed, value in checks:
        print(f"{'PASS' if passed else 'FAIL'}  {name}: {value}")
    print(f"Created {release}")


if __name__ == "__main__":
    main()