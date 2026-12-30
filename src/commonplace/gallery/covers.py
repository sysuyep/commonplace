"""真实书封定位、本地缓存、封面真色提取、相邻防撞色与豆瓣条目直链解析。"""

from __future__ import annotations

import base64
import colorsys
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .._http import http_get
from ..config import PACKAGE_DIR

DEMO_COVERS_DIR = PACKAGE_DIR / "assets" / "demo_covers"
ICONS_DIR = PACKAGE_DIR / "assets" / "icons"


def _rel_luminance(r: int, g: int, b: int) -> float:
    def _ch(v: int) -> float:
        x = v / 255.0
        return x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4

    return 0.2126 * _ch(r) + 0.7152 * _ch(g) + 0.0722 * _ch(b)


def _white_contrast(rgb: tuple[int, int, int]) -> float:
    return 1.05 / (_rel_luminance(*rgb) + 0.05)


def _hsl_to_rgb255(h_deg: float, s: float, l: float) -> tuple[int, int, int]:
    r, g, b = colorsys.hls_to_rgb((h_deg % 360.0) / 360.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


def _rgb_str_to_hue(rgb_str: str) -> float:
    parts = [int(p.strip()) for p in str(rgb_str or "").split(",") if p.strip().isdigit()]
    if len(parts) < 3:
        return 210.0
    h, _l, _s = colorsys.rgb_to_hls(parts[0] / 255.0, parts[1] / 255.0, parts[2] / 255.0)
    return (h * 360.0) % 360.0


def _hue_distance(h1: float, h2: float) -> float:
    diff = abs((h1 - h2) % 360.0)
    return min(diff, 360.0 - diff)


def build_palette_from_hue(
    hue_deg: float,
    sat_hint: float = 0.54,
    *,
    lightness_bias: float = 0.0,
) -> dict[str, str]:
    """根据色相生成经 WCAG AA 校准的通透液态玻璃书卡色阶（忠于封面色相并保留低饱和灰度支持）。"""
    h = hue_deg % 360.0
    # 仅温和收束刺眼荧光黄（52–62° 靠向暖琥珀金；62–132° 保持温润鼠尾草/森林绿），避免把绿封面掰成土黄
    if 52.0 <= h < 62.0:
        h = 44.0 + (h - 52.0) * 0.55
    elif 62.0 <= h < 132.0:
        h = 122.0 + (h - 62.0) * 0.46

    s_mid = max(0.06, min(0.70, sat_hint))
    s_deep = min(0.76, s_mid + (0.05 if s_mid >= 0.2 else 0.02))

    # 二分校准 ribbon_mid 明度，使白色标题对比度稳定落在 5.1:1 ~ 6.2:1 区间
    target_mid_contrast = max(4.95, min(6.6, 5.35 - lightness_bias * 12.0))
    lo, hi = 0.20, 0.54
    for _ in range(16):
        mid_l = (lo + hi) / 2.0
        cw = _white_contrast(_hsl_to_rgb255(h, s_mid, mid_l))
        if cw >= target_mid_contrast:
            lo = mid_l
        else:
            hi = mid_l
    l_mid = lo
    mid_rgb = _hsl_to_rgb255(h, s_mid, l_mid)

    # 校准 ribbon_deep 明度，使底部过渡保持 >= 7.4:1 对比度且不发黑
    target_deep_contrast = max(7.0, min(9.2, 7.6 - lightness_bias * 14.0))
    d_lo, d_hi = 0.16, max(0.18, l_mid - 0.045)
    for _ in range(16):
        dl = (d_lo + d_hi) / 2.0
        if _white_contrast(_hsl_to_rgb255(h, s_deep, dl)) >= target_deep_contrast:
            d_lo = dl
        else:
            d_hi = dl
    deep_rgb = _hsl_to_rgb255(h, s_deep, d_lo)

    # 同色系柔光高光色（用于液态玻璃曲面折光与 1px 细棱）
    tint_sat = min(0.88, s_mid + 0.18) if s_mid >= 0.16 else max(0.08, s_mid + 0.04)
    tint_hi_rgb = _hsl_to_rgb255(h, tint_sat, 0.85)
    # 浅底氛围色（用于单书页头与思辨书单左侧氛围区）
    wash_rgb = _hsl_to_rgb255(h, max(0.08, min(0.36, s_mid * 0.52)), 0.89)
    accent_rgb = _hsl_to_rgb255(h, min(0.74, max(0.20, s_deep)), max(0.22, d_lo + 0.02))

    return {
        "ribbon_deep": f"{deep_rgb[0]}, {deep_rgb[1]}, {deep_rgb[2]}",
        "ribbon_mid": f"{mid_rgb[0]}, {mid_rgb[1]}, {mid_rgb[2]}",
        "ribbon_tint": f"{tint_hi_rgb[0]}, {tint_hi_rgb[1]}, {tint_hi_rgb[2]}",
        "tint_hex": f"#{wash_rgb[0]:02X}{wash_rgb[1]:02X}{wash_rgb[2]:02X}",
        "tint_rgb": f"{wash_rgb[0]}, {wash_rgb[1]}, {wash_rgb[2]}",
        "accent": f"#{accent_rgb[0]:02X}{accent_rgb[1]:02X}{accent_rgb[2]:02X}",
    }


# 预置真实出版封面、经实测验证的豆瓣条目直链与经 v7 通透液态玻璃校准的高饱和彩韵配色
CURATED_BOOK_VISUALS: dict[str, dict[str, str]] = {
    "穷查理宝典": {
        "cover_file": "munger.jpg",
        "douban_url": "https://book.douban.com/subject/37003888/",
        "ribbon_deep": "38, 60, 118",
        "ribbon_mid": "54, 84, 152",
        "ribbon_tint": "186, 210, 255",
        "tint_hex": "#DCE4F2",
        "tint_rgb": "220, 228, 242",
        "accent": "#2E4C91",
    },
    "投资最重要的事": {
        "cover_file": "marks.jpg",
        "douban_url": "https://book.douban.com/subject/10799082/",
        "ribbon_deep": "96, 68, 36",
        "ribbon_mid": "128, 92, 50",
        "ribbon_tint": "244, 214, 178",
        "tint_hex": "#EAE0D2",
        "tint_rgb": "234, 224, 210",
        "accent": "#734F28",
    },
    "塞氏企业": {
        "cover_file": "semco.jpg",
        "douban_url": "https://book.douban.com/subject/26770268/",
        "ribbon_deep": "22, 92, 88",
        "ribbon_mid": "34, 118, 112",
        "ribbon_tint": "170, 240, 234",
        "tint_hex": "#D2E8E5",
        "tint_rgb": "210, 232, 229",
        "accent": "#1A6762",
    },
    "不拘一格": {
        "cover_file": "netflix.jpg",
        "douban_url": "https://book.douban.com/subject/35102294/",
        "ribbon_deep": "144, 30, 38",
        "ribbon_mid": "178, 44, 54",
        "ribbon_tint": "255, 188, 194",
        "tint_hex": "#F2D9DB",
        "tint_rgb": "242, 217, 219",
        "accent": "#9E222B",
    },
    "工作的意义": {
        "cover_file": "work.jpg",
        "douban_url": "https://book.douban.com/subject/35412857/",
        "ribbon_deep": "146, 52, 18",
        "ribbon_mid": "182, 72, 28",
        "ribbon_tint": "255, 206, 178",
        "tint_hex": "#F4DDD0",
        "tint_rgb": "244, 221, 208",
        "accent": "#A63D16",
    },
    "反脆弱": {
        "cover_file": "antifragile.jpg",
        "douban_url": "https://book.douban.com/subject/25782902/",
        "ribbon_deep": "136, 32, 42",
        "ribbon_mid": "172, 48, 60",
        "ribbon_tint": "255, 190, 198",
        "tint_hex": "#F1DADD",
        "tint_rgb": "241, 218, 221",
        "accent": "#962430",
    },
    "格鲁夫给经理人的第一课": {
        "cover_file": "grove.jpg",
        "douban_url": "https://book.douban.com/subject/27178870/",
        "ribbon_deep": "106, 70, 34",
        "ribbon_mid": "138, 92, 46",
        "ribbon_tint": "246, 216, 178",
        "tint_hex": "#EBE1D4",
        "tint_rgb": "235, 225, 212",
        "accent": "#764E26",
    },
    "高产出管理": {
        "cover_file": "grove.jpg",
        "douban_url": "https://book.douban.com/subject/27178870/",
        "ribbon_deep": "106, 70, 34",
        "ribbon_mid": "138, 92, 46",
        "ribbon_tint": "246, 216, 178",
        "tint_hex": "#EBE1D4",
        "tint_rgb": "235, 225, 212",
        "accent": "#764E26",
    },
    "漫步华尔街": {
        "cover_file": "malkiel.jpg",
        "douban_url": "https://book.douban.com/subject/37220253/",
        "ribbon_deep": "30, 72, 118",
        "ribbon_mid": "46, 98, 152",
        "ribbon_tint": "184, 218, 255",
        "tint_hex": "#DCE5F0",
        "tint_rgb": "220, 229, 240",
        "accent": "#225388",
    },
}

# 8 色高质感均衡色韵表（色相均匀分散、杜绝扎堆棕色，均满足白字 >= 4.9:1 对比度）
FALLBACK_PALETTES: list[dict[str, str]] = [
    {
        "ribbon_deep": "28, 74, 122",
        "ribbon_mid": "42, 98, 152",
        "ribbon_tint": "180, 218, 255",
        "tint_hex": "#DCE6F2",
        "tint_rgb": "220, 230, 242",
        "accent": "#21558B",
    },
    {
        "ribbon_deep": "22, 92, 88",
        "ribbon_mid": "34, 118, 112",
        "ribbon_tint": "170, 240, 234",
        "tint_hex": "#D4E8E5",
        "tint_rgb": "212, 232, 229",
        "accent": "#1B6863",
    },
    {
        "ribbon_deep": "146, 52, 18",
        "ribbon_mid": "182, 72, 28",
        "ribbon_tint": "255, 206, 178",
        "tint_hex": "#F3DFD4",
        "tint_rgb": "243, 223, 212",
        "accent": "#A33B15",
    },
    {
        "ribbon_deep": "74, 46, 134",
        "ribbon_mid": "96, 62, 166",
        "ribbon_tint": "218, 202, 255",
        "tint_hex": "#E6DFF3",
        "tint_rgb": "230, 223, 243",
        "accent": "#57379A",
    },
    {
        "ribbon_deep": "26, 84, 104",
        "ribbon_mid": "40, 108, 132",
        "ribbon_tint": "172, 230, 244",
        "tint_hex": "#D7E8EE",
        "tint_rgb": "215, 232, 238",
        "accent": "#1F6279",
    },
    {
        "ribbon_deep": "144, 30, 38",
        "ribbon_mid": "178, 44, 54",
        "ribbon_tint": "255, 188, 194",
        "tint_hex": "#F2DBDD",
        "tint_rgb": "242, 219, 221",
        "accent": "#9B222C",
    },
    {
        "ribbon_deep": "110, 68, 28",
        "ribbon_mid": "138, 88, 38",
        "ribbon_tint": "245, 212, 172",
        "tint_hex": "#ECE1D2",
        "tint_rgb": "236, 225, 210",
        "accent": "#7A4C20",
    },
    {
        "ribbon_deep": "38, 60, 118",
        "ribbon_mid": "54, 84, 152",
        "ribbon_tint": "186, 210, 255",
        "tint_hex": "#DDE3F2",
        "tint_rgb": "221, 227, 242",
        "accent": "#2E4A91",
    },
]


def _clean_title_key(title: str) -> str:
    t = str(title or "").strip()
    t = re.sub(r"[《》]", "", t)
    t = re.split(r"[：:（(]", t, maxsplit=1)[0].strip()
    return t


MAX_COVER_IMAGE_BYTES = 20 * 1024 * 1024


def detect_valid_raster_image_mime(raw: bytes) -> str | None:
    """严格校验光栅图片文件头魔数与基础结构完整性（仅放行有效 PNG / JPEG / WebP / GIF）。"""
    if not raw or len(raw) > MAX_COVER_IMAGE_BYTES:
        return None

    # PNG: 8 字节签名 + 合法 IHDR 尺寸 + 包含 IEND 结束块
    if len(raw) >= 33 and raw[:8] == b"\x89PNG\r\n\x1a\n" and raw[12:16] == b"IHDR":
        ihdr_len = struct.unpack_from(">I", raw, 8)[0]
        width, height = struct.unpack_from(">II", raw, 16)
        if ihdr_len == 13 and 0 < width <= 20000 and 0 < height <= 20000 and b"IEND" in raw[29:]:
            return "image/png"
        return None

    # JPEG: SOI (FF D8 FF) + 标准段标记 + 最小长度校验（拒绝伪装文本/HTML/SVG 或极短截断文件）
    if (
        len(raw) >= 32
        and raw[:3] == b"\xff\xd8\xff"
        and raw[3] in (0xC0, 0xC2, 0xDB, 0xE0, 0xE1, 0xE2, 0xED, 0xEE, 0xFE)
    ):
        head_lower = raw[:512].lower()
        if not any(tag in head_lower for tag in (b"<html", b"<script", b"<svg", b"<!doctype")):
            return "image/jpeg"
        return None

    # WebP: RIFF....WEBP + VP8/VP8L/VP8X 块头与长度校核
    if (
        len(raw) >= 20
        and raw[:4] == b"RIFF"
        and raw[8:12] == b"WEBP"
        and raw[12:16] in (b"VP8 ", b"VP8L", b"VP8X")
    ):
        riff_size = struct.unpack_from("<I", raw, 4)[0]
        if riff_size >= 12 and len(raw) >= riff_size + 8:
            return "image/webp"
        return None

    # GIF: GIF87a / GIF89a + 合法正尺寸
    if len(raw) >= 14 and raw[:6] in (b"GIF87a", b"GIF89a"):
        width, height = struct.unpack_from("<HH", raw, 6)
        if 0 < width <= 20000 and 0 < height <= 20000:
            return "image/gif"
        return None

    return None


def _image_to_data_uri(img_path: Path) -> str:
    """校验本地光栅图片魔数与结构后编码为 Data URI；非法或损坏文件返回空串。"""
    try:
        raw = img_path.read_bytes()
    except OSError:
        return ""
    mime = detect_valid_raster_image_mime(raw)
    if not mime:
        return ""
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def load_platform_icons_data_uris() -> dict[str, str]:
    """返回内置官方豆瓣读书与微信读书图标的 Base64 Data URI（离线可用、零断图）。"""
    out: dict[str, str] = {"douban": "", "weread": ""}
    for key in ("douban", "weread"):
        icon_file = ICONS_DIR / f"{key}.png"
        if icon_file.is_file():
            out[key] = _image_to_data_uri(icon_file)
    return out


def _sample_rgb_pixels(img_path: Path) -> list[tuple[int, int, int]]:
    """读取本地图片缩略 RGB 像素列表（优先 Pillow；无 Pillow 时在 macOS 自动走 sips BMP 解码）。"""
    try:
        from PIL import Image  # type: ignore

        with Image.open(img_path) as im:
            small = im.convert("RGB").resize((36, 52))
            if hasattr(small, "get_flattened_data"):
                return list(small.get_flattened_data())
            return list(small.getdata())
    except Exception:
        pass

    sips_bin = shutil.which("sips")
    if not sips_bin:
        return []

    tmp_bmp: Path | None = None
    try:
        fd, tmp_name = tempfile.mkstemp(suffix=".bmp")
        os.close(fd)
        tmp_bmp = Path(tmp_name)
        proc = subprocess.run(
            [sips_bin, "-z", "48", "36", "-s", "format", "bmp", str(img_path), "--out", str(tmp_bmp)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3.0,
            check=False,
        )
        if proc.returncode != 0 or not tmp_bmp.is_file():
            return []
        data = tmp_bmp.read_bytes()
        if len(data) < 54 or data[:2] != b"BM":
            return []
        pixel_offset = struct.unpack_from("<I", data, 10)[0]
        width = struct.unpack_from("<i", data, 18)[0]
        height = struct.unpack_from("<i", data, 22)[0]
        bpp = struct.unpack_from("<H", data, 28)[0]
        compression = struct.unpack_from("<I", data, 30)[0]
        if width <= 0 or height == 0 or compression not in (0, 3) or bpp not in (24, 32):
            return []
        r_mask, g_mask, b_mask = 0x00FF0000, 0x0000FF00, 0x000000FF
        if compression == 3 and bpp == 32 and len(data) >= 66:
            r_mask, g_mask, b_mask = struct.unpack_from("<III", data, 54)

        def _mask_shift(mask: int) -> int:
            if mask <= 0:
                return 0
            shift = 0
            while (mask & 1) == 0:
                mask >>= 1
                shift += 1
            return shift

        rs, gs, bs = _mask_shift(r_mask), _mask_shift(g_mask), _mask_shift(b_mask)
        abs_h = abs(height)
        bytes_per_px = bpp // 8
        row_stride = ((width * bytes_per_px + 3) // 4) * 4
        pixels: list[tuple[int, int, int]] = []
        for row in range(abs_h):
            base = pixel_offset + row * row_stride
            if base + width * bytes_per_px > len(data):
                break
            for col in range(width):
                idx = base + col * bytes_per_px
                if compression == 3 and bpp == 32:
                    px32 = struct.unpack_from("<I", data, idx)[0]
                    r_val = (px32 & r_mask) >> rs if r_mask else data[idx + 2]
                    g_val = (px32 & g_mask) >> gs if g_mask else data[idx + 1]
                    b_val = (px32 & b_mask) >> bs if b_mask else data[idx]
                    pixels.append((r_val & 0xFF, g_val & 0xFF, b_val & 0xFF))
                else:
                    b_val, g_val, r_val = data[idx], data[idx + 1], data[idx + 2]
                    pixels.append((r_val, g_val, b_val))
        return pixels
    except Exception:
        return []
    finally:
        if tmp_bmp and tmp_bmp.exists():
            try:
                tmp_bmp.unlink()
            except OSError:
                pass


def _build_soft_watermark_uri(img_path: Path, cache_dir: Path | None = None) -> str:
    """将真实封面离线压缩为极轻量柔和缩略图（56x80 JPEG，~1.5KB），供卡片零滤镜硬件平滑水印使用。"""
    if not img_path.is_file():
        return ""
    stat = img_path.stat()
    sig = f"{stat.st_size}:{stat.st_mtime_ns}"
    wm_out: Path | None = None
    wm_sig_file: Path | None = None
    if cache_dir is not None:
        wm_key = hashlib.sha1(f"wm2:{img_path.resolve()}".encode("utf-8")).hexdigest()[:12]
        wm_out = cache_dir / f"wm_{wm_key}.jpg"
        wm_sig_file = cache_dir / f"wm_{wm_key}.sig"
        if wm_out.is_file() and wm_sig_file.is_file():
            try:
                if wm_sig_file.read_text(encoding="utf-8").strip() == sig and wm_out.stat().st_size > 200:
                    return _image_to_data_uri(wm_out)
            except OSError:
                pass

    # 优先 Pillow，缺失时在 macOS 走原生 sips 生成 56x80 轻量 JPEG
    try:
        from PIL import Image, ImageFilter  # type: ignore

        with Image.open(img_path) as im:
            small = im.convert("RGB").resize((56, 80)).filter(ImageFilter.GaussianBlur(radius=1.4))
            if wm_out is not None:
                wm_out.parent.mkdir(parents=True, exist_ok=True)
                small.save(wm_out, format="JPEG", quality=62, optimize=True)
                if wm_sig_file is not None:
                    wm_sig_file.write_text(sig, encoding="utf-8")
                return _image_to_data_uri(wm_out)
            import io

            buf = io.BytesIO()
            small.save(buf, format="JPEG", quality=62, optimize=True)
            return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    except Exception:
        pass

    sips_bin = shutil.which("sips")
    if not sips_bin:
        return ""

    tmp_jpg: Path | None = None
    try:
        if wm_out is not None:
            wm_out.parent.mkdir(parents=True, exist_ok=True)
            target_out = wm_out
        else:
            fd, tmp_name = tempfile.mkstemp(suffix=".jpg")
            os.close(fd)
            tmp_jpg = Path(tmp_name)
            target_out = tmp_jpg
        proc = subprocess.run(
            [
                sips_bin,
                "-z",
                "80",
                "56",
                "-s",
                "format",
                "jpeg",
                "-s",
                "formatOptions",
                "58",
                str(img_path),
                "--out",
                str(target_out),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3.0,
            check=False,
        )
        if proc.returncode == 0 and target_out.is_file() and target_out.stat().st_size > 200:
            if wm_sig_file is not None and target_out == wm_out:
                try:
                    wm_sig_file.write_text(sig, encoding="utf-8")
                except OSError:
                    pass
            return _image_to_data_uri(target_out)
    except Exception:
        pass
    finally:
        if tmp_jpg and tmp_jpg.exists():
            try:
                tmp_jpg.unlink()
            except OSError:
                pass
    return ""


def extract_palette_from_image(
    img_path: Path,
    *,
    cache_dir: Path | None = None,
) -> dict[str, Any] | None:
    """从真实书封提取主色相与第二特征色，校准为通透液态玻璃色阶；素雅/黑白封面忠实呈现低饱和同调色。"""
    if not img_path.is_file():
        return None

    stat = img_path.stat()
    sig = f"v3:{stat.st_size}:{stat.st_mtime_ns}"
    cache_file: Path | None = None
    if cache_dir is not None:
        cache_key = hashlib.sha1(str(img_path.resolve()).encode("utf-8")).hexdigest()[:12]
        cache_file = cache_dir / f"pal_{cache_key}.json"
        if cache_file.is_file():
            try:
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                if cached.get("sig") == sig:
                    return cached.get("palette")
            except Exception:
                pass

    pixels = _sample_rgb_pixels(img_path)
    if not pixels:
        return None

    total_px = len(pixels)
    # 一级统计：清晰彩色像素（含白底上的彩色文字/图形，如红菱形、青蓝题字、浅绿卡片盒）
    bins_weight = [0.0] * 24
    bins_hue_sum = [0.0] * 24
    bins_sat_sum = [0.0] * 24
    chromatic_count = 0

    # 二级统计：弱饱和淡彩像素（素雅水墨/青灰古纸/米黄纸面）
    soft_weight = [0.0] * 24
    soft_hue_sum = [0.0] * 24
    soft_sat_sum = [0.0] * 24
    soft_count = 0

    for r, g, b in pixels:
        h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
        h_deg = (h * 360.0) % 360.0
        b_idx = int(h_deg // 15.0) % 24
        if v >= 0.12 and s >= 0.16 and not (v > 0.91 and s < 0.14):
            chromatic_count += 1
            weight = (s ** 1.3) * (1.0 - abs(v - 0.56) * 0.55)
            bins_weight[b_idx] += weight
            bins_hue_sum[b_idx] += h_deg * weight
            bins_sat_sum[b_idx] += s * weight
        if v >= 0.10 and s >= 0.10 and not (v > 0.94 and s < 0.11):
            soft_count += 1
            sw = (s ** 1.1) * (1.0 - abs(v - 0.58) * 0.45)
            soft_weight[b_idx] += sw
            soft_hue_sum[b_idx] += h_deg * sw
            soft_sat_sum[b_idx] += s * sw

    palette: dict[str, Any] | None = None
    if chromatic_count >= max(14, int(total_px * 0.015)):
        # 对相邻 15° 色相桶做环形平滑评分，避免宽色域（如黄绿+草绿封面）被单桶切碎而偏离视觉主色
        smoothed = [
            bins_weight[i] + 0.35 * bins_weight[(i - 1) % 24] + 0.35 * bins_weight[(i + 1) % 24]
            for i in range(24)
        ]
        best_idx = max(range(24), key=lambda i: smoothed[i])
        if bins_weight[best_idx] > 0.0:
            # 融合相邻 ±15° 桶内的色相与饱和度加权均值，还原封面真实主色相
            cluster_idxs = [(best_idx - 1) % 24, best_idx, (best_idx + 1) % 24]
            cw_total = sum(bins_weight[i] for i in cluster_idxs)
            anchor_h = bins_hue_sum[best_idx] / bins_weight[best_idx]
            hue_delta_sum = 0.0
            sat_sum = 0.0
            for i in cluster_idxs:
                if bins_weight[i] <= 0.0:
                    continue
                ih = bins_hue_sum[i] / bins_weight[i]
                delta = ((ih - anchor_h + 180.0) % 360.0) - 180.0
                hue_delta_sum += delta * bins_weight[i]
                sat_sum += bins_sat_sum[i]
            dom_hue = (anchor_h + hue_delta_sum / max(1e-6, cw_total)) % 360.0
            dom_sat = sat_sum / max(1e-6, cw_total)
            chroma_ratio = chromatic_count / max(1, total_px)
            # 大面积高彩封面用饱满通透色；白底小面积点缀封面采用克制雅致的同色系饱和度
            if chroma_ratio >= 0.14:
                sat_hint = max(0.42, min(0.68, dom_sat * 0.86))
            else:
                sat_hint = max(0.30, min(0.50, dom_sat * 0.70))
            palette = build_palette_from_hue(dom_hue, sat_hint=sat_hint)
            palette["_dom_hue"] = round(dom_hue, 2)
            palette["_sat_hint"] = round(sat_hint, 3)

            # 记录封面显著第二色相（供相邻同色系封面在保持封面忠实的前提下微调区分）
            alt_best_idx = -1
            alt_best_w = 0.0
            for i in range(24):
                if bins_weight[i] <= 0.0:
                    continue
                cand_h = bins_hue_sum[i] / bins_weight[i]
                if _hue_distance(cand_h, dom_hue) >= 36.0 and bins_weight[i] > alt_best_w:
                    alt_best_w = bins_weight[i]
                    alt_best_idx = i
            if alt_best_idx >= 0 and alt_best_w >= bins_weight[best_idx] * 0.24:
                alt_h = bins_hue_sum[alt_best_idx] / bins_weight[alt_best_idx]
                alt_s = bins_sat_sum[alt_best_idx] / bins_weight[alt_best_idx]
                palette["_alt_hue"] = round(alt_h, 2)
                palette["_alt_sat"] = round(max(0.34, min(0.62, alt_s * 0.82)), 3)
    elif soft_count >= max(36, int(total_px * 0.06)):
        best_idx = max(range(24), key=lambda i: soft_weight[i])
        if soft_weight[best_idx] > 0.0:
            dom_hue = soft_hue_sum[best_idx] / soft_weight[best_idx]
            dom_sat = soft_sat_sum[best_idx] / soft_weight[best_idx]
            sat_hint = max(0.16, min(0.30, dom_sat * 1.25))
            palette = build_palette_from_hue(dom_hue, sat_hint=sat_hint)
            palette["_dom_hue"] = round(dom_hue, 2)
            palette["_sat_hint"] = round(sat_hint, 3)
    else:
        # 纯黑白灰/极低饱和度封面：根据画面冷暖微倾向生成克制石板灰玻璃色（拒绝纯黑，忠于封面素雅气质）
        avg_r = sum(r for r, _, _ in pixels) / total_px
        avg_g = sum(g for _, g, _ in pixels) / total_px
        avg_b = sum(b for _, _, b in pixels) / total_px
        neutral_hue = 34.0 if avg_r > avg_b + 3 else 214.0
        palette = build_palette_from_hue(neutral_hue, sat_hint=0.09)
        palette["_dom_hue"] = round(neutral_hue, 2)
        palette["_sat_hint"] = 0.09
        palette["_is_neutral"] = True

    if cache_file is not None:
        try:
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(
                json.dumps({"sig": sig, "palette": palette}, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError:
            pass
    return palette


def apply_adjacent_palette_spacing(
    books: list[dict[str, Any]],
    *,
    min_hue_gap: float = 24.0,
) -> None:
    """对排序后的书架执行忠于封面真色的相邻层次错开：绝不跨色系乱换，仅优先取封面第二色或同色系微调明暗色温。"""
    if not books:
        return
    if len(books) >= 2:
        prev_hue = _rgb_str_to_hue(books[0].get("ribbon_mid") or books[0].get("ribbon_deep") or "")
        prev_bias = 0.0
        for idx in range(1, len(books)):
            cur = books[idx]
            cur_hue = _rgb_str_to_hue(cur.get("ribbon_mid") or cur.get("ribbon_deep") or "")
            is_neutral = bool(cur.get("_is_neutral"))
            cur_bias = 0.0
            if not is_neutral and _hue_distance(cur_hue, prev_hue) < min_hue_gap:
                alt_hue = cur.get("_alt_hue")
                alt_sat = cur.get("_alt_sat")
                next_hue = (
                    _rgb_str_to_hue(books[idx + 1].get("ribbon_mid") or books[idx + 1].get("ribbon_deep") or "")
                    if idx + 1 < len(books)
                    else None
                )
                if (
                    isinstance(alt_hue, (int, float))
                    and _hue_distance(float(alt_hue), prev_hue) >= 28.0
                    and (next_hue is None or _hue_distance(float(alt_hue), next_hue) >= 22.0)
                ):
                    new_pal = build_palette_from_hue(float(alt_hue), sat_hint=float(alt_sat or 0.48))
                else:
                    # 保持同一色系：色相微移 ±12° 并交替深浅，清晰区分相邻卡片且 100% 匹配封面主色
                    base_hue = float(cur.get("_dom_hue") if cur.get("_dom_hue") is not None else cur_hue)
                    base_sat = float(cur.get("_sat_hint") or 0.52)
                    shift_dir = 1.0 if (idx % 2 == 1) else -1.0
                    nudged_hue = (base_hue + shift_dir * 11.0) % 360.0
                    cur_bias = -0.055 if prev_bias >= 0.0 else 0.04
                    nudged_sat = max(0.16, min(0.70, base_sat + (0.04 if cur_bias < 0 else -0.05)))
                    new_pal = build_palette_from_hue(nudged_hue, sat_hint=nudged_sat, lightness_bias=cur_bias)
                for k in ("ribbon_deep", "ribbon_mid", "ribbon_tint", "tint_hex", "tint_rgb", "accent"):
                    cur[k] = new_pal[k]
                cur_hue = _rgb_str_to_hue(new_pal["ribbon_mid"])
            prev_hue = cur_hue
            prev_bias = cur_bias

    # 清除仅用于排版计算的内部临时字段
    for bk in books:
        for priv in ("_dom_hue", "_sat_hint", "_alt_hue", "_alt_sat", "_is_neutral", "_sort_date", "_file_mtime", "_cached_book_intro"):
            bk.pop(priv, None)


def _typographic_cover_svg(title: str, author: str, palette: dict[str, str]) -> str:
    """仅当离线且本地无真实书封图时，生成克制的精装布面纯排版封面（无简笔画）。"""
    safe_title = (
        str(title or "未命名书目")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )[:14]
    safe_author = (
        str(author or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )[:18]
    deep = palette["ribbon_deep"]
    mid = palette["ribbon_mid"]
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 518">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="rgb({mid})"/>'
        f'<stop offset="100%" stop-color="rgb({deep})"/>'
        f"</linearGradient></defs>"
        f'<rect width="360" height="518" fill="url(#g)"/>'
        f'<rect x="26" y="26" width="308" height="466" fill="none" stroke="rgba(255,255,255,0.28)" stroke-width="1"/>'
        f'<text x="48" y="138" fill="#ffffff" font-family="Songti SC, Noto Serif SC, serif" '
        f'font-size="30" font-weight="700">{safe_title}</text>'
        f'<text x="48" y="182" fill="rgba(255,255,255,0.78)" font-family="Songti SC, Noto Serif SC, serif" '
        f'font-size="16">{safe_author}</text>'
        f'<line x1="48" y1="438" x2="312" y2="438" stroke="rgba(255,255,255,0.25)" stroke-width="1"/>'
        f'<text x="48" y="464" fill="rgba(255,255,255,0.65)" font-family="Georgia, serif" '
        f'font-size="11" letter-spacing="3">READING GALLERY</text>'
        f"</svg>"
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def _fetch_cover_and_douban_online(
    title: str,
    author: str,
    *,
    cache_dir: Path,
    slug: str,
) -> tuple[Path | None, str | None, str]:
    """按需在线查询微信读书高清书封、豆瓣条目直链与公开书目简介并持久化至本地缓存。"""
    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    cover_out = cache_dir / f"{slug}.jpg"
    meta_out = cache_dir / f"{slug}.json"
    cached_meta: dict[str, Any] = {}
    if meta_out.is_file():
        try:
            cached_meta = json.loads(meta_out.read_text(encoding="utf-8"))
        except Exception:
            cached_meta = {}

    douban_url: str | None = cached_meta.get("douban_url")
    book_intro: str = str(cached_meta.get("book_intro") or "").strip()
    cover_path: Path | None = cover_out if cover_out.is_file() and cover_out.stat().st_size > 2000 else None

    if cover_path and douban_url and book_intro:
        return cover_path, douban_url, book_intro

    cache_dir.mkdir(parents=True, exist_ok=True)
    clean = _clean_title_key(title)
    try:
        if not cover_path or not book_intro:
            r = http_get("https://weread.qq.com/web/search/global", params={"keyword": clean}, headers=headers, timeout=8.0)
            if r.status_code == 200:
                books = r.json().get("books") or []
                chosen = None
                author_key = (author or "").split("·")[-1].split()[0] if author else ""
                for item in books:
                    bi = item.get("bookInfo") or {}
                    bt = bi.get("title", "")
                    ba = bi.get("author", "")
                    if clean in bt:
                        chosen = bi
                        if author_key and author_key in ba:
                            break
                if not chosen and books:
                    chosen = books[0].get("bookInfo") or {}
                if not book_intro:
                    cand_intro = str((chosen or {}).get("intro") or "").strip()
                    if cand_intro:
                        book_intro = cand_intro
                raw_cov = (chosen or {}).get("cover") or ""
                if not cover_path and raw_cov:
                    for prefix in ("/t9_", "/t6_", "/s_"):
                        cand = re.sub(r"/[st]\d?_", prefix, raw_cov)
                        cr = http_get(cand, headers=headers, timeout=8.0)
                        if cr.status_code == 200 and len(cr.content) > 2500 and detect_valid_raster_image_mime(cr.content):
                            cover_out.write_bytes(cr.content)
                            cover_path = cover_out
                            break
        if not douban_url:
            dr = http_get("https://book.douban.com/j/subject_suggest", params={"q": clean}, headers=headers, timeout=8.0)
            if dr.status_code == 200 and dr.text.strip().startswith("["):
                items = dr.json()
                if items:
                    author_key = (author or "").split("·")[-1].split()[0] if author else ""
                    picked = items[0]
                    if author_key:
                        for it in items:
                            if author_key in str(it.get("author_name") or ""):
                                picked = it
                                break
                    if picked.get("url"):
                        douban_url = str(picked["url"])
    except Exception:
        pass

    if douban_url or cover_path or book_intro:
        cached_meta["douban_url"] = douban_url or ""
        cached_meta["title"] = clean
        if book_intro:
            cached_meta["book_intro"] = book_intro
        try:
            meta_out.write_text(json.dumps(cached_meta, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            pass

    return cover_path, douban_url, book_intro


def cache_cover_from_url(
    cover_url: str,
    *,
    cache_dir: Path,
    slug: str,
    timeout: float = 10.0,
) -> Path | None:
    """下载并缓存已知官方封面 URL（如微信读书 /book/info 返回的封面链接，自动尝试高清尺寸）。"""
    raw = str(cover_url or "").strip()
    if not raw or not raw.startswith(("http://", "https://")):
        return None
    cache_dir.mkdir(parents=True, exist_ok=True)
    cover_out = cache_dir / f"{slug}.jpg"
    if cover_out.is_file() and cover_out.stat().st_size > 2000:
        return cover_out

    candidates: list[str] = []
    if re.search(r"/[st]\d?_", raw):
        for prefix in ("/t9_", "/t6_", "/s_"):
            cand = re.sub(r"/[st]\d?_", prefix, raw)
            if cand not in candidates:
                candidates.append(cand)
    if raw not in candidates:
        candidates.append(raw)

    headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
    try:
        for url in candidates:
            resp = http_get(url, headers=headers, timeout=timeout)
            ctype = (resp.headers.get("content-type") or "").lower()
            if (
                resp.status_code == 200
                and len(resp.content) > 2000
                and ("image" in ctype or not ctype)
                and detect_valid_raster_image_mime(resp.content)
            ):
                cover_out.write_bytes(resp.content)
                return cover_out
    except Exception:
        pass
    return None


def resolve_book_visual(
    title: str,
    author: str = "",
    *,
    explicit_cover_path: Path | None = None,
    explicit_cover_url: str = "",
    explicit_douban_url: str = "",
    fallback_titles: list[str] | None = None,
    cache_dir: Path | None = None,
    fetch_online: bool = False,
    include_hue_meta: bool = False,
) -> dict[str, Any]:
    """返回单本书的真实封面 data URI、豆瓣直链、微信读书检索链及通透液态玻璃彩韵配色。"""
    key = _clean_title_key(title)
    curated = None
    for ck, cv in CURATED_BOOK_VISUALS.items():
        if ck == key or ck in key or key in ck:
            curated = cv
            break

    digest = int(hashlib.md5(key.encode("utf-8")).hexdigest()[:8], 16)
    base_source = curated or FALLBACK_PALETTES[digest % len(FALLBACK_PALETTES)]
    palette = {
        "ribbon_deep": base_source["ribbon_deep"],
        "ribbon_mid": base_source["ribbon_mid"],
        "ribbon_tint": base_source["ribbon_tint"],
        "tint_hex": base_source["tint_hex"],
        "tint_rgb": base_source["tint_rgb"],
        "accent": base_source["accent"],
    }

    cover_uri = ""
    cover_file_used: Path | None = None
    douban_url = explicit_douban_url.strip()
    cached_book_intro = ""

    # 1. 显式本地封面路径（严格校验图片魔数与结构，非法/损坏文件不采纳）
    if explicit_cover_path and explicit_cover_path.is_file():
        cand_uri = _image_to_data_uri(explicit_cover_path)
        if cand_uri:
            cover_file_used = explicit_cover_path
            cover_uri = cand_uri

    # 2. 内置高清演示封面
    if not cover_uri and curated:
        bundled = DEMO_COVERS_DIR / curated["cover_file"]
        if bundled.is_file():
            cand_uri = _image_to_data_uri(bundled)
            if cand_uri:
                cover_file_used = bundled
                cover_uri = cand_uri
        if not douban_url:
            douban_url = curated["douban_url"]

    # 3. 本地缓存（含已缓存的豆瓣条目链接；支持旧书名/未去重书名缓存平滑迁移）或按需在线拉取真实封面与豆瓣条目链接
    slug = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
    if cache_dir is not None:
        cached_img = cache_dir / f"{slug}.jpg"
        cached_meta_file = cache_dir / f"{slug}.json"
        if (not cached_img.is_file() or cached_img.stat().st_size <= 2000) and fallback_titles:
            for fb in fallback_titles:
                fb_key = _clean_title_key(fb)
                if not fb_key or fb_key == key:
                    continue
                fb_slug = hashlib.sha1(fb_key.encode("utf-8")).hexdigest()[:12]
                fb_img = cache_dir / f"{fb_slug}.jpg"
                if fb_img.is_file() and fb_img.stat().st_size > 2000:
                    try:
                        cache_dir.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(fb_img, cached_img)
                    except OSError:
                        cached_img = fb_img
                    if not cached_meta_file.is_file():
                        fb_meta = cache_dir / f"{fb_slug}.json"
                        if fb_meta.is_file():
                            try:
                                meta_obj = json.loads(fb_meta.read_text(encoding="utf-8"))
                                if meta_obj.get("douban_url"):
                                    douban_url = douban_url or str(meta_obj["douban_url"]).strip()
                            except Exception:
                                pass
                    break
        if cached_meta_file.is_file():
            try:
                cached_meta = json.loads(cached_meta_file.read_text(encoding="utf-8"))
                if not douban_url and cached_meta.get("douban_url"):
                    douban_url = str(cached_meta["douban_url"]).strip()
                if cached_meta.get("book_intro"):
                    cached_book_intro = str(cached_meta["book_intro"]).strip()
            except Exception:
                pass
        if not cover_uri and cached_img.is_file() and cached_img.stat().st_size > 2000:
            cand_uri = _image_to_data_uri(cached_img)
            if cand_uri:
                cover_file_used = cached_img
                cover_uri = cand_uri
        if fetch_online and not cover_uri and explicit_cover_url:
            downloaded = cache_cover_from_url(explicit_cover_url, cache_dir=cache_dir, slug=slug)
            if downloaded and downloaded.is_file():
                cand_uri = _image_to_data_uri(downloaded)
                if cand_uri:
                    cover_file_used = downloaded
                    cover_uri = cand_uri
        if fetch_online and (not cover_uri or not douban_url or not cached_book_intro):
            fetched_img, fetched_douban, fetched_intro = _fetch_cover_and_douban_online(
                key, author, cache_dir=cache_dir, slug=slug
            )
            if not cover_uri and fetched_img and fetched_img.is_file():
                cand_uri = _image_to_data_uri(fetched_img)
                if cand_uri:
                    cover_file_used = fetched_img
                    cover_uri = cand_uri
            if not douban_url and fetched_douban:
                douban_url = fetched_douban
            if not cached_book_intro and fetched_intro:
                cached_book_intro = fetched_intro

    # 只要实际使用了真实封面图（含预置演示封面与本地缓存封面），统一从该封面提取真实主色，确保卡片与书封 100% 匹配
    watermark_uri = ""
    if cover_file_used is not None:
        extracted = extract_palette_from_image(cover_file_used, cache_dir=cache_dir)
        if extracted:
            palette = dict(extracted)
        watermark_uri = _build_soft_watermark_uri(cover_file_used, cache_dir=cache_dir)

    if include_hue_meta and cached_book_intro:
        palette["_cached_book_intro"] = cached_book_intro
    if not include_hue_meta:
        palette = {k: v for k, v in palette.items() if not k.startswith("_")}

    if not cover_uri:
        cover_uri = _typographic_cover_svg(key, author, palette)
    if not douban_url:
        douban_url = f"https://search.douban.com/book/subject_search?search_text={quote(key)}"

    return {
        **palette,
        "cover": cover_uri,
        "cover_watermark": watermark_uri,
        "douban_url": douban_url,
        "weread_url": f"https://weread.qq.com/web/search/books?keyword={quote(key)}",
    }
