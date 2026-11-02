from types import SimpleNamespace

import pytest

from scripts.offline_fitcoach import map_checkpoint


def test_checkpoint_conversion_requires_all_inference_weights():
    tensor = SimpleNamespace(shape=(3, 2))
    expected = {"0.cnn.0.weight": tensor, "2.1.weight": tensor}
    checkpoint = {"module.features.0.weight": tensor, "module.classifier.1.weight": tensor,
                  "module.detector_1.weight": tensor}
    converted, ignored = map_checkpoint(expected, checkpoint)
    assert list(converted) == list(expected)
    assert all(value is tensor for value in converted.values())
    assert ignored == ["module.detector_1.weight"]
    del checkpoint["module.classifier.1.weight"]
    with pytest.raises(ValueError, match="Missing or mismatched"):
        map_checkpoint(expected, checkpoint)


def test_checkpoint_conversion_rejects_shape_and_unknown_extras():
    tensor = SimpleNamespace(shape=(3, 2))
    expected = {"2.1.weight": tensor}
    with pytest.raises(ValueError, match="Missing or mismatched"):
        map_checkpoint(expected, {"module.classifier.1.weight": SimpleNamespace(shape=(2, 3))})
    with pytest.raises(ValueError, match="Unexpected unused"):
        map_checkpoint(expected, {"module.classifier.1.weight": tensor, "unrecognized": tensor})
