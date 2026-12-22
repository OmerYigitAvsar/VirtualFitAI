import logging
from types import SimpleNamespace

import numpy as np
import pytest
from fashn_human_parser.labels import LABELS_TO_IDS
from PIL import Image

from AI import pose_quality
from AI.engine import Engine, GenerationRejected

LAVENDER, WHITE, GREY = (171, 150, 186), (240, 236, 232), (150, 150, 150)


def clothing(color, patch=None):
    pixels = np.full((288, 192, 3), 205, dtype=np.uint8)
    labels = np.zeros((288, 192), dtype=np.uint8)
    pixels[60:200, 40:150] = color
    labels[60:200, 40:150] = LABELS_TO_IDS["top"]
    if patch:
        pixels[165:200, 40:150] = patch
    return Image.fromarray(pixels), labels


def spot(output, person=GREY):
    source, _ = clothing(person)
    garment, garment_labels = clothing(LAVENDER)
    result, labels = output
    return pose_quality.color_spot(source, garment, garment_labels, result, labels)


def test_color_spot_finds_an_invented_patch_only():
    assert spot(clothing(LAVENDER)) == 0
    assert spot(clothing(LAVENDER, WHITE)) > pose_quality.SPOT_LIMIT
    # The same pixels already existed in the person's photo, for example under an open jacket.
    result, labels = clothing(LAVENDER, WHITE)
    garment, garment_labels = clothing(LAVENDER)
    assert pose_quality.color_spot(result, garment, garment_labels, result, labels) == 0


def test_a_global_light_change_is_not_a_spot():
    assert spot(clothing(WHITE)) == 0


class ScriptedEngine(Engine):
    def __init__(self, spots, monkeypatch, issues=None, retry_steps=30):
        self.steps, self.retry_steps, self.calls = 30, retry_steps, []
        self.pipeline = SimpleNamespace(logger=logging.getLogger("test"))
        self.images = [Image.new("RGB", (64, 96), (index * 40, 0, 0)) for index in range(3)]
        issues = issues or [None] * 3
        monkeypatch.setattr(pose_quality, "output_issue", lambda *_: issues[len(self.calls) - 1])
        monkeypatch.setattr(pose_quality, "color_spot", lambda *_: spots[len(self.calls) - 1])

    def _parse_clothing(self, _image):
        return np.zeros((96, 64), dtype=np.uint8)

    def render(self, *_args, steps, seed, segmentation_free):
        self.calls.append((steps, seed))
        return self.images[len(self.calls) - 1]


def generate(engine, monkeypatch):
    monkeypatch.setattr("AI.engine.encode_jpeg", lambda image: image)
    person = Image.new("RGB", (64, 96))
    return engine.generate_checked(person, person, "tops", "flat-lay", None)[0]


def test_retry_uses_a_new_seed_and_stops_at_the_first_clean_result(monkeypatch):
    engine = ScriptedEngine([.11, 0, 0], monkeypatch)
    assert generate(engine, monkeypatch) is engine.images[1]
    assert len(engine.calls) == 2
    assert engine.calls[0][1] != engine.calls[1][1]


def test_least_spotted_result_is_returned_when_every_attempt_has_a_spot(monkeypatch):
    engine = ScriptedEngine([.11, .05, .08], monkeypatch)
    assert generate(engine, monkeypatch) is engine.images[1]
    assert len({seed for _, seed in engine.calls}) == 3


def test_invalid_body_is_still_rejected(monkeypatch):
    engine = ScriptedEngine([0, 0, 0], monkeypatch, issues=["Sonuçta yüz algılanamadı."] * 3)
    with pytest.raises(GenerationRejected):
        generate(engine, monkeypatch)


def test_retries_can_be_disabled(monkeypatch):
    engine = ScriptedEngine([.11, 0, 0], monkeypatch, retry_steps=0)
    assert generate(engine, monkeypatch) is engine.images[0]
    assert len(engine.calls) == 1
