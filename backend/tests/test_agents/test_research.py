"""The research agent: its own search queries, numbered sources and reliability ratings."""

from app.agents.research_agent import ResearchAgent
from tests.fakes import FakeLLM, broken, failing_search

CONTEXT = {"problem": "Launch now?", "options": ["Launch", "Wait"], "findings": []}
FINDING = {
    "output": "Demand is up 12% [1]. Rivals launch in May [2].",
    "confidence": 0.8,
    "key_points": ["demand up [1]"],
    "source_notes": [
        {"number": 1, "reliability": "high", "why": "Official statistics"},
        {"number": 2, "reliability": "low", "why": "Vendor blog"},
    ],
}
PAGES = {
    "demand statistics 2026": [
        {"title": "Stats office", "url": "https://stats.example/a", "content": "Demand is up 12%."},
        {"title": "Shared", "url": "https://shared.example/s", "content": "Both found this."},
    ],
    "competitor launch dates": [
        {
            "title": "Vendor blog",
            "url": "https://vendor.example/b",
            "content": "Rivals launch in May.",
        },
        {"title": "Shared", "url": "https://shared.example/s", "content": "Both found this."},
    ],
}


def searching(asked: list[str]):
    async def search(query: str) -> dict:
        asked.append(query)
        return {"results": PAGES.get(query, [])}

    return search


def llm(**overrides) -> FakeLLM:
    handlers = {
        "SearchQueries": lambda s, u: {"queries": list(PAGES)},
        "ResearchFinding": lambda s, u: FINDING,
    }
    return FakeLLM(**{**handlers, **overrides})


async def test_research_writes_its_own_queries_and_runs_each_one():
    asked: list[str] = []
    result = await ResearchAgent(llm(), searching(asked)).run("t1", "Market demand", CONTEXT)
    assert sorted(asked) == sorted(PAGES)
    assert [c["query"] for c in result.tool_calls] == list(PAGES)
    assert result.tokens_used == 20  # the queries and the finding


async def test_results_are_merged_without_repeats_and_numbered_for_the_model():
    fake = llm()
    result = await ResearchAgent(fake, searching([])).run("t1", "Market demand", CONTEXT)
    assert result.sources == [
        "https://stats.example/a",
        "https://vendor.example/b",
        "https://shared.example/s",
    ]
    prompt = fake.prompts("ResearchFinding")[0]
    assert "[1] Stats office" in prompt and "[2] Vendor blog" in prompt and "[3] Shared" in prompt
    assert prompt.count("Both found this.") == 1


async def test_each_source_keeps_its_reliability_rating():
    result = await ResearchAgent(llm(), searching([])).run("t1", "Market demand", CONTEXT)
    assert result.source_details == [
        {
            "number": 1,
            "url": "https://stats.example/a",
            "title": "Stats office",
            "reliability": "high",
            "why": "Official statistics",
        },
        {
            "number": 2,
            "url": "https://vendor.example/b",
            "title": "Vendor blog",
            "reliability": "low",
            "why": "Vendor blog",
        },
        {
            "number": 3,
            "url": "https://shared.example/s",
            "title": "Shared",
            "reliability": None,
            "why": None,
        },
    ]


async def test_research_falls_back_to_one_query_when_it_cannot_write_them():
    asked: list[str] = []
    result = await ResearchAgent(llm(SearchQueries=broken), searching(asked)).run(
        "t1", "Market demand", CONTEXT
    )
    assert asked == ["Market demand Launch now?"]
    assert result.error is None


async def test_research_still_answers_when_search_fails():
    fake = llm()
    result = await ResearchAgent(fake, failing_search).run("t1", "Market demand", CONTEXT)
    assert result.error is None and result.sources == [] and result.source_details == []
    assert "No search results" in fake.prompts("ResearchFinding")[0]
    assert result.tool_calls[0]["error"] == "Tavily is down"


async def test_long_queries_are_cut_to_what_the_search_service_accepts():
    asked: list[str] = []
    fake = llm(SearchQueries=lambda s, u: {"queries": ["x" * 900]})
    await ResearchAgent(fake, searching(asked)).run("t1", "Market demand", CONTEXT)
    assert len(asked[0]) == 380
