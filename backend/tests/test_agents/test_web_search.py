"""Web search tool: trims results and never raises."""

from app.tools.web_search import WebSearch


class StubTavily:
    def __init__(self, reply):
        self.reply = reply

    async def search(self, query, **kwargs):
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


async def test_keeps_only_title_url_and_content():
    raw = {
        "results": [{"title": "T", "url": "https://u", "content": "C", "score": 0.9}],
        "images": [],
    }
    assert await WebSearch(StubTavily(raw))("q") == {
        "results": [{"title": "T", "url": "https://u", "content": "C"}]
    }


async def test_reports_failures_as_data():
    assert await WebSearch(StubTavily(RuntimeError("quota")))("q") == {"error": "quota"}


async def test_without_a_client_it_says_search_is_not_configured():
    assert "TAVILY_API_KEY" in (await WebSearch(None)("q"))["error"]
