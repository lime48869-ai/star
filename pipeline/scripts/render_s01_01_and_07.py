"""Render S01-01 (RIFE v4.6 GPU 2K 30fps from A1.mp4) and S01-07 (native 2K 30fps living rack-focus chalkboard),
plus export the 6 locally generated S01-M1 keyframes as clean 2K JPGs for Google Flow upload.
"""
from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FFMPEG = r"D:\Codex\outputs\mingtian-ep01-render\deps\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v7.1.exe"
RIFE_EXE = r"D:\漫剧\星落之丘\正片制作\tools\rife-ncnn-vulkan-20221029-windows\rife-ncnn-vulkan.exe"
ROOT = Path(r"D:\漫剧\星落之丘\正片制作")
KEY_DIR = ROOT / "S01_分镜原画"
RAW_DIR = ROOT / "S01_动态素材"
WORK_DIR = ROOT / "S01_母版工作"
UP_DIR = ROOT / "S01_待上传Flow原画"
A1_MP4 = Path(r"D:\漫剧\星落之丘\制作包_星落之丘_1202\_work\clips\A1.mp4")
FONT_CHALK = r"C:\Windows\Fonts\simkai.ttf"

for d in (RAW_DIR, WORK_DIR, UP_DIR):
    d.mkdir(parents=True, exist_ok=True)

W, H = 2560, 1440


def run_ff(args: list[str], desc: str):
    print(f"[FFmpeg] {desc}...", flush=True)
    subprocess.run([FFMPEG, "-v", "error", "-y", *args], check=True)


def verify_framehash(mp4: Path, expected_frames: int) -> int:
    out = subprocess.check_output(
        [FFMPEG, "-v", "error", "-i", str(mp4), "-map", "0:v:0", "-an", "-f", "framehash", "-hash", "sha256", "-"],
        text=True,
    )
    rows = [r.split(",") for r in out.splitlines() if r and not r.startswith("#")]
    pts = [int(r[2]) for r in rows]
    durs = [int(r[3]) for r in rows]
    uniq = len(set(r[-1].strip() for r in rows))
    assert "#dimensions 0: 2560x1440" in out, f"{mp4.name}: wrong dimensions"
    assert "#tb 0: 1/30" in out, f"{mp4.name}: wrong timebase"
    assert len(rows) == expected_frames, f"{mp4.name}: expected {expected_frames}, got {len(rows)}"
    assert pts == list(range(expected_frames)) and all(d == 1 for d in durs), f"{mp4.name}: non-contiguous PTS"
    print(f"  [PASS] {mp4.name}: 2560x1440, 30.000fps CFR, {expected_frames}f, {uniq} unique, 0 drops", flush=True)
    return uniq


def render_s01_01():
    """RIFE v4.6 GPU 24->30fps interpolation of A1.mp4 first 4.000s -> 120 frames 2K 30fps."""
    target_frames = 120
    norm_out = WORK_DIR / "norm_S01_01.mp4"
    prev_out = RAW_DIR / "S01_01_海湾望丘_4s_2K30fps.mp4"

    with tempfile.TemporaryDirectory() as tmp:
        td = Path(tmp)
        in_dir = td / "in"
        out_dir = td / "out"
        in_dir.mkdir()
        out_dir.mkdir()

        run_ff(["-i", str(A1_MP4), "-t", "4.000", "-vsync", "0", str(in_dir / "f_%05d.png")], "Extract A1.mp4 4.0s frames")
        n_in = len(list(in_dir.glob("f_*.png")))
        print(f"  S01-01 extracted {n_in} frames -> RIFE v4.6 GPU -> {target_frames} frames...", flush=True)

        subprocess.run(
            [RIFE_EXE, "-i", str(in_dir), "-o", str(out_dir), "-g", "0", "-m", "rife-v4.6", "-n", str(target_frames), "-j", "2:2:2"],
            check=True,
        )
        n_rife = len(list(out_dir.glob("*.png")))
        assert n_rife == target_frames, f"RIFE emitted {n_rife} frames, expected {target_frames}"

        run_ff(
            [
                "-framerate", "30",
                "-start_number", "1",
                "-i", str(out_dir / "%08d.png"),
                "-vf", "scale=2560:1440:flags=lanczos,unsharp=3:3:0.25:3:3:0.0,eq=contrast=1.015:saturation=1.01,scale=out_color_matrix=bt709,format=yuv420p",
                "-frames:v", str(target_frames),
                "-r", "30",
                "-c:v", "libx264", "-crf", "14", "-preset", "medium",
                "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                "-movflags", "+faststart",
                str(norm_out),
            ],
            "Encode S01-01 RIFE -> 2560x1440 30fps CFR (120f)",
        )
    shutil.copy2(norm_out, prev_out)
    verify_framehash(norm_out, target_frames)


