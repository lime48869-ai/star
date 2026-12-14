import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ART_DIR = r"C:\Users\lime\.gemini\antigravity\brain\63931bcc-6dc3-4be8-aefb-0641eaec04b8"
DL_DIR = os.path.join(ART_DIR, "browser_sandbox", "downloads")
OUT_DIR = r"D:\漫剧\星落之丘\正片制作\S01_分镜原画"
os.makedirs(OUT_DIR, exist_ok=True)

FONT_CHALK = r"C:\Windows\Fonts\simkai.ttf"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"

W, H = 2560, 1440


def load_2k(path: str) -> Image.Image:
    im = Image.open(path).convert("RGB")
    w, h = im.size
    target = 16.0 / 9.0
    if abs((w / h) - target) > 0.008:
        if (w / h) > target:
            nw = int(round(h * target))
            x0 = (w - nw) // 2
            im = im.crop((x0, 0, x0 + nw, h))
        else:
            nh = int(round(w / target))
            y0 = (h - nh) // 2
            im = im.crop((0, y0, w, y0 + nh))
    if im.size != (W, H):
        im = im.resize((W, H), Image.Resampling.LANCZOS)
    return im


def find_perspective_coeffs(dst_pts, src_pts):
    """Return 8-tuple for PIL Image.transform(..., Image.Transform.PERSPECTIVE).
    PIL maps each output pixel (x, y) in dst_pts back to input pixel (X, Y) in src_pts.
    """
    matrix = []
    for p_dst, p_src in zip(dst_pts, src_pts):
        x, y = p_dst
        X, Y = p_src
        matrix.append([x, y, 1, 0, 0, 0, -X * x, -X * y])
        matrix.append([0, 0, 0, x, y, 1, -Y * x, -Y * y])
    A = np.array(matrix, dtype=np.float64)
    B = np.array([c for pt in src_pts for c in pt], dtype=np.float64)
    res = np.linalg.solve(A, B)
    return tuple(res.tolist())


def composite_s01_06(base_im: Image.Image) -> Image.Image:
    """Add subtle perspective-matched handwritten Chinese micro-text to the pale-yellow
    sticky note and blank 8th accordion panel on S01_06."""
    out = base_im.copy().convert("RGBA")

    # 1. Pale-yellow sticky note (measured quad on 2560x1440):
    note_w, note_h = 340, 260
    note_canvas = Image.new("RGBA", (note_w, note_h), (0, 0, 0, 0))
    nd = ImageDraw.Draw(note_canvas)
    f_note = ImageFont.truetype(FONT_CHALK, 46)
    f_small = ImageFont.truetype(FONT_CHALK, 38)
    ink = (52, 48, 44, 195)
    nd.text((28, 46), "截稿日：", font=f_note, fill=ink)
    nd.text((28, 108), "8月22日", font=f_note, fill=ink)
    nd.text((130, 174), "— 田姐", font=f_small, fill=(65, 60, 55, 175))

    src_note = [(0, 0), (note_w, 0), (note_w, note_h), (0, note_h)]
    dst_note = [(1726, 120), (1884, 178), (1804, 260), (1642, 202)]
    coeffs = find_perspective_coeffs(dst_note, src_note)
    warped_note = note_canvas.transform((W, H), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)
    out = Image.alpha_composite(out, warped_note)

    # 2. Rightmost blank accordion brochure panel subtle pencil header: "08 窗前站"
    pan_w, pan_h = 360, 260
    pan_canvas = Image.new("RGBA", (pan_w, pan_h), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pan_canvas)
    f_pan = ImageFont.truetype(FONT_CHALK, 42)
    pencil = (78, 78, 84, 155)
    pd.text((48, 34), "08  窗前站", font=f_pan, fill=pencil)
    # Faint thin pencil border box hinting at blank panel slot
    pd.rectangle((42, 96, 326, 232), outline=(105, 105, 112, 105), width=3)

    src_pan = [(0, 0), (pan_w, 0), (pan_w, pan_h), (0, pan_h)]
    dst_pan = [(2248, 328), (2460, 418), (2305, 648), (2092, 546)]
    coeffs_p = find_perspective_coeffs(dst_pan, src_pan)
    warped_pan = pan_canvas.transform((W, H), Image.Transform.PERSPECTIVE, coeffs_p, Image.Resampling.BICUBIC)
    out = Image.alpha_composite(out, warped_pan)

    return out.convert("RGB")


