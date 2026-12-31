import json
from unittest.mock import Mock, patch

import pytest

from langchain_polias import PoliasAISearch, PoliasRetriever, PoliasSearch


def _resp(payload, status=200):
    r = Mock()
    r.status_code = status
    r.json.return_value = payload
    r.text = str(payload)
    return r


def test_key_required(monkeypatch):
    monkeypatch.delenv("POLIAS_API_KEY", raising=False)
    with pytest.raises(ValueError):
        PoliasSearch()


def test_key_hidden():
    assert "pol_secret" not in repr(PoliasSearch(api_key="pol_secret"))


@patch("langchain_polias._client.requests.get")
def test_search_areas(mock_get):
    mock_get.return_value = _resp(
        {
            "result_filter": ["legal"],
            "legal": {"results": [{"title": "L", "url": "https://l", "snippet": "s", "hinweis": "Quelle"}]},
        }
    )
    out = PoliasSearch(api_key="pol_t").invoke({"query": "q", "areas": ["legal"]})
    assert mock_get.call_args.kwargs["params"]["result_filter"] == "recht"
    assert out == [{"area": "legal", "title": "L", "url": "https://l", "snippet": "s", "notice": "Quelle"}]


@pytest.mark.parametrize(
    ("areas", "count", "expected"),
    [
        (["web", "legal"], 5, {"recht_count": 2}),
        (["web", "news"], 10, {"news_count": 5}),
        (["web", "news", "legal"], 5, {"news_count": 1, "recht_count": 1}),
        (["legal", "web"], 4, {"recht_count": 2}),
        (["web", "legal"], 1, {}),
        (["news", "legal"], 5, {}),
        (["web"], 5, {}),
        (None, 5, {}),
    ],
)
@patch("langchain_polias._client.requests.get")
def test_search_shares_results_with_web(mock_get, areas, count, expected):
    mock_get.return_value = _resp({"result_filter": [], "web": {"results": []}})
    args = {"query": "q", "count": count}
    if areas is not None:
        args["areas"] = areas
    PoliasSearch(api_key="pol_t").invoke(args)
    params = mock_get.call_args.kwargs["params"]
    assert {k: v for k, v in params.items() if k in ("recht_count", "news_count")} == expected


@patch("langchain_polias._client.requests.get")
def test_ai_search_full_text(mock_get):
    mock_get.return_value = _resp({"legal": [{"titel": "U", "url": "https://u", "volltext": "VT", "lizenz": "CC0"}]})
    out = PoliasAISearch(api_key="pol_t").invoke({"query": "q", "areas": ["legal"]})
    assert out[0]["text"] == "VT" and out[0]["full_text"] is True and out[0]["license"] == "CC0"


@patch("langchain_polias._client.requests.get")
def test_retriever(mock_get):
    mock_get.return_value = _resp({"web": [{"title": "W", "url": "https://w", "snippet": "s"}]})
    docs = PoliasRetriever(api_key="pol_t", k=1).invoke("q")
    assert docs[0].page_content == "s" and docs[0].metadata["url"] == "https://w"
    assert mock_get.call_args.args[0] == "https://api.polias.eu/v1/ki"


@patch("langchain_polias._client.requests.get")
def test_error(mock_get):
    mock_get.return_value = _resp({"error": "API key missing or unknown"}, 401)
    with pytest.raises(ValueError, match="401"):
        PoliasSearch(api_key="pol_bad").invoke({"query": "q"})


@pytest.mark.parametrize(
    ("country", "expected"),
    [
        (None, {}),
        ("", {}),
        ("nl", {"country": "NL"}),
        ("LV", {"country": "LV"}),
        ("LT", {"country": "LT"}),
        ("bg", {"country": "BG"}),
        ("PL", {"country": "PL"}),
        ("at", {"country": "AT"}),
        ("ie", {"country": "IE"}),
        ("de, at", {"country": "DE,AT"}),
    ],
)
@patch("langchain_polias._client.requests.get")
def test_country_selects_index(mock_get, country, expected):
    mock_get.return_value = _resp({"results": []})
    PoliasSearch(api_key="pol_t", country=country).invoke({"query": "q"})
    params = mock_get.call_args.kwargs["params"]
    assert {k: v for k, v in params.items() if k in ("country", "land", "lang") and v is not None} == expected
    PoliasRetriever(api_key="pol_t", country=country).invoke("q")
    params = mock_get.call_args.kwargs["params"]
    assert {k: v for k, v in params.items() if k in ("country", "land", "lang") and v is not None} == expected


@patch("langchain_polias._client.requests.get")
def test_lang_still_works(mock_get):
    mock_get.return_value = _resp({"results": []})
    PoliasSearch(api_key="pol_t", lang="en").invoke({"query": "q"})
    params = mock_get.call_args.kwargs["params"]
    assert params["lang"] == "en"


ATTRIBUTION = {"title": "W", "license": "CC BY-SA 4.0", "author": "Änne", "answers": [{"author": "B"}]}


@patch("langchain_polias._client.requests.get")
def test_attribution(mock_get):
    web = [{"title": "W", "url": "https://w", "excerpt": "e", "attribution": ATTRIBUTION}, {"title": "X", "url": "https://x"}]
    mock_get.return_value = _resp({"web": web})
    out = PoliasAISearch(api_key="pol_t").invoke({"query": "q"})
    assert out[0]["attribution"] == ATTRIBUTION and "attribution" not in out[1]
    docs = PoliasRetriever(api_key="pol_t", k=2).invoke("q")
    assert json.loads(docs[0].metadata["attribution"]) == ATTRIBUTION and "Änne" in docs[0].metadata["attribution"]
    assert "attribution" not in docs[1].metadata
