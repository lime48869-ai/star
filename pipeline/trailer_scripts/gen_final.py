# -*- coding: utf-8 -*-
"""最终合成：60s 画面 + 日文字幕 + 音乐轨（BGM/海浪/雨声）。"""
import subprocess

FF = r"C:\Users\lime\AppData\Local\Doubao\User Data\sandbox_runtime\bases\fa694f517e5995233c80a9a8db5212c2\python\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe"
W = r"D:\漫剧\星落之丘\制作包_星落之丘_1202\_work"
OUT = r"D:\漫剧\星落之丘\制作包_星落之丘_1202\星落之丘_一分钟预告片.mp4"

cmd = [
    FF, "-y",
    "-i", W + r"\video_silent.mp4",
    "-i", W + r"\music.m4a",
    "-vf", "ass=subs.ass",
    "-map", "0:v:0", "-map", "1:a:0",
    "-c:v", "libx264", "-crf", "17", "-preset", "medium",
    "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
    "-t", "60",
    OUT,
]
r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                   errors="ignore", cwd=W)
print("return", r.returncode)
print("FINAL OK ->", OUT) if r.returncode == 0 else print(r.stderr[-1500:])
