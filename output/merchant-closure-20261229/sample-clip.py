"""本机已有媒体镜像生成 1 秒无声色块，只写测试副本。"""
from pathlib import Path
import subprocess
target = Path(__file__).resolve().parent / "lab" / "synthetic.mp4"
data = subprocess.check_output([
    "docker", "run", "--pull=never", "--rm", "--network", "none", "--entrypoint", "ffmpeg",
    "akkk-r03-media:20261228", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=128x96:r=8", "-t", "1",
    "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "frag_keyframe+empty_moov", "-f", "mp4", "-"
], timeout=45)
assert data[4:8] == b"ftyp" and b"avc1" in data
target.write_bytes(data)
print("PASS", len(data), "H.264")
