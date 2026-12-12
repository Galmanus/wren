"""Cuts each scene clip to its planned seconds and joins them into one silent video.
python3 video/assemble.py <clips dir> <out.mp4> [seconds.json]
seconds.json, optional, overrides the length of each scene (for example measured from the narration later): {"letter": 19.4, ...}"""
import json, os, subprocess, sys
clips, out = sys.argv[1], sys.argv[2]
scenes = json.load(open(os.path.join(os.path.dirname(__file__), "scenes.json")))
override = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
lst = os.path.join(clips, "list.txt"); total = 0
with open(lst, "w") as f:
    for k, sc in enumerate(scenes):
        name = f"{k + 1:02d}-" + "".join(c if c.isalnum() else "-" for c in sc["name"].lower())
        clip = os.path.join(clips, name + ".mp4"); secs = override.get(sc["name"], sc["seconds"])
        assert os.path.exists(clip), clip
        f.write(f"file '{os.path.abspath(clip)}'\noutpoint {secs}\n"); total += secs
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", out], check=True)
print("planned seconds", total)