def find_perspective_coeffs(dst_pts, src_pts):
    matrix = []
    for p_dst, p_src in zip(dst_pts, src_pts):
        x, y = p_dst
        X, Y = p_src
        matrix.append([x, y, 1, 0, 0, 0, -X * x, -X * y])
        matrix.append([0, 0, 0, x, y, 1, -Y * x, -Y * y])
    A = np.array(matrix, dtype=np.float64)
    B = np.array([c for pt in src_pts for c in pt], dtype=np.float64)
    return tuple(np.linalg.solve(A, B).tolist())


def build_s01_07_sharp_master() -> Image.Image:
    plate_im = Image.open(KEY_DIR / "S01_07_clean_plate.png").convert("RGB")
    rng = np.random.default_rng(20261205)
    cw, ch = 1200, 900
    chalk_layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(chalk_layer)

    f_title = ImageFont.truetype(FONT_CHALK, 122)
    f_sub = ImageFont.truetype(FONT_CHALK, 68)
    f_date = ImageFont.truetype(FONT_CHALK, 66)
    f_time = ImageFont.truetype(FONT_CHALK, 58)

    def draw_centered(y, text, font, fill, x_shift=0):
        bbox = cd.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        x = (cw - tw) // 2 + x_shift
        cd.text((x + 2, y + 2), text, font=font, fill=(fill[0], fill[1], fill[2], 70))
        cd.text((x, y), text, font=font, fill=fill)

    draw_centered(105, "潮汐流星雨", f_title, (245, 243, 234, 240), x_shift=40)
    cd.line([(210, 260), (1055, 255)], fill=(235, 232, 220, 170), width=4)
    draw_centered(320, "十七年一遇 · 只留七分钟", f_sub, (242, 240, 230, 230), x_shift=18)
    draw_centered(475, "今年：八月二十三日", f_date, (250, 238, 195, 238), x_shift=15)
    draw_centered(595, "19:12 – 19:19", f_sub, (252, 244, 210, 242), x_shift=15)
    draw_centered(715, "（镇图书室预报）", f_time, (226, 225, 216, 205), x_shift=15)

    arr = np.array(chalk_layer, dtype=np.float32)
    grain = rng.uniform(0.74, 1.04, size=(ch, cw))
    grain_im = Image.fromarray(np.clip(grain * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    grain_s = np.array(grain_im, dtype=np.float32) / 255.0
    arr[:, :, 3] = np.clip(arr[:, :, 3] * (0.78 + 0.25 * grain_s), 0, 255)

    chalk_textured = Image.fromarray(arr.astype(np.uint8), "RGBA")
    chalk_glow = chalk_textured.filter(ImageFilter.GaussianBlur(2.2))
    glow_arr = np.array(chalk_glow, dtype=np.float32)
    glow_arr[:, :, 3] *= 0.28
    chalk_final = Image.alpha_composite(Image.fromarray(glow_arr.astype(np.uint8), "RGBA"), chalk_textured)

    src_cb = [(0, 0), (cw, 0), (cw, ch), (0, ch)]
    dst_cb = [(1390, 305), (2335, 235), (2302, 1090), (1345, 1042)]
    coeffs = find_perspective_coeffs(dst_cb, src_cb)
    warped = chalk_final.transform((W, H), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)

    p_arr = np.array(plate_im, dtype=np.int16)
    w_arr = np.array(warped, dtype=np.float32)
    ivy_zone = np.zeros((H, W), dtype=bool)
    ivy_zone[200:520, 1280:1720] = True
    is_ivy = ivy_zone & (((p_arr[:, :, 1] - p_arr[:, :, 2]) > 14) | (p_arr[:, :, 1] > 92))
    ivy_mask_im = Image.fromarray((is_ivy.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(1.2))
    ivy_alpha = np.array(ivy_mask_im, dtype=np.float32) / 255.0
    w_arr[:, :, 3] *= (1.0 - ivy_alpha)

    return Image.alpha_composite(plate_im.convert("RGBA"), Image.fromarray(w_arr.astype(np.uint8), "RGBA")).convert("RGB")


def render_s01_07():
    """Render 150-frame (5.000s) living 2K 30fps optical rack-focus & smooth push-in on S01-07 chalkboard."""
    total_frames = 150
    norm_out = WORK_DIR / "norm_S01_07.mp4"
    prev_out = RAW_DIR / "S01_07_窗柱黑板拉焦_5s_2K30fps.mp4"

    sharp_im = build_s01_07_sharp_master()
    sharp_arr = np.array(sharp_im, dtype=np.float32)
    blur_bg_arr = np.array(sharp_im.filter(ImageFilter.GaussianBlur(radius=6.2)), dtype=np.float32)
    blur_fg_arr = np.array(sharp_im.filter(ImageFilter.GaussianBlur(radius=2.8)), dtype=np.float32)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # Foreground tabletop & brochure mask (lower-left)
    fg_y = np.clip((yy - 1010.0) / 230.0, 0.0, 1.0)
    fg_x = np.clip((1850.0 - xx) / 650.0, 0.0, 1.0)
    fg_weight = np.clip(fg_y * (0.35 + 0.65 * fg_x), 0.0, 1.0)[:, :, None]

    # Pre-generate gentle sunlit dust motes + sea sparkle seeds
    rng = np.random.default_rng(20260823)
    n_motes = 28
    mote_x0 = rng.uniform(950, 2320, n_motes)
    mote_y0 = rng.uniform(180, 1180, n_motes)
    mote_r = rng.uniform(1.8, 4.2, n_motes)
    mote_vx = rng.uniform(4.5, 13.0, n_motes)
    mote_vy = rng.uniform(-7.0, 4.0, n_motes)
    mote_ph = rng.uniform(0, 2 * math.pi, n_motes)

    n_glints = 22
    glint_x = rng.uniform(270, 880, n_glints)
    glint_y = rng.uniform(560, 890, n_glints)
    glint_ph = rng.uniform(0, 2 * math.pi, n_glints)
    glint_sp = rng.uniform(2.2, 4.5, n_glints)

    print(f"[Render] S01-07 living 2K 30fps rack-focus ({total_frames} frames)...", flush=True)
    cmd = [
        FFMPEG, "-v", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
        "-vf", "eq=contrast=1.015:saturation=1.01,scale=out_color_matrix=bt709,format=yuv420p",
        "-frames:v", str(total_frames),
        "-r", "30",
        "-c:v", "libx264", "-crf", "14", "-preset", "medium",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-movflags", "+faststart",
        str(norm_out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    try:
        for i in range(total_frames):
            t = i / 30.0
            # Rack-focus progress: 0.0s -> 1.55s smooth cubic ease-in-out
            u_f = min(1.0, t / 1.55)
            focus = u_f * u_f * (3.0 - 2.0 * u_f)

            # Push-in progress: 0.0 -> 1.65s main push (0 -> 0.082), then 1.65 -> 5.0s gentle breathing (0.082 -> 0.098)
            if t <= 1.65:
                u_p = t / 1.65
                push = 0.082 * (u_p * u_p * (3.0 - 2.0 * u_p))
            else:
                push = 0.082 + 0.016 * ((t - 1.65) / (5.0 - 1.65))

            # Blend optical rack-focus:
            # At focus=0: foreground sharp, background blurred_bg
            # At focus=1: background tack-sharp, extreme bottom-left softly blurred_fg
            bg_now = blur_bg_arr * (1.0 - focus) + sharp_arr * focus
            fg_now = sharp_arr * (1.0 - 0.65 * focus) + blur_fg_arr * (0.65 * focus)
            frame_arr = fg_now * fg_weight + bg_now * (1.0 - fg_weight)

            # Add delicate sea sunlight glints outside the green window
            for gx, gy, gph, gsp in zip(glint_x, glint_y, glint_ph, glint_sp):
                amp = (0.5 + 0.5 * math.sin(gsp * t + gph)) ** 3 * 55.0
                ix, iy = int(gx), int(gy)
                frame_arr[iy - 1:iy + 2, ix - 4:ix + 5, :] += amp

            # Add warm sunlit dust motes drifting across the sunlit wood & chalkboard
            for mx0, my0, mr, mvx, mvy, mph in zip(mote_x0, mote_y0, mote_r, mote_vx, mote_vy, mote_ph):
                mx = int(mx0 + mvx * t + 6.0 * math.sin(0.9 * t + mph))
                my = int(my0 + mvy * t + 4.0 * math.cos(0.7 * t + mph))
                r = int(math.ceil(mr))
                if r + 1 < mx < W - r - 1 and r + 1 < my < H - r - 1:
                    alpha = (0.30 + 0.25 * math.sin(1.4 * t + mph)) * (0.35 + 0.65 * focus)
                    patch_y, patch_x = np.ogrid[-r:r + 1, -r:r + 1]
                    dist2 = (patch_x * patch_x + patch_y * patch_y) / (mr * mr + 1e-5)
                    w_m = np.clip(1.0 - dist2, 0.0, 1.0) * alpha
                    sub = frame_arr[my - r:my + r + 1, mx - r:mx + r + 1, :]
                    sub[:, :, 0] += w_m * 95.0
                    sub[:, :, 1] += w_m * 82.0
                    sub[:, :, 2] += w_m * 52.0

            frame_im = Image.fromarray(np.clip(frame_arr, 0, 255).astype(np.uint8), "RGB")

            # Smooth sub-pixel cinema push-in anchored toward the right-center chalkboard
            scale = 1.0 - push
            cw = W * scale
            ch = H * scale
            x0 = (W - cw) * 0.88
            y0 = (H - ch) * 0.36
            out_im = frame_im.transform(
                (W, H),
                Image.Transform.EXTENT,
                (x0, y0, x0 + cw, y0 + ch),
                resample=Image.Resampling.BICUBIC,
            )
            proc.stdin.write(out_im.tobytes())
    finally:
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg failed encoding S01-07 with code {rc}")

    shutil.copy2(norm_out, prev_out)
    verify_framehash(norm_out, total_frames)


def export_upload_jpgs():
    pairs = [
        ("S01_03A_start.png", "01_S01_03A_start.jpg"),
        ("S01_03B_end.png", "02_S01_03B_end.jpg"),
        ("S01_04A_start.png", "03_S01_04A_start.jpg"),
        ("S01_05A_start.png", "04_S01_05A_start.jpg"),
        ("S01_05B_end.png", "05_S01_05B_end.jpg"),
        ("S01_06A_start.png", "06_S01_06A_start.jpg"),
    ]
    for src_name, dst_name in pairs:
        im = Image.open(KEY_DIR / src_name).convert("RGB")
        im.save(UP_DIR / dst_name, "JPEG", quality=95, optimize=True)
    print(f"Exported {len(pairs)} 2K JPG keyframes to {UP_DIR}", flush=True)


if __name__ == "__main__":
    export_upload_jpgs()
    render_s01_01()
    render_s01_07()
