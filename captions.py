import subprocess
from compose import OUTPUT, SHOTS, duration

# Test captions, one per shot
CAPTIONS = ["This is shot one", "This is shot two", "This is shot three"]


def stamp(seconds):
    ms = round(seconds * 1000)
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


start = 0
blocks = []
for number, (name, text) in enumerate(zip(SHOTS, CAPTIONS), 1):
    end = start + duration(OUTPUT / f"{name}_part.mov")
    blocks.append(f"{number}\n{stamp(start)} --> {stamp(end)}\n{text}\n")
    start = end

(OUTPUT / "captions.srt").write_text("\n".join(blocks), encoding="utf-8")

subprocess.run(
    ["ffmpeg", "-y", "-v", "error", "-i", "final.mp4",
     "-vf", "subtitles=captions.srt:force_style='Fontsize=24,Outline=2,MarginV=30'",
     "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "copy",
     "final_captioned.mp4"],
    cwd=OUTPUT, check=True)

print("Created output\\captions.srt and output\\final_captioned.mp4")