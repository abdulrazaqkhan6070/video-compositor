# Video Compositor & Captioning Engine

Stitches video clips and narration into one captioned MP4 using Python and FFmpeg.

## Requirements
- Python 3
- FFmpeg and ffprobe on PATH

## Run
```
python pipeline.py manifest.json
```
The video and audio files listed in `manifest.json` must exist (not included in this repo).

## Output
- `output/release.mp4`: final video with burned-in captions
- `output/captions.srt`: subtitle file

## Checks
1280x720, 30 FPS, 15-30s duration, loudness -16 LUFS (within 1.5)

## Status
Tested with dummy clips. The manifest format is a placeholder until the team schema is shared.
