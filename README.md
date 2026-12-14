# 《星落之丘》AIGC 动漫自动化制片与质检管线

> 原创奇幻长篇动漫项目工程化管线：已完成 **60 秒 1080p 24fps 预告片成片交付**，并跑通正片第 01 场（S01）**2K 30fps GPU 补帧、透视合成与自动化质检流水线**。

---

## 目录结构

```text
hill-of-falling-stars/
├── pipeline/
│   ├── scripts/             # 正片自动化渲染管线（RIFE v4.6 GPU 补帧 + 2K 透视合成 + framehash 质检）
│   └── trailer_scripts/     # 预告片分段音频混音（gen_music.py）、ASS 字幕与成片合成脚本
├── docs/
│   ├── 00_正片制作总进度板.md
│   ├── 01_全片角色与场景美术设定总表.md
│   ├── 02_S01_第01场_32秒_分镜与导演剧本.md
│   ├── 制作进度与交接说明.md
│   └── story/               # 60 分钟剧本（29 场）与 12 章小说定稿
└── showcase/
    ├── 星落之丘_一分钟预告片_正片版.mp4      # 60.000s / 1440帧 / 1080p / 24fps 成品预告片
    ├── S01_01_海湾望丘_4s_2K30fps.mp4      # RIFE v4.6 Vulkan GPU 2K 30fps 补帧实样
    ├── S01_第01场全镜双端原画总览.jpg        # S01 2K 原画总览
    ├── 人物与场景/                          # 角色定妆与场景设定图
    └── 分段总览/                            # A/B/C/D 四段分镜总览
```

---

## 工程化解决的 AIGC 视频四大痛点

1. **长序列角色与画风漂移**  
   建立全片角色/场景美术设定总表与 `@PascalCase` 资产句柄规范，按 **15–35 秒串行锁定 2K 原画**后再驱动图生视频（Seedance 2.5 / Google Flow），统一色温与镜头语法。
2. **AI 生视频低帧率与掉帧卡顿**  
   在 `pipeline/scripts/render_s01_01_and_07.py` 中集成 **RIFE v4.6 Vulkan GPU** 光流补帧管线，将原生片段升格为 `2560×1440 @ 30.000 fps CFR`（BT.709 色彩校准）。
3. **AI 画面中文字体乱码**  
   全片生图提示词强制 `NO TEXT IN THE IMAGE`，在 `build_s01_typography_and_sheet.py` / `render_s01_01_and_07.py` 中利用 **NumPy 透视变换矩阵求解 + Pillow** 完成 2K 黑板/告示牌粉笔字透视合成。
4. **帧级质量与配音尾音截断门禁**  
   - **视频门禁**：使用 `FFmpeg -f framehash -hash sha256` 自动校验总帧数、PTS 连续性，确保 **0 掉帧 / 0 冻帧**。  
   - **音频门禁**：针对人物对白实施尾端 `0.1s RMS < 12%` 峰值门禁防截断，并用分段 `atrim + afade + concat`（`gen_music.py`）解决 FFmpeg 动态音量表达式报错问题。
