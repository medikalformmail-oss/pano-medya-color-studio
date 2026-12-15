"""Professional color processing engine for Pano Medya Color Studio.

Includes restrained wedding-photo grading, subject-tone protection masks and
industry-standard .cube 3D LUT loading. All processing is performed in RGB/LAB.
"""
from pathlib import Path
import numpy as np
import cv2
from PIL import Image


def load_cube(path):
    """Load a .cube 3D LUT (DOMAIN_MIN/MAX and LUT_3D_SIZE supported)."""
    size = None
    domain_min = np.zeros(3, dtype=np.float32)
    domain_max = np.ones(3, dtype=np.float32)
    values = []
    with open(path, "r", encoding="utf-8-sig") as stream:
        for raw in stream:
            line = raw.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            key = parts[0].upper()
            if key in {"TITLE", "LUT_1D_SIZE"}:
                continue
            if key == "LUT_3D_SIZE":
                size = int(parts[1])
            elif key == "DOMAIN_MIN":
                domain_min = np.asarray([float(v) for v in parts[1:4]], dtype=np.float32)
            elif key == "DOMAIN_MAX":
                domain_max = np.asarray([float(v) for v in parts[1:4]], dtype=np.float32)
            else:
                if len(parts) >= 3:
                    values.append([float(v) for v in parts[:3]])
    if not size or size < 2 or len(values) != size ** 3:
        raise ValueError("Geçerli bir 3D .cube LUT bulunamadı veya LUT boyutu hatalı.")
    table = np.asarray(values, dtype=np.float32).reshape((size, size, size, 3))
    if np.any(domain_max <= domain_min):
        raise ValueError("LUT DOMAIN_MIN / DOMAIN_MAX değerleri geçersiz.")
    return {"size": size, "min": domain_min, "max": domain_max, "table": table}


def apply_cube_lut(rgb, lut, strength=100):
    if lut is None or strength <= 0:
        return rgb
    size = lut["size"]
    coords = (rgb.astype(np.float32) / 255.0 - lut["min"]) / (lut["max"] - lut["min"])
    coords = np.clip(coords, 0.0, 1.0) * (size - 1)
    lo = np.floor(coords).astype(np.int32)
    hi = np.minimum(lo + 1, size - 1)
    f = coords - lo
    # .cube ordering: red changes fastest, then green, then blue.
    table = lut["table"]
    r0, g0, b0 = lo[..., 0], lo[..., 1], lo[..., 2]
    r1, g1, b1 = hi[..., 0], hi[..., 1], hi[..., 2]
    fr, fg, fb = f[..., 0:1], f[..., 1:2], f[..., 2:3]
    c000 = table[b0, g0, r0]
    c100 = table[b0, g0, r1]
    c010 = table[b0, g1, r0]
    c110 = table[b0, g1, r1]
    c001 = table[b1, g0, r0]
    c101 = table[b1, g0, r1]
    c011 = table[b1, g1, r0]
    c111 = table[b1, g1, r1]
    c00 = c000 * (1-fr) + c100 * fr
    c10 = c010 * (1-fr) + c110 * fr
    c01 = c001 * (1-fr) + c101 * fr
    c11 = c011 * (1-fr) + c111 * fr
    c0 = c00 * (1-fg) + c10 * fg
    c1 = c01 * (1-fg) + c11 * fg
    mapped = np.clip((c0 * (1-fb) + c1 * fb) * 255.0, 0, 255)
    amount = np.clip(float(strength) / 100.0, 0, 1)
    return np.clip(rgb.astype(np.float32) * (1-amount) + mapped * amount, 0, 255).astype(np.uint8)



HSL_CHANNELS = {
    "red": 0, "orange": 15, "yellow": 30, "green": 60,
    "aqua": 90, "blue": 120, "purple": 145, "magenta": 165,
}


