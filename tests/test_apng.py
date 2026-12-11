from pathlib import Path

import pytest

from mud4all import apng

ASSETS = Path(__file__).parent.parent / "mud4all" / "assets"


@pytest.mark.parametrize("name", ["brmud-engine-claro.png", "brmud-engine-escuro.png"])
def test_logo_has_two_frames(name):
    result = apng.frames((ASSETS / name).read_bytes())
    assert [delay for _png, delay in result] == [550, 550]
    assert result[0][0] != result[1][0]
    for png, _delay in result:
        assert png.startswith(apng.SIGNATURE) and b"acTL" not in png


def test_still_image_is_returned_as_is():
    data = (ASSETS / "icon.png").read_bytes()
    assert apng.frames(data) == [(data, 0)]
