import json

import httpx
import llm
from click.testing import CliRunner
from llm.cli import cli
import pytest

import llm_suprsonic as plugin

SHORT = "https://youtu.be/arj7oStGLkU?si=private"
VIDEO = "https://www.youtube.com/watch?v=arj7oStGLkU"
LINES = [{"start": 2.87, "text": "first\nline"}, {"start": 3683, "text": "second"}]
EXPECTED = f"Source: {VIDEO}\n\n[00:00:02] first line\n[01:01:23] second"


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_USER_PATH", str(tmp_path))
    monkeypatch.setenv("SUPRSONIC_API_KEY", "fake-only")
    monkeypatch.setattr(httpx.Client, "send", lambda *a, **k: pytest.fail("unexpected HTTP call"))


def reply(monkeypatch, body, status=200):
    requests = []

    def respond(self, request, **kwargs):
        requests.append(request)
        return httpx.Response(status, json=body, request=request)

    monkeypatch.setattr(httpx.Client, "send", respond)
    return requests


def run(*args):
    return CliRunner().invoke(cli, ["captions", *args], catch_exceptions=False)


def test_plugin_discovery_and_preview_do_not_read_keys(monkeypatch):
    requests = reply(monkeypatch, {"success": True, "data": {"lines": LINES}})
    monkeypatch.setattr(llm, "get_key", lambda **kw: pytest.fail("credential access on preview"))
    fragment = llm.get_fragment_loaders()["captions"](SHORT)
    assert isinstance(fragment, llm.Fragment)
    assert str(fragment) == EXPECTED and fragment.source == VIDEO
    assert "suprsonic_captions" in llm.get_tools()
    assert plugin.suprsonic_captions(SHORT) == EXPECTED
    assert run(SHORT).output == EXPECTED + "\n"
    assert len(requests) == 3
    for request in requests:
        assert str(request.url) == "https://suprsonic.ai/v1/video/captions/preview"
        assert json.loads(request.content) == {"url": VIDEO}
        assert "authorization" not in request.headers
        assert request.headers["user-agent"] == plugin.AGENT


def test_free_limit_cannot_spend_even_when_a_key_is_saved(monkeypatch):
    requests = reply(monkeypatch, {"success": False}, 429)
    result = run(SHORT)
    assert result.exit_code == 1
    assert "Preview limit" in result.output
    assert len(requests) == 1 and "authorization" not in requests[0].headers


def test_one_credit_request_using_real_sdk(monkeypatch):
    requests = reply(monkeypatch, {"success": True, "data": {"captions": {"lines": LINES}}, "credits_used": 1})
    result = run("--use-credit", SHORT)
    assert result.exit_code == 0 and result.output == EXPECTED + "\n"
    request, = requests
    assert str(request.url) == "https://suprsonic.ai/v1/agent"
    assert request.headers["authorization"] == "Bearer fake-only"
    assert request.headers["user-agent"].startswith(plugin.AGENT)
    assert json.loads(request.content) == {
        "capability": "video-info", "params": {"url": VIDEO, "captions": "original", "caption_times": True}
    }


@pytest.mark.parametrize("balance", [{"credits": 11}, {"data": {"credits": 11}}])
def test_balance_shows_only_credits_and_public_links(monkeypatch, balance):
    requests = reply(monkeypatch, {**balance, "email": "private", "card_update_url": "private"})
    result = run("--balance")
    assert result.exit_code == 0
    assert requests[0].method == "GET" and requests[0].url.path == "/v1/account"
    assert "11 credits" in result.output and "private" not in result.output
    assert plugin.PACK in result.output and plugin.PRO in result.output


def test_refusal_exposes_no_signed_links_or_remote_text(monkeypatch):
    requests = reply(monkeypatch, {"detail": {"detail": "private", "checkout": "private"}}, 402)
    result = run("--use-credit", SHORT)
    assert result.exit_code == 1 and len(requests) == 1
    assert plugin.PACK in result.output and plugin.PRO in result.output
    assert "private" not in result.output and "fake-only" not in result.output


def test_no_fallback_to_paid_audio(monkeypatch):
    requests = reply(monkeypatch, {"success": True, "data": {"captions_languages": []}})
    result = run("--use-credit", SHORT)
    assert result.exit_code == 1 and "No timed captions" in result.output
    assert len(requests) == 1


@pytest.mark.parametrize("url", ["file:///etc/hosts", "https://user@youtu.be/id", "https://notyoutube.com/watch?v=id",
                                 "https://www.youtube.com/playlist?list=PL", "http://localhost", "https://tiktok.com/@a"])
def test_no_request_for_non_video_input(url):
    assert run("--use-credit", url).exit_code == 1
    assert run(url).exit_code == 1


def test_normalized_urls():
    assert plugin.video_url(VIDEO + "&list=PL000") == VIDEO
    assert plugin.video_url("https://youtube.com/shorts/arj7oStGLkU") == VIDEO
    tiktok = "https://www.tiktok.com/@example.media/video/1234567890123456789"
    assert plugin.video_url(tiktok + "?token=abc") == tiktok


def test_ambiguous_options_spend_nothing():
    for args in [(), ("--balance", SHORT), ("--balance", "--use-credit"), ("--use-credit",)]:
        assert run(*args).exit_code == 2


def test_bad_public_response_is_not_a_source(monkeypatch):
    reply(monkeypatch, {"success": False, "message": "private"})
    with pytest.raises(plugin.CaptionError, match="Could not read"):
        plugin.captions(SHORT)
    assert "private" not in plugin.suprsonic_captions(SHORT)


def test_terminal_controls_are_stripped(monkeypatch):
    reply(monkeypatch, {"success": True, "data": {"lines": [{"start": 0, "text": "a\x1b\x07b"}]}})
    assert run(SHORT).output.endswith("ab\n")


def test_missing_key_gives_signup_link_without_calling_api(monkeypatch):
    monkeypatch.delenv("SUPRSONIC_API_KEY")
    monkeypatch.setattr("suprsonic.client.saved_key", lambda: None)
    result = run("--use-credit", VIDEO)
    assert result.exit_code == 1 and plugin.KEY in result.output
