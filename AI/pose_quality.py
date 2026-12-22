"""Local pose validation and safe subject framing."""

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from threading import Lock

import cv2
import numpy as np
from PIL import Image

ASSETS = Path(__file__).resolve().parents[1] / "MobileApp" / "Assets" / "StreamingAssets"
POSE_MODEL = ASSETS / "pose_landmarker_lite.task"
RULES_FILE = ASSETS / "pose_rules.json"
BODY = np.asarray((0, 2, 5, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32))
FEET = np.asarray((27, 28, 29, 30, 31, 32))
CORE = np.asarray((0, 11, 12, 23, 24, 25, 26, 27, 28))
LOCK = Lock()
SPOT_LIMIT = .02


class PhotoRejected(ValueError):
    pass


@dataclass(frozen=True)
class Pose:
    points: np.ndarray
    world: np.ndarray


@lru_cache(maxsize=1)
def rules():
    return json.loads(RULES_FILE.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def landmarker():
    import mediapipe as mp

    if not POSE_MODEL.is_file():
        raise RuntimeError("MediaPipe poz modeli eksik. Scripts/setup_pose.ps1 dosyasını çalıştırın.")
    return mp.tasks.vision.PoseLandmarker.create_from_options(
        mp.tasks.vision.PoseLandmarkerOptions(
            base_options=mp.tasks.BaseOptions(model_asset_path=str(POSE_MODEL)),
            num_poses=2, min_pose_detection_confidence=.5, min_pose_presence_confidence=.5,
        )
    )


def detect(image: Image.Image):
    import mediapipe as mp

    frame = image.convert("RGB")
    frame.thumbnail((960, 960), Image.Resampling.LANCZOS)
    source = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.asarray(frame))
    with LOCK:
        found = landmarker().detect(source)
    return [
        Pose(np.asarray([(p.x, p.y, p.z, min(p.visibility or 0, p.presence or 0)) for p in points]),
             np.asarray([(p.x, p.y, p.z) for p in world]))
        for points, world in zip(found.pose_landmarks, found.pose_world_landmarks)
    ]


def body_bounds(pose: Pose):
    xy = pose.points[BODY, :2]
    head = pose.points[[0, 2, 5, 7, 8], 1].min()
    shoulder_y = pose.points[[11, 12], 1].mean()
    return (float(xy[:, 0].min()), float(head - max(0, shoulder_y - head) * .38),
            float(xy[:, 0].max()), float(xy[:, 1].max()))


def pose_issue(image: Image.Image, poses: list[Pose], live=False):
    cfg = rules()
    gray = np.asarray(image.convert("L"))
    if not poses:
        if gray.mean() < cfg["min_light"]:
            return "Daha aydınlık bir ortama geçin."
        return "Kişi algılanamadı. Kameraya dönüp boydan kadraja girin."
    if len(poses) != 1:
        return "Kadrajda yalnızca bir kişi bulunmalıdır."
    p = poses[0].points
    w = poses[0].world
    if not np.isfinite(p).all() or not np.isfinite(w).all():
        return "Vücut noktaları güvenilir biçimde algılanamadı."
    visible = p[:, 3] >= cfg["visibility"]
    left, top, right, bottom = body_bounds(poses[0])
    margin = cfg["frame_margin"]
    if not visible[0] or top < margin:
        return "Başınız kadraj dışında."
    if not visible[FEET].all() or bottom > 1 - margin:
        return "Ayaklarınız görünmüyor."
    if not visible[BODY].all() or left < margin or right > 1 - margin:
        return "Omuz, kollar, kalça ve dizler de görünmelidir."
    extent = bottom - top
    if extent < cfg["live_min_height" if live else "photo_min_height"]:
        return "Biraz daha yaklaşın."
    if live and extent > cfg["live_max_height"]:
        return "Biraz geri gidin."
    shoulders = p[[11, 12], :2].mean(axis=0)
    hips = p[[23, 24], :2].mean(axis=0)
    if max(abs(shoulders[0] - .5), abs(hips[0] - .5)) > cfg["max_center_offset"]:
        return "Vücudunuzu çerçeveye ortalayın."
    torso = max(.01, hips[1] - shoulders[1])
    width = abs(p[11, 0] - p[12, 0])
    yaw = abs(w[11, 2] - w[12, 2]) / max(.02, abs(w[11, 0] - w[12, 0]))
    if (width * image.width / image.height / torso < cfg["min_shoulder_ratio"] or
            yaw > cfg["max_shoulder_yaw"] or abs(p[0, 0] - shoulders[0]) > width * .48):
        return "Kameraya doğru dönün."
    if (abs(hips[0] - shoulders[0]) * image.width / image.height / torso > cfg["max_lean"] or
            abs(p[11, 1] - p[12, 1]) / torso > .25 or
            (p[27, 1] + p[28, 1]) / 2 - hips[1] < torso * 1.12):
        return "Dik durun ve iki ayağınızı yere basın."
    for elbow, wrist, hand in ((13, 15, 19), (14, 16, 20)):
        for index in (elbow, wrist, hand):
            x, y = p[index, :2]
            if shoulders[1] - torso * .12 < y < hips[1] + torso * .25 and abs(x - (shoulders[0] + hips[0]) * .5) < width * .49:
                return "Ellerinizi gövdenizden uzaklaştırın."
        if abs(p[wrist, 0] - hips[0]) < width * .55:
            return "Kollarınızı hafifçe iki yana açın."
    person = gray[max(0, int(top * image.height)):min(image.height, int(bottom * image.height)),
                  max(0, int(left * image.width)):min(image.width, int(right * image.width))]
    if not person.size:
        return "Kişi kadrajı okunamadı."
    sample = cv2.resize(person, (144, 216), interpolation=cv2.INTER_AREA)
    if sample.mean() < cfg["min_light"] or (sample < 32).mean() > .75:
        return "Daha aydınlık bir ortama geçin."
    if sample.mean() > cfg["max_light"]:
        return "Doğrudan ışığı azaltın. Görüntü aşırı parlak."
    if cv2.Laplacian(sample, cv2.CV_32F).var() < cfg["min_sharpness"]:
        return "Görüntü bulanık. Telefonu sabit tutun ve yeniden odaklanın."
    return None


