import subprocess
from pathlib import Path

ASSETS = Path("assets")
OUTPUT = Path("output")
SHOTS = ["shot1", "shot2", "shot3"]


def duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True)
    return float(result.stdout)


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *args], check=True)


def make_part(name):
    video = ASSETS / f"{name}.mp4"
    audio = ASSETS / f"{name}.wav"
    # If narration is longer than the clip, the last frame is held.
    # If it is shorter, silence is added.
    length = max(duration(video), duration(audio))
    part = OUTPUT / f"{name}_part.mov"
    filters = (
        "[0:v]scale=1280:720:force_original_aspect_ratio=decrease,"
        "pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,"
        f"tpad=stop_mode=clone:stop_duration={length}[v];"
        "[1:a]apad[a]"
    )
    ffmpeg("-i", str(video), "-i", str(audio), "-filter_complex", filters,
           "-map", "[v]", "-map", "[a]", "-t", str(length),
           "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2", str(part))
    return part


def main():
    OUTPUT.mkdir(exist_ok=True)
    parts = [make_part(name) for name in SHOTS]
    listing = OUTPUT / "parts.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in parts))
    final = OUTPUT / "final.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(listing),
           "-c:v", "copy", "-c:a", "aac", str(final))
    print(f"Created {final} ({duration(final):.2f} seconds)")


if __name__ == "__main__":
    main()