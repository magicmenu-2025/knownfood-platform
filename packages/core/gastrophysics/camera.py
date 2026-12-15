"""Measure an overhead sRGB frame with a co-registered mask and a clean-vessel reference.

The station supplies its calibrated image, well/food segmentation and calibrated
pass observations. Regions outside the plate are zero, the clean well is 1, rim
is 2, and the three food regions are 3–5. Unknown pixels invalidate the frame.
"""

import base64
import binascii
from collections import Counter
from io import BytesIO
from itertools import combinations
from math import sqrt
from typing import Annotated, Any

from PIL import Image, UnidentifiedImageError
from pydantic import Field, StrictBool

from .colorimetry import Lab, Measurement, de00, lrv


def srgb_lab(rgb: tuple[int, int, int]) -> Lab:
    channels = [v / 255 for v in rgb]
    r, g, b = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
    xyz = (
        (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047,
        0.2126729 * r + 0.7151522 * g + 0.072175 * b,
        (0.0193339 * r + 0.119192 * g + 0.9503041 * b) / 1.08883,
    )
    x, y, z = [v ** (1 / 3) if v > (6 / 29) ** 3 else (841 / 108) * v + 4 / 29 for v in xyz]
    return min(100.0, max(0.0, 116 * y - 16)), 500 * (x - y), 200 * (y - z)


def frame(data: str, mode: str) -> Image.Image:
    try:
        raw = base64.b64decode(data, validate=True)
        with Image.open(BytesIO(raw), formats=("PNG", "JPEG")) as image:
            if max(image.size) > 512 or min(image.size) < 8:
                raise ValueError("Expected an 8–512 pixel station frame")
            if mode == "L" and image.mode != "L":
                raise ValueError("Mask must be a grayscale label image")
            return image.convert(mode)
    except (binascii.Error, UnidentifiedImageError, OSError) as exc:
        raise ValueError("Invalid calibrated frame") from exc


def fit_plate(labels: bytes, w: int, h: int) -> tuple[float, float, float, float, float]:
    """Fit a conic to the foreground boundary in normalized image coordinates."""
    rows = [[0.0] * 6 for _ in range(5)]
    for i, label in enumerate(labels):
        x, y = i % w, i // w
        if not label or (
            0 < x < w - 1 and 0 < y < h - 1 and all(labels[j] for j in (i - 1, i + 1, i - w, i + w))
        ):
            continue
        u, v = (x - w / 2) / w, (y - h / 2) / h
        terms = (u * u, u * v, v * v, u, v)
        for row, a in zip(rows, terms, strict=True):
            for j, b in enumerate(terms):
                row[j] += a * b
            row[5] += a
    for j in range(5):
        pivot = max(range(j, 5), key=lambda k: abs(rows[k][j]))
        rows[j], rows[pivot] = rows[pivot], rows[j]
        divisor = rows[j][j]
        if abs(divisor) < 1e-12:
            raise ValueError("Degenerate plate boundary")
        rows[j] = [v / divisor for v in rows[j]]
        for k in range(5):
            if k != j:
                factor = rows[k][j]
                rows[k] = [a - factor * b for a, b in zip(rows[k], rows[j], strict=True)]
    return ellipse_radius(w, h, *(row[-1] for row in rows))


def ellipse_radius(
    w: int, h: int, a: float, b: float, c: float, d: float, e: float
) -> tuple[float, float, float, float, float]:
    """Convert normalized conic coefficients into a pixel-space radius quadratic."""
    det = 4 * a * c - b * b
    if det <= 0:
        raise ValueError("Plate boundary does not fit an ellipse")
    u, v = (b * e - 2 * c * d) / det, (b * d - 2 * a * e) / det
    scale = 1 + a * u * u + b * u * v + c * v * v
    if a * scale <= 0:
        raise ValueError("Invalid ellipse scale")
    return (
        w * (u + 0.5),
        h * (v + 0.5),
        a / (scale * w * w),
        b / (scale * w * h),
        c / (scale * h * h),
    )


def smudges(defects: dict[tuple[int, int], float]) -> list[float]:
    """Report one peak per four-connected rim defect."""
    peaks = []
    while defects:
        point, peak = defects.popitem()
        pending = [point]
        while pending:
            x, y = pending.pop()
            for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                value = defects.pop(neighbor, None)
                if value is not None:
                    peak = max(peak, value)
                    pending.append(neighbor)
        peaks.append(peak)
    if len(peaks) > 4096:
        raise ValueError("Rim too fragmented for calibrated telemetry")
    return peaks or [0.0]


class Camera(Measurement):
    image_base64: str | None = Field(default=None, min_length=1, max_length=1_500_000)
    mask_base64: str = Field(min_length=1, max_length=500_000)
    clean_rim_lab: Lab
    calibrated_srgb: StrictBool
    height_to_width_ratio: Annotated[float, Field(ge=0, le=5)]
    contour_aligned: StrictBool
    free_liquid_halo: StrictBool
    grease_pool: StrictBool

    def measure(self) -> dict[str, Any]:
        if not self.image_base64:
            raise ValueError("Calibrated image data required")
        img, mask = frame(self.image_base64, "RGB"), frame(self.mask_base64, "L")
        if img.size != mask.size:
            raise ValueError("Image and mask dimensions differ")
        w, h = mask.size
        labels = mask.tobytes()
        counts = Counter(labels)
        if (
            set(counts) - set(range(6))
            or not all(counts[i] for i in (0, 1, 2))
            or not sum(counts[i] for i in (3, 4, 5))
        ):
            raise ValueError("Mask must include plate exterior, well, rim and food")
        cx, cy, a, b, c = fit_plate(labels, w, h)

        def radius(x: float, y: float) -> float:
            dx, dy = x - cx, y - cy
            return sqrt(max(0.0, a * dx * dx + b * dx * dy + c * dy * dy))

        intersection = union = 0
        raw = img.tobytes()
        sum_x = sum_y = 0
        light = []
        defects = {}
        sums = [[0.0, 0.0, 0.0] for _ in range(6)]
        for i, label in enumerate(labels):
            x, y = i % w, i // w
            fitted = radius(x, y) <= 1
            intersection += bool(label and fitted)
            union += bool(label or fitted)
            lab = srgb_lab((raw[3 * i], raw[3 * i + 1], raw[3 * i + 2]))
            for j, value in enumerate(lab):
                sums[label][j] += value
            if label < 2:
                continue
            if label == 2:
                difference = de00(lab, self.clean_rim_lab)
                if difference > 4:
                    defects[x, y] = difference
            else:
                light.append(lab[0])
                sum_x += x
                sum_y += y
        n = len(light)
        mean = sum(light) / n
        variance = sum((v - mean) ** 2 for v in light) / n
        skew = sum((v - mean) ** 3 for v in light) / n / variance**1.5 if variance else 0.0
        means: dict[int, Lab] = {
            k: (row[0] / counts[k], row[1] / counts[k], row[2] / counts[k])
            for k, row in enumerate(sums)
            if counts[k]
        }
        foods = [means[k] for k in (3, 4, 5) if k in means]
        plate = means[1]
        return dict(
            clinical_delta_lrv=min(abs(lrv(col[0]) - lrv(plate[0])) for col in [means[0], *foods]),
            food_to_plate_de00=min(de00(col, plate) for col in foods),
            min_adjacent_de00=min((de00(a, b) for a, b in combinations(foods, 2)), default=None),
            calibrated=self.calibrated_srgb,
            ellipse_fit=intersection / union,
            well_fill_pct=100 * n / (n + counts[1]),
            rim_delta_e=smudges(defects),
            visual_com_offset_pct=min(100.0, 100 * radius(sum_x / n, sum_y / n)),
            height_to_width_ratio=self.height_to_width_ratio,
            specular_skewness=skew,
            contour_aligned=self.contour_aligned,
            free_liquid_halo=self.free_liquid_halo,
            grease_pool=self.grease_pool,
            pigment_area_pct=[100 * counts[label] / n for label in (3, 4, 5)],
        )