def prepare_person(image: Image.Image):
    if min(image.size) < rules()["min_photo_edge"]:
        raise PhotoRejected("Daha yüksek çözünürlüklü, boydan bir fotoğraf seçin.")
    poses = detect(image)
    error = pose_issue(image, poses)
    if error:
        raise PhotoRejected(error)
    box = (0, 0, *image.size)
    left, top, right, bottom = body_bounds(poses[0])
    if bottom - top < rules()["live_min_height"]:
        # Keep the original aspect ratio and add space around all visible extremities.
        factor = min(1, max((bottom - top) / .80, (right - left) / .78))
        x = max(0, min((left + right - factor) * .5, 1 - factor))
        y = max(0, min((top + bottom - factor) * .5, 1 - factor))
        box = (int(x * image.width), int(y * image.height),
               min(image.width, round((x + factor) * image.width)),
               min(image.height, round((y + factor) * image.height)))
    if box == (0, 0, *image.size):
        return image, poses[0], box
    normalized = image.crop(box)
    points = poses[0].points.copy()
    points[:, 0] = (points[:, 0] * image.width - box[0]) / normalized.width
    points[:, 1] = (points[:, 1] * image.height - box[1]) / normalized.height
    return normalized, Pose(points, poses[0].world), box


def prepare_job(person, garment):
    person, pose, _ = prepare_person(person)
    return person, garment, pose


def is_dress_without_pants(labels: np.ndarray):
    from fashn_human_parser.labels import LABELS_TO_IDS

    dress = np.count_nonzero(labels == LABELS_TO_IDS["dress"])
    pants = np.count_nonzero(labels == LABELS_TO_IDS["pants"])
    return dress >= labels.size * .05 and pants <= dress * .03


def dress_output_issue(labels: np.ndarray):
    from fashn_human_parser.labels import LABELS_TO_IDS

    pants = np.count_nonzero(labels == LABELS_TO_IDS["pants"])
    dress = np.count_nonzero(labels == LABELS_TO_IDS["dress"])
    # Ignore tiny parser errors around an otherwise clean hem.
    if pants > max(labels.size * .012, dress * .04):
        return "Elbise sonucunda istenmeyen pantolon görünümü algılandı."
    return None


def add_ankle_hint(masked, source, labels):
    """Show skin above the shoes so the model does not extend them up the masked legs."""
    from fashn_human_parser.labels import LABELS_TO_IDS

    samples = (source[labels == LABELS_TO_IDS[name]] for name in ("legs", "arms", "hands"))
    skin = next((pixels for pixels in samples if len(pixels) >= 400), None)
    if skin is None:
        return masked
    skin = np.median(skin, axis=0)
    height = max(4, int(masked.shape[0] * .022))
    feet = cv2.connectedComponentsWithStats((labels == LABELS_TO_IDS["feet"]).astype(np.uint8))[2][1:]
    for x, y, width, _, area in feet:
        ankle = int(width * .55)
        if area < 300 or y < height or ankle < 4:
            continue
        # Darker sides read as a round leg. A flat color made the generated legs look flat too.
        shade = (1.04 - .30 * np.linspace(-1, 1, ankle) ** 2)[None, :, None]
        left = x + (width - ankle) // 2
        masked[y - height + 2:y + 2, left:left + ankle] = np.clip(skin * shade, 0, 255).astype(np.uint8)
    return masked


