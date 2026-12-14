# -*- coding: utf-8 -*-
"""用分段 atrim + afade + concat 制作 60 秒音乐轨（避免 volume 表达式 NaN）。"""
import subprocess

FF = r"C:\Users\lime\AppData\Local\Doubao\User Data\sandbox_runtime\bases\fa694f517e5995233c80a9a8db5212c2\python\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe"
W = r"D:\漫剧\星落之丘\制作包_星落之丘_1202\_work"

fc = (
    # ---- BGM 切 4 段，42-45 骤停、45-47 再起、58.5-60 淡出 ----
    "[0:a]asplit=4[b1][b2][b3][b4];"
    "[b1]atrim=0:42,asetpts=PTS-STARTPTS[s1];"
    "[b2]atrim=42:45,asetpts=PTS-STARTPTS,afade=t=out:st=0:d=3[s2];"
    "[b3]atrim=45:58.5,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=2[s3];"
    "[b4]atrim=58.5:60,asetpts=PTS-STARTPTS,afade=t=out:st=0:d=1.5[s4];"
    "[s1][s2][s3][s4]concat=n=4:v=0:a=1[bg];"
    # ---- 雨声：28-48s，淡入 4s、43-48 淡出，定位到 28s ----
    "[2:a]atrim=28:48,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=4,"
    "afade=t=out:st=15:d=5,adelay=28000:all=1[rn];"
    # ---- 海浪：全程 0.55，58s 起再叠一层抬近 ----
    "[1:a]asplit=2[oa][ob];"
    "[oa]volume=0.55[oc1];"
    "[ob]atrim=58:60,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=2,"
    "volume=0.5,adelay=58000:all=1[oc2];"
    "[oc1][oc2]amix=inputs=2:normalize=0[oc];"
    # ---- 总混 ----
    "[bg][oc][rn]amix=inputs=3:normalize=0:duration=first,"
    "alimiter=limit=0.95,pan=stereo|c0=c0|c1=c0[a]"
)

cmd = [
    FF, "-y",
    "-i", W + r"\anewlife.wav",
    "-i", W + r"\ocean.wav",
    "-i", W + r"\rain.wav",
    "-filter_complex", fc,
    "-map", "[a]", "-t", "60",
    "-c:a", "aac", "-b:a", "192k",
    W + r"\music.m4a",
]
r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
print("return", r.returncode)
print("music ok" if r.returncode == 0 else r.stderr[-1200:])