def apply_hsl_channels(rgb, settings):
    """Apply independent hue, saturation and lightness adjustments per hue band."""
    # Avoid an unnecessary RGB->HLS->RGB round-trip when the panel is untouched.
    # OpenCV's 8-bit conversion can otherwise shift a few channel values by 1-3.
    if not any(
        float(settings.get(f"hsl_{channel}_{component}", 0)) != 0
        for channel in HSL_CHANNELS
        for component in ("hue", "sat", "light")
    ):
        return rgb
    hls = cv2.cvtColor(rgb, cv2.COLOR_RGB2HLS).astype(np.float32)
    hue = hls[:, :, 0]
    saturation = hls[:, :, 2]
    for channel, center in HSL_CHANNELS.items():
        hue_shift = float(settings.get(f"hsl_{channel}_hue", 0))
        sat_shift = float(settings.get(f"hsl_{channel}_sat", 0))
        light_shift = float(settings.get(f"hsl_{channel}_light", 0))
        if not (hue_shift or sat_shift or light_shift):
            continue
        # Circular hue distance; soften transitions to avoid visible color bands.
        distance = np.abs(hue - center)
        distance = np.minimum(distance, 180.0 - distance)
        mask = np.exp(-0.5 * (distance / 8.0) ** 2)
        mask *= np.clip(saturation / 48.0, 0.0, 1.0)
        mask = mask[:, :, None]
        hls[:, :, 0] = np.mod(hls[:, :, 0] + mask[:, :, 0] * hue_shift * 0.5, 180.0)
        hls[:, :, 2] = np.clip(hls[:, :, 2] + mask[:, :, 0] * sat_shift * 2.55, 0, 255)
        hls[:, :, 1] = np.clip(hls[:, :, 1] + mask[:, :, 0] * light_shift * 2.55, 0, 255)
    return cv2.cvtColor(np.uint8(np.clip(hls, 0, 255)), cv2.COLOR_HLS2RGB)


def _protection_masks(rgb):
    """Soft heuristic masks; not a substitute for manual/AI segmentation."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    h, s, v = cv2.split(hsv)
    # Broad skin-color range in OpenCV's 0..179 hue space, softened at edges.
    skin_h = ((h >= 0) & (h <= 25)) | ((h >= 170) & (h <= 179))
    skin = skin_h & (s >= 28) & (s <= 190) & (v >= 45)
    # White fabrics/highlights and dark clothing/shadows.
    whites = (s <= 62) & (v >= 175)
    darks = v <= 55
    def soften(mask):
        m = (mask.astype(np.float32) * 255).astype(np.uint8)
        m = cv2.GaussianBlur(m, (0, 0), 3.0).astype(np.float32) / 255.0
        return m[..., None]
    return soften(skin), soften(whites), soften(darks)


def process_image(image, settings, reference=None, lut=None):
    """Apply edits to a PIL image; settings are immutable snapshots per job."""
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    original = rgb.copy()
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    if reference is not None and settings.get("match", 0) > 0:
        ref = cv2.cvtColor(np.asarray(reference.convert("RGB")), cv2.COLOR_RGB2LAB).astype(np.float32)
        src_lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
        src_mean, src_std = cv2.meanStdDev(src_lab)
        ref_mean, ref_std = cv2.meanStdDev(ref)
        matched = (src_lab - src_mean.reshape(1, 1, 3)) * (
            ref_std.reshape(1, 1, 3) / (src_std.reshape(1, 1, 3) + 1e-6)
        ) + ref_mean.reshape(1, 1, 3)
        amount = np.clip(settings["match"] / 100.0, 0, 1)
        src_lab = src_lab * (1-amount) + np.clip(matched, 0, 255) * amount
        bgr = cv2.cvtColor(np.uint8(np.clip(src_lab, 0, 255)), cv2.COLOR_LAB2BGR)

    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    l, a, b = cv2.split(lab)
    lum = l / 255.0
    l += (settings["highlights"] / 100.0) * np.maximum(lum - 0.48, 0) * 42
    l += (settings["shadows"] / 100.0) * np.maximum(0.52 - lum, 0) * 35
    l = (l - 128) * (1 + settings["contrast"] / 100.0) + 128
    l *= 2 ** (settings["exposure"] / 100.0)
    b += settings["temperature"] * 0.42 + settings["cream"] * 0.20
    a += settings["tint"] * 0.32
    graded_lab = cv2.merge([np.clip(l, 0, 255), np.clip(a, 0, 255), np.clip(b, 0, 255)])
    graded = cv2.cvtColor(np.uint8(graded_lab), cv2.COLOR_LAB2RGB)

    if settings.get("saturation", 0):
        hsv = cv2.cvtColor(graded, cv2.COLOR_RGB2HSV).astype(np.float32)
        hsv[:, :, 1] *= 1 + settings["saturation"] / 100.0
        graded = cv2.cvtColor(np.uint8(np.clip(hsv, 0, 255)), cv2.COLOR_HSV2RGB)

    graded = apply_hsl_channels(graded, settings)
    graded = apply_cube_lut(graded, lut, settings.get("lut_strength", 100))
    skin, whites, darks = _protection_masks(original)
    # Protection sliders blend the original pixels back into the processed result.
    protection = np.clip(
        skin * (settings.get("skin_protect", 65) / 100.0) +
        whites * (settings.get("white_protect", 75) / 100.0) +
        darks * (settings.get("dark_protect", 55) / 100.0), 0, 0.95
    )
    result = original.astype(np.float32) * protection + graded.astype(np.float32) * (1-protection)
    return Image.fromarray(np.uint8(np.clip(result, 0, 255)), "RGB")