def composite_s01_07(plate_im: Image.Image):
    """Composite crisp, zero-typo, chalk-textured Chinese text onto the blank window-pillar
    chalkboard with perspective homography + ivy-leaf occlusion mask, then render:
      - S01_07A_start.png: wider view with foreground sharp & chalkboard softly out of focus
      - S01_07B_end.png: smooth 9% push-in with chalkboard tack-sharp
    """
    rng = np.random.default_rng(20261205)

    # Render chalk lettering onto a high-res flat slate canvas
    cw, ch = 1200, 900
    chalk_layer = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(chalk_layer)

    f_title = ImageFont.truetype(FONT_CHALK, 122)
    f_sub = ImageFont.truetype(FONT_CHALK, 68)
    f_date = ImageFont.truetype(FONT_CHALK, 66)
    f_time = ImageFont.truetype(FONT_CHALK, 58)

    # Subtle hand-drawn chalk divider lines
    def draw_centered(y, text, font, fill, x_shift=0):
        bbox = cd.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        x = (cw - tw) // 2 + x_shift
        # Soft chalk dust glow underneath
        cd.text((x + 2, y + 2), text, font=font, fill=(fill[0], fill[1], fill[2], 70))
        cd.text((x, y), text, font=font, fill=fill)

    # Keep top-left area slightly clear of hanging ivy leaves (shift title slightly right)
    draw_centered(105, "潮汐流星雨", f_title, (245, 243, 234, 240), x_shift=40)

    # Hand-drawn chalk underline under title
    cd.line([(210, 260), (1055, 255)], fill=(235, 232, 220, 170), width=4)

    draw_centered(320, "十七年一遇 · 只留七分钟", f_sub, (242, 240, 230, 230), x_shift=18)
    draw_centered(475, "今年：八月二十三日", f_date, (250, 238, 195, 238), x_shift=15)
    draw_centered(595, "19:12 – 19:19", f_sub, (252, 244, 210, 242), x_shift=15)
    draw_centered(715, "（镇图书室预报）", f_time, (226, 225, 216, 205), x_shift=15)

    # Apply subtle procedural chalk grain (slight alpha speckling for real chalk-on-slate feel)
    arr = np.array(chalk_layer, dtype=np.float32)
    grain = rng.uniform(0.74, 1.04, size=(ch, cw))
    # Smooth grain slightly so strokes stay crisp and legible
    grain_im = Image.fromarray(np.clip(grain * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    grain_s = np.array(grain_im, dtype=np.float32) / 255.0
    arr[:, :, 3] = np.clip(arr[:, :, 3] * (0.78 + 0.25 * grain_s), 0, 255)

    # Subtle chalk smudge halo
    chalk_textured = Image.fromarray(arr.astype(np.uint8), "RGBA")
    chalk_glow = chalk_textured.filter(ImageFilter.GaussianBlur(2.2))
    glow_arr = np.array(chalk_glow, dtype=np.float32)
    glow_arr[:, :, 3] *= 0.28
    chalk_final = Image.alpha_composite(Image.fromarray(glow_arr.astype(np.uint8), "RGBA"), chalk_textured)

    # Perspective quad matching the inner black slate of s01_07_plate (2560x1440)
    # Inner wood frame corners visually verified on s01_07_plate:
    # TL=(1360, 275), TR=(2365, 200), BR=(2330, 1120), BL=(1308, 1068)
    src_cb = [(0, 0), (cw, 0), (cw, ch), (0, ch)]
    dst_cb = [(1390, 305), (2335, 235), (2302, 1090), (1345, 1042)]
    coeffs = find_perspective_coeffs(dst_cb, src_cb)
    warped = chalk_final.transform((W, H), Image.Transform.PERSPECTIVE, coeffs, Image.Resampling.BICUBIC)

    # Protect hanging green ivy leaves in top-left corner of chalkboard so leaves sit OVER chalk
    p_arr = np.array(plate_im, dtype=np.int16)
    w_arr = np.array(warped, dtype=np.float32)
    ivy_zone = np.zeros((H, W), dtype=bool)
    ivy_zone[200:520, 1280:1720] = True
    # Ivy leaves are greenish or bright sunlit yellow-green compared to dark slate
    is_ivy = ivy_zone & (((p_arr[:, :, 1] - p_arr[:, :, 2]) > 14) | (p_arr[:, :, 1] > 92))
    # Feather ivy mask slightly
    ivy_mask_im = Image.fromarray((is_ivy.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(1.2))
    ivy_alpha = np.array(ivy_mask_im, dtype=np.float32) / 255.0
    w_arr[:, :, 3] *= (1.0 - ivy_alpha)

    sharp_full = Image.alpha_composite(plate_im.convert("RGBA"), Image.fromarray(w_arr.astype(np.uint8), "RGBA")).convert("RGB")

    # Build S01_07A_start.png: foreground wood table & white brochure sharp, chalkboard & bay softly out-of-focus
    blurred_bg = sharp_full.filter(ImageFilter.GaussianBlur(radius=6.2))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # Foreground tabletop lies in lower-left (y > 1060, x < 1750); smooth transition upward/rightward
    fg_y = np.clip((yy - 1010.0) / 230.0, 0.0, 1.0)
    fg_x = np.clip((1850.0 - xx) / 650.0, 0.0, 1.0)
    fg_weight = np.clip(fg_y * (0.35 + 0.65 * fg_x), 0.0, 1.0)
    a_arr = np.array(sharp_full, dtype=np.float32) * fg_weight[:, :, None] + np.array(blurred_bg, dtype=np.float32) * (1.0 - fg_weight[:, :, None])
    s01_07a = Image.fromarray(np.clip(a_arr, 0, 255).astype(np.uint8), "RGB")

    # Build S01_07B_end.png: smooth 9% push-in toward the chalkboard with tack-sharp focus on chalkboard
    # Crop slightly right-shifted toward chalkboard while keeping 16:9
    crop_w = int(round(W * 0.91))
    crop_h = int(round(H * 0.91))
    x0 = W - crop_w - 20  # favor right side (chalkboard) while keeping green window on left
    y0 = 48
    pushed = sharp_full.crop((x0, y0, x0 + crop_w, y0 + crop_h)).resize((W, H), Image.Resampling.LANCZOS)
    # Subtle foreground bottom-left softness in end frame to complete rack-focus feel
    soft_fg = pushed.filter(ImageFilter.GaussianBlur(radius=2.8))
    fg_end = np.clip((yy - 1220.0) / 180.0, 0.0, 1.0) * np.clip((1200.0 - xx) / 600.0, 0.0, 1.0) * 0.7
    b_arr = np.array(soft_fg, dtype=np.float32) * fg_end[:, :, None] + np.array(pushed, dtype=np.float32) * (1.0 - fg_end[:, :, None])
    s01_07b = Image.fromarray(np.clip(b_arr, 0, 255).astype(np.uint8), "RGB")

    return sharp_full, s01_07a, s01_07b


def make_mode_badge_frame(base_im: Image.Image, zoom_ratio: float, focus_anchor, badge_title: str, badge_sub: str) -> Image.Image:
    """Create a clearly labeled preview thumbnail for single-start-frame shots in the contact sheet."""
    im = base_im.copy()
    if zoom_ratio < 1.0:
        cw = int(round(W * zoom_ratio))
        ch = int(round(H * zoom_ratio))
        cx, cy = focus_anchor
        x0 = max(0, min(W - cw, int(cx - cw / 2)))
        y0 = max(0, min(H - ch, int(cy - ch / 2)))
        im = im.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.Resampling.LANCZOS)
    im_rgba = im.convert("RGBA")
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    # Clean bottom banner
    od.rectangle((0, H - 220, W, H), fill=(15, 23, 36, 205))
    f1 = ImageFont.truetype(FONT_BOLD, 56)
    f2 = ImageFont.truetype(FONT_REG, 40)
    od.text((64, H - 188), badge_title, font=f1, fill=(134, 239, 172, 255))
    od.text((64, H - 104), badge_sub, font=f2, fill=(226, 232, 240, 255))
    return Image.alpha_composite(im_rgba, overlay).convert("RGB")


def main():
    # Clean up temporary jpg duplicate if present
    dup_jpg = os.path.join(OUT_DIR, "S01_02A_start.jpg")
    if os.path.exists(dup_jpg):
        os.remove(dup_jpg)

    # Standardize all 2K frames
    sources = {
        "S01_03A_start.png": os.path.join(ART_DIR, "s01_03a_start_1796528808416.jpg"),
        "S01_03B_end.png": os.path.join(ART_DIR, "s01_03b_end_1796529029519.jpg"),
        "S01_04A_start.png": os.path.join(ART_DIR, "s01_04a_start_1796528961360.jpg"),
        "S01_04B_end.png": os.path.join(DL_DIR, "Grandmother_operating_desk_fan_7bf123f3_2K.jpg"),
        "S01_05A_start.png": os.path.join(ART_DIR, "s01_05a_start_1796528890712.jpg"),
        "S01_05B_end.png": os.path.join(ART_DIR, "s01_05a_start_1796528803241.jpg"),
    }
    for name, src in sources.items():
        im = load_2k(src)
        out_p = os.path.join(OUT_DIR, name)
        im.save(out_p, "PNG")
        print("Saved:", name, im.size)

    # S01-02B generated via Codex native image generator (3x hand-anatomy verified) -> 2K PNG
    codex_02b = r"C:\Users\lime\.codex\generated_images\01a2750e-2cad-76a0-bd82-ab4c09d51f99\exec-83ef7c38-2e35-4e67-84f3-407f372f724a.png"
    im2b = load_2k(codex_02b)
    im2b.save(os.path.join(OUT_DIR, "S01_02B_end.png"), "PNG")
    print("Saved: S01_02B_end.png", im2b.size)

    # S01-06A & S01-06B (Codex native image generator) with crisp subtle 2K sticky note + accordion panel header
    im6_raw = load_2k(os.path.join(ART_DIR, "s01_06a_start_1796529032437.jpg"))
    im6_comp = composite_s01_06(im6_raw)
    im6_comp.save(os.path.join(OUT_DIR, "S01_06A_start.png"), "PNG")
    print("Saved: S01_06A_start.png", im6_comp.size)

    codex_06b = r"C:\Users\lime\.codex\generated_images\01a274f4-568a-7610-80bc-6ca95af5927e\exec-aa1aa704-62d3-4a06-8ab6-7a52e0881061.png"
    im6b_raw = load_2k(codex_06b)
    im6b_comp = composite_s01_06(im6b_raw)
    im6b_comp.save(os.path.join(OUT_DIR, "S01_06B_end.png"), "PNG")
    print("Saved: S01_06B_end.png", im6b_comp.size)

    # S01-07 clean plate + 2K chalk typography + rack focus start/end
    im7_plate = load_2k(os.path.join(ART_DIR, "s01_07_plate_1796528785288.jpg"))
    im7_plate.save(os.path.join(OUT_DIR, "S01_07_clean_plate.png"), "PNG")
    _, im7_a, im7_b = composite_s01_07(im7_plate)
    im7_a.save(os.path.join(OUT_DIR, "S01_07A_start.png"), "PNG")
    im7_b.save(os.path.join(OUT_DIR, "S01_07B_end.png"), "PNG")
    print("Saved: S01_07A_start.png & S01_07B_end.png", im7_a.size)

    # Build 7-row x 2-column dark studio contact sheet
    rows = [
        (
            "S01-01｜00.0–04.0s (4.0s)｜海湾望丘推进（对齐预告 A1）",
            "左歪松右砖红领白矮塔 · 盛夏积云慢移 · 海浪远蝉 J-Cut 2B 铅笔「沙沙」",
            Image.open(os.path.join(OUT_DIR, "S01_01A_start.png")).convert("RGB"),
            Image.open(os.path.join(OUT_DIR, "S01_01B_end.png")).convert("RGB"),
            "开始帧 (Start)", "结束帧 (End)",
        ),
        (
            "S01-02｜04.0–08.5s (4.5s)｜海风叩绿窗与硬纸杯垫稳窗",
            "青绿四格窗轻敲「叩、叩」· 林汐头不抬左手按停铅笔，抄对折杯垫塞紧窗缝",
            Image.open(os.path.join(OUT_DIR, "S01_02A_start.png")).convert("RGB"),
            im2b,
            "开始帧 (Start · 2K锁定)", "结束帧 (End · Codex生图双臂无误)",
        ),
        (
            "S01-03｜08.5–13.0s (4.5s)｜卡死薄荷绿台扇与冰柠檬杯贴颊",
            "桌左台扇卡死静止不动 · 林汐拨碎发拎起凝满冰水珠的柠檬杯贴右颊轻滚降温",
            Image.open(os.path.join(OUT_DIR, "S01_03A_start.png")).convert("RGB"),
            Image.open(os.path.join(OUT_DIR, "S01_03B_end.png")).convert("RGB"),
            "开始帧 (Start · 扇叶静止)", "结束帧 (End · 冰杯贴颊轻叹)",
        ),
        (
            "S01-04｜13.0–18.5s (5.5s)｜奶奶中指拍顺卡死电扇并叮嘱",
            "奶奶（食指微弯、中指轻拍后壳卡榫）：“只顾着画，风扇卡住这半天了都不动弹。”",
            Image.open(os.path.join(OUT_DIR, "S01_04A_start.png")).convert("RGB"),
            Image.open(os.path.join(OUT_DIR, "S01_04B_end.png")).convert("RGB"),
            "开始帧 (Start · 中指对准后壳卡榫)", "结束帧 (End · 扇叶起转微笑开口)",
        ),
        (
            "S01-05｜18.5–22.5s (4.0s)｜清风拂发 · 林汐举冰杯微笑回话",
            "清风吹动额发，林汐举冰杯抬头回话：“您的中指比店里扳手还准。”",
            Image.open(os.path.join(OUT_DIR, "S01_05A_start.png")).convert("RGB"),
            Image.open(os.path.join(OUT_DIR, "S01_05B_end.png")).convert("RGB"),
            "开始帧 (Start · 拂发抬头微笑)", "结束帧 (End · 举杯开口回应)",
        ),
        (
            "S01-06｜22.5–27.0s (4.5s)｜左后肩俯视画云留白（对齐 A2）+ 八折页",
            "左歪松右白塔排云完毕、灯塔东北角刻意留白；桌右摊折页「08 窗前站」+ 8月22日便签",
            im6_comp,
            im6b_comp,
            "开始帧 (Start · 排云尾笔)", "结束帧 (End · Codex生图悬停留白)",
        ),
        (
            "S01-07｜27.0–32.0s (5.0s)｜推进拉焦窗柱小黑板 + 大巴气刹声「嗤——」",
            "前景桌面虚化拉焦至小黑板清晰粉笔字（给足3秒读字），尾段 1.2s 滚入大巴气刹直连第02场",
            im7_a,
            im7_b,
            "开始帧 (Start · 前景清/黑板微虚)", "结束帧 (End · 推进拉焦清晰读字)",
        ),
    ]

    thumb_w, thumb_h = 1120, 630
    pad_x, pad_y = 48, 36
    row_header_h = 92
    col_gap = 40
    row_gap = 36
    top_banner_h = 150

    sheet_w = pad_x * 2 + thumb_w * 2 + col_gap
    sheet_h = top_banner_h + len(rows) * (row_header_h + thumb_h + row_gap) + pad_y

    sheet = Image.new("RGB", (sheet_w, sheet_h), (16, 20, 28))
    sd = ImageDraw.Draw(sheet)

    f_h1 = ImageFont.truetype(FONT_BOLD, 48)
    f_h2 = ImageFont.truetype(FONT_REG, 28)
    f_rt = ImageFont.truetype(FONT_BOLD, 32)
    f_rs = ImageFont.truetype(FONT_REG, 24)
    f_tag = ImageFont.truetype(FONT_BOLD, 22)

    sd.text((pad_x, 30), "《星落之丘》v2.2 新版第 01 场（S01 · 32秒）全 7 镜 2K 原画总览 · 待确认打勾", font=f_h1, fill=(244, 247, 252))
    sd.text((pad_x, 96), "规格：2560×1440 (2K 16:9) · 新海诚剧场版 2D 赛璐珞基准 · 确认无误后回复「S01-M1 打勾，出动态」启动动态制片", font=f_h2, fill=(148, 163, 184))

    y = top_banner_h
    for title, desc, im_l, im_r, tag_l, tag_r in rows:
        sd.rectangle((pad_x, y, sheet_w - pad_x, y + row_header_h - 8), fill=(26, 33, 46))
        sd.text((pad_x + 20, y + 10), title, font=f_rt, fill=(250, 204, 21))
        sd.text((pad_x + 20, y + 52), desc, font=f_rs, fill=(203, 213, 225))

        img_y = y + row_header_h
        tl = im_l.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        tr = im_r.resize((thumb_w, thumb_h), Image.Resampling.LANCZOS)
        sheet.paste(tl, (pad_x, img_y))
        sheet.paste(tr, (pad_x + thumb_w + col_gap, img_y))

        # Subtle corner pill labels
        for bx, tag in [(pad_x, tag_l), (pad_x + thumb_w + col_gap, tag_r)]:
            tb = sd.textbbox((0, 0), tag, font=f_tag)
            pw = (tb[2] - tb[0]) + 28
            sd.rectangle((bx + 14, img_y + 14, bx + 14 + pw, img_y + 52), fill=(15, 23, 36))
            sd.text((bx + 28, img_y + 20), tag, font=f_tag, fill=(241, 245, 249))

        y += row_header_h + thumb_h + row_gap

    out_sheet = os.path.join(OUT_DIR, "S01_第01场全镜双端原画总览_待确认.jpg")
    sheet.save(out_sheet, "JPEG", quality=92, optimize=True)
    print("Saved contact sheet:", out_sheet, sheet.size)


if __name__ == "__main__":
    main()
