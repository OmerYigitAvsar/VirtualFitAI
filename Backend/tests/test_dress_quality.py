import numpy as np
import pytest
from fashn_human_parser.labels import LABELS_TO_IDS

from AI.pose_quality import add_ankle_hint, dress_output_issue, is_dress_without_pants


def test_only_a_standalone_dress_enables_masking():
    labels = np.zeros((100, 100), dtype=np.uint8)
    labels[25:75, 25:75] = LABELS_TO_IDS["dress"]
    assert is_dress_without_pants(labels)

    labels[75:90, 35:65] = LABELS_TO_IDS["pants"]
    assert not is_dress_without_pants(labels)

    labels[25:75, 25:75] = LABELS_TO_IDS["top"]
    assert not is_dress_without_pants(labels)


def test_dress_result_rejects_visible_pants_but_ignores_small_parser_errors():
    labels = np.zeros((100, 100), dtype=np.uint8)
    labels[25:75, 25:75] = LABELS_TO_IDS["dress"]
    labels[75:77, 35:65] = LABELS_TO_IDS["pants"]
    assert dress_output_issue(labels) is None

    labels[75:90, 35:65] = LABELS_TO_IDS["pants"]
    assert "pantolon" in dress_output_issue(labels)


def masked_person(skin_label=None):
    source = np.full((864, 576, 3), 200, dtype=np.uint8)
    labels = np.zeros((864, 576), dtype=np.uint8)
    if skin_label:
        labels[300:400, 100:130] = LABELS_TO_IDS[skin_label]
        source[300:400, 100:130] = (190, 140, 110)
    for left in (200, 320):
        labels[760:820, left:left + 60] = LABELS_TO_IDS["feet"]
        source[760:820, left:left + 60] = (120, 20, 40)
    masked = np.full_like(source, 127)
    masked[760:820] = source[760:820]
    return masked, source, labels


@pytest.mark.parametrize("skin_label", ["arms", "hands", "legs"])
def test_ankle_hint_puts_skin_above_both_shoes_and_keeps_the_shoes(skin_label):
    masked, source, labels = masked_person(skin_label)
    hinted = add_ankle_hint(masked.copy(), source, labels)
    for center in (230, 350):
        red, green, blue = hinted[750, center].astype(int)
        assert red > green > blue
    assert (hinted[765:] == masked[765:]).all()
    assert (hinted[:730] == masked[:730]).all()


def test_ankle_hint_needs_a_visible_skin_sample():
    masked, source, labels = masked_person()
    assert (add_ankle_hint(masked.copy(), source, labels) == masked).all()
