import json
import subprocess
from compose import OUTPUT, duration

SOURCE = OUTPUT / "final_captioned.mp4"
RELEASE = OUTPUT / "release.mp4"
TARGET = "loudnorm=I=-16:TP=-1.5:LRA=11"


def loudness(path, filters):
    result = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-vn",
         "-af", f"{filters}:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True)
    text = result.stderr
    return json.loads(text[text.rindex("{"):text.rindex("}") + 1])


# Pass 1 measures the audio, pass 2 corrects it
m = loudness(SOURCE, TARGET)
correction = (
    f"{TARGET}:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
    f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
    f":offset={m['target_offset']}"
)
subprocess.run(
    ["ffmpeg", "-y", "-v", "error", "-i", str(SOURCE), "-af", correction,
     "-ar", "48000", "-c:v", "copy", "-c:a", "aac", str(RELEASE)],
    check=True)

probe = subprocess.run(
    ["ffprobe", "-v", "error", "-select_streams", "v:0",
     "-show_entries", "stream=width,height,r_frame_rate",
     "-of", "json", str(RELEASE)],
    capture_output=True, text=True, check=True)
video = json.loads(probe.stdout)["streams"][0]
seconds = duration(RELEASE)
level = float(loudness(RELEASE, TARGET)["input_i"])

checks = [
    ("Resolution 1280x720", (video["width"], video["height"]) == (1280, 720),
     f"{video['width']}x{video['height']}"),
    ("30 FPS", video["r_frame_rate"] == "30/1", video["r_frame_rate"]),
    ("Duration 15-30s", 14.95 <= seconds <= 30.05, f"{seconds:.2f}s"),
    ("Loudness -16 LUFS (+/-1.5)", abs(level + 16) <= 1.5, f"{level} LUFS"),
]
for name, passed, value in checks:
    print(f"{'PASS' if passed else 'FAIL'}  {name}: {value}")