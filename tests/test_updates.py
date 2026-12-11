import io
import json
import urllib.error

import pytest

from mud4all import updates


def answer(data):
    def opener(request, timeout):
        return io.BytesIO(data)
    return opener


def release(tag, url=updates.REPOSITORY + "/releases/tag/x"):
    return json.dumps({"tag_name": tag, "html_url": url}).encode()


def test_compare_versions():
    assert updates.is_newer("v0.2.0", "0.1.0")
    assert updates.is_newer("0.10", "0.9.5")
    assert not updates.is_newer("v0.1.0", "0.1.0")
    assert not updates.is_newer("0.1", "0.1.0")
    assert not updates.is_newer("qualquer", "0.1.0")


def test_new_release():
    found = updates.check(answer(release("v99.0")))
    assert found.version == "99.0" and found.url.endswith("/releases/tag/x")


def test_up_to_date():
    assert updates.check(answer(release("v0.0.1"))) is None


def test_never_opens_an_address_outside_the_project():
    found = updates.check(answer(release("v99.0", "https://exemplo.com/virus.exe")))
    assert found.url == updates.REPOSITORY + "/releases"


def failing(error):
    def opener(request, timeout):
        raise error
    return opener


def test_no_release_published_yet():
    error = urllib.error.HTTPError(updates.LATEST_URL, 404, "Not Found", None, None)
    assert updates.check(failing(error)) is None


@pytest.mark.parametrize("opener", [failing(OSError("sem rede")), answer(b"<html>"), answer(b"{}")])
def test_errors(opener):
    with pytest.raises(updates.UpdateError):
        updates.check(opener)