def _clothing_mask(labels, name, size, erosion):
    from fashn_human_parser.labels import LABELS_TO_IDS

    mask = cv2.resize((labels == LABELS_TO_IDS[name]).astype(np.uint8), size, interpolation=cv2.INTER_NEAREST)
    return cv2.erode(mask, np.ones((erosion, erosion), np.uint8)) > 0


def _smooth_lab(image):
    pixels = cv2.GaussianBlur(np.asarray(image.convert("RGB")), (5, 5), 0)
    return cv2.cvtColor(pixels.astype(np.float32) / 255, cv2.COLOR_RGB2LAB)


def color_spot(original, garment, garment_labels, output, output_labels):
    """Return the share of the top covered by one patch that neither input explains."""
    height, width = garment_labels.shape
    reference = _smooth_lab(garment.resize((width, height), Image.Resampling.LANCZOS))
    reference = reference[_clothing_mask(garment_labels, "top", (width, height), 7)]
    area = _clothing_mask(output_labels, "top", output.size, 5)
    if len(reference) < 500 or np.count_nonzero(area) < 500:
        return 0.0
    # Lightness follows folds and shadows, so hue and chroma carry most of the distance.
    weights = np.asarray((.25, 1, 1), dtype=np.float32)
    bins, counts = np.unique(np.round(reference / 4), axis=0, return_counts=True)
    palette = bins[counts >= len(reference) * .005] * 4 * weights
    if not len(palette):
        return 0.0
    result = _smooth_lab(output)
    before = _smooth_lab(original.resize(output.size, Image.Resampling.LANCZOS))
    colors = result[area] * weights
    distance = np.full(len(colors), np.inf, dtype=np.float32)
    for color in palette:
        distance = np.minimum(distance, np.linalg.norm(colors - color, axis=1))
    unexplained = np.zeros(area.shape, dtype=np.uint8)
    unexplained[area] = distance > 8
    unexplained[np.linalg.norm(result - before, axis=2) <= 8] = 0
    unexplained = cv2.morphologyEx(unexplained, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    share = cv2.connectedComponentsWithStats(unexplained)[2][1:, cv2.CC_STAT_AREA].max(initial=0) / np.count_nonzero(area)
    # A shift across most of the garment is lighting or white balance, not an invented patch.
    return float(share) if share < .4 else 0.0


def output_issue(original: Image.Image, output: Image.Image, reference: Pose):
    if min(output.size) < 128 or abs((output.width / output.height) / (original.width / original.height) - 1) > .045:
        return "Sonuç boyutları kişi kadrajıyla eşleşmiyor."
    sample = output.convert("RGB").resize((144, 216), Image.Resampling.BILINEAR)
    rgb = np.asarray(sample, dtype=np.float32) / 255
    baseline = np.asarray(original.resize(sample.size, Image.Resampling.BILINEAR), dtype=np.float32) / 255
    if rgb.std(axis=(0, 1)).mean() < .025 or np.abs(rgb.mean(axis=(0, 1)) - baseline.mean(axis=(0, 1))).max() > .28:
        return "Sonuçta boş alan veya aşırı renk değişimi algılandı."
    found = detect(output)
    if len(found) != 1 or (found[0].points[CORE, 3] < .39).sum() > 1:
        return "Sonuçta yüz ve vücut güvenilir biçimde algılanamadı."
    reference_points = reference.points
    new_points = found[0].points
    displacement = np.linalg.norm(reference_points[CORE, :2] - new_points[CORE, :2], axis=1)
    if displacement[0] > .09 or np.median(displacement) > .075 or (displacement > .14).sum() >= 3:
        return "Sonuçta kişinin pozu veya yüz konumu fazla değişti."
    center = reference_points[0, :2] * np.asarray((144, 216))
    x, y = np.round(center).astype(int)
    x0, x1, y0, y1 = max(0, x - 6), min(144, x + 6), max(0, y - 6), min(216, y + 6)
    if x1 > x0 and y1 > y0 and abs(rgb[y0:y1, x0:x1] - baseline[y0:y1, x0:x1]).mean() > .30:
        return "Yüz bölgesindeki değişim çok büyük."
    return None
