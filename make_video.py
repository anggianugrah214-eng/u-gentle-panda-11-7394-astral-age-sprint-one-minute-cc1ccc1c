#!/usr/bin/env python3
"""Assemble Astral Age: a 60-second vertical pilot for the make.fun bounty
u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.

The six shots are original AI-generated video clips (prompts recorded below,
one clip per shot, ~10 s each, 720x1280, 24 fps). This program:
  1. scales each clip to 1080x1920 and concatenates them in story order,
  2. synthesises an original ambient New Age pad soundtrack with ffmpeg
     (four slow chords + low drone + shimmer; no borrowed music),
  3. writes video.mp4 (H.264 + AAC, 60 s, vertical),
  4. makes keyframes.jpg with exactly the kit's ffmpeg/ffprobe commands.

Usage: python3 make_video.py [clips_dir] [out_dir]
Defaults: clips_dir=clips, out_dir=. (writes video.mp4 + keyframes.jpg here)
"""
import os
import subprocess
import sys

CLIPS = [
    "media-generation-astral-01-ridge-0-9fdad1a7-a6a5-4b81-8713-c9189feee1a8.mp4",
    "media-generation-astral-02-sigils-0-6328e403-6e06-427a-bb19-7dae3807d583.mp4",
    "media-generation-astral-03-temple-ship-0-3aebae4a-e61d-4def-9e16-1d9c46600672.mp4",
    "media-generation-astral-04-portal-0-0af43234-f867-4740-8343-acad059dd69d.mp4",
    "media-generation-astral-05-constellations-0-7d136563-257d-4999-90b2-60640d4e46f6.mp4",
    "media-generation-astral-06-return-0-71b2aa66-d4cb-4014-93aa-1ffd2392d1df.mp4",
]

# The generation prompt behind each shot (same hooded traveller throughout:
# violet cloak, face hidden in shadow; 1980s New Age space magic fantasy).
PROMPTS = [
    "Hooded traveller in a flowing violet cloak on a glowing crystal ridge "
    "under twin moons, purple and teal nebula sky, slow push-in.",
    "Traveller raises a hand; a ring of glowing golden star-sigils ignites "
    "and spins around them.",
    "Chrome geometric temple-ship with glowing gold edges drifts through a "
    "purple and pink nebula.",
    "Traveller walks through a shimmering golden portal between two tall "
    "carved standing stones.",
    "Traveller arms open as constellations swirl and dance around them in "
    "spirals of gold and cyan light.",
    "Traveller turns back toward camera on the ridge as stars form a great "
    "golden spiral above, twin moons on the horizon.",
]

# One 15 s chord per shot-pair: Am, F, C, G (frequencies in Hz).
CHORDS = [
    [110.00, 130.81, 164.81, 220.00],   # Am
    [87.31, 110.00, 130.81, 174.61],    # F
    [130.81, 164.81, 196.00, 261.63],   # C
    [98.00, 123.47, 146.83, 196.00],    # G
]


def run(cmd, **kw):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, **kw)


def chord_expr(freqs):
    terms = "+".join(
        f"{0.16 if i < 3 else 0.07}*sin(2*PI*{f}*t)" for i, f in enumerate(freqs)
    )
    return terms


def build_audio(tmpdir, duration=60.0):
    """Synthesise the 60 s ambient pad: 4 chords, drone, shimmer."""
    segs = []
    for i, freqs in enumerate(CHORDS):
        seg = os.path.join(tmpdir, f"chord{i}.wav")
        run([
            "ffmpeg", "-v", "error", "-y", "-f", "lavfi",
            "-i", f"aevalsrc='{chord_expr(freqs)}':d=15",
            "-af", "afade=t=in:st=0:d=3,afade=t=out:st=12:d=3,aresample=44100",
            seg,
        ])
        segs.append(seg)
    chords = os.path.join(tmpdir, "chords.wav")
    with open(os.path.join(tmpdir, "list.txt"), "w") as f:
        for s in segs:
            # Concat demuxer resolves relative paths against the list file's
            # directory, so write absolute paths.
            f.write(f"file '{os.path.abspath(s)}'\n")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
         "-i", os.path.join(tmpdir, "list.txt"), "-c", "copy", chords])
    # Low drone (55 Hz) + slow shimmer (880 Hz, gentle tremolo) under it.
    audio = os.path.join(tmpdir, "audio.wav")
    run([
        "ffmpeg", "-v", "error", "-y",
        "-i", chords,
        "-f", "lavfi", "-i", "aevalsrc='0.10*sin(2*PI*55*t)':d=60",
        "-f", "lavfi", "-i",
        "aevalsrc='0.03*sin(2*PI*880*t)*(0.6+0.4*sin(2*PI*0.2*t))':d=60",
        "-filter_complex",
        "[0:a][1:a][2:a]amix=inputs=3:normalize=0,volume=0.85,aresample=44100",
        "-t", str(duration), audio,
    ])
    return audio


def main():
    clips_dir = sys.argv[1] if len(sys.argv) > 1 else "clips"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "."
    os.makedirs(out_dir, exist_ok=True)
    tmpdir = os.path.join(out_dir, ".tmp-audio")
    os.makedirs(tmpdir, exist_ok=True)

    for name in CLIPS:
        p = os.path.join(clips_dir, name)
        assert os.path.exists(p), f"missing clip: {p}"
    audio = build_audio(tmpdir)

    inputs = []
    filt = []
    for i, name in enumerate(CLIPS):
        inputs += ["-i", os.path.join(clips_dir, name)]
        filt.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,setsar=1,fps=24,format=yuv420p[v{i}]"
        )
    filt.append("".join(f"[v{i}]" for i in range(6)) + "concat=n=6:v=1:a=0[vout]")
    video = os.path.join(out_dir, "video.mp4")
    run([
        "ffmpeg", "-v", "error", "-y", *inputs, "-i", audio,
        "-filter_complex", ";".join(filt),
        "-map", "[vout]", "-map", "6:a",
        "-c:v", "libx264", "-preset", "medium", "-crf", "28",
        "-c:a", "aac", "-b:a", "128k", "-shortest",
        "-movflags", "+faststart", video,
    ])

    # keyframes.jpg with EXACTLY the kit's commands.
    import shutil
    work = os.path.abspath(out_dir)
    d = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", "video.mp4"],
        capture_output=True, text=True, cwd=work, check=True,
    ).stdout.strip()
    print("duration:", d)
    for i in range(8):
        t = subprocess.run(
            ["awk", "-v", f"i={i}", "-v", f"d={d}",
             "BEGIN { printf \"%.3f\", (i + 0.5) * d / 8 }"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        run(["ffmpeg", "-v", "error", "-y", "-ss", t, "-i", "video.mp4",
             "-frames:v", "1", "-vf",
             "scale=248:441:force_original_aspect_ratio=decrease,"
             "pad=248:441:(ow-iw)/2:(oh-ih)/2:black",
             f"still-{i}.png"], cwd=work)
    run(["ffmpeg", "-v", "error", "-y", "-i", "still-%d.png",
         "-vf", "tile=4x2:padding=4:color=black",
         "-frames:v", "1", "-q:v", "3", "keyframes.jpg"], cwd=work)
    for i in range(8):
        os.unlink(os.path.join(work, f"still-{i}.png"))
    shutil.rmtree(tmpdir)
    print("wrote", video, "and", os.path.join(work, "keyframes.jpg"))


if __name__ == "__main__":
    main()
