# langchain-polias

This package connects LangChain to [Polias](https://api.polias.eu/), a search engine with its own index, hosted in the EU.
Agents can use it to search the web, news, official sources and law.

## Installation

```bash
pip install -U langchain-polias
```

You need a Polias API key. Create an account at [api.polias.eu/account](https://api.polias.eu/account), as a company or as a
private person (private accounts: residents of Germany, Austria or Switzerland, 18 or older, non-commercial use only).
Each month, 1,000 searches are free for companies and 100 for private persons. More is available as packages, see
[pricing](https://api.polias.eu/pricing).

```bash
export POLIAS_API_KEY="pol_..."
```

## Tools

```python
from langchain_polias import PoliasAISearch, PoliasLegalSearch, PoliasSearch

search = PoliasSearch()
search.invoke({"query": "Kündigung Eigenbedarf", "areas": ["web", "legal"], "count": 5})
```

- `PoliasSearch` returns results with title, URL and a short snippet. The areas are `web`, `news` (last 30 days),
  `legal` (court decisions and legislation) and `official` (websites of public authorities,
  [available countries](https://api.polias.eu/search)). The optional `town` field focuses local results, e.g. `"Köln"`.
  With `web` and other areas, the results are shared: each other area gets `count` divided by the number of areas
  (rounded down), web gets the rest. The example above gives 3 web and 2 legal results.
- `PoliasAISearch` returns results for AI answers. Each result carries licence details and, where the licence allows,
  a longer excerpt. For `legal` results, the full text is included where the licence allows it. Where the licence asks
  for it, `attribution` names author, licence and changes. Please show it with the text.
- `PoliasLegalSearch` searches court decisions and legislation from the EU and European countries. It returns court,
  case number, date, ECLI and source. Its `country` field also takes `it` and `lu`. Please show the source notice (`notice`) with the result.

With an agent:

```python
from langchain.agents import create_agent

agent = create_agent(model, tools=[PoliasSearch(), PoliasLegalSearch()])  # any chat model with tool calling
```

## Retriever

```python
from langchain_polias import PoliasRetriever

retriever = PoliasRetriever(k=3, areas=["web", "legal"])
docs = retriever.invoke("Mietminderung Schimmel")
```

Where the licence asks for it, `metadata["attribution"]` names author, licence and changes as JSON text. Please show it
with the text.

## Options

All classes take these options:
- `country`: the country to search in. With `"de"`, `"at"` or `"ch"`, pages from the given country are preferred;
  without `country`, Polias searches Germany, Austria and Switzerland. Available countries:
  - web and AI search: `de`, `at`, `ch`, `li`, `nl`, `se`, `dk`, `no`, `fi`, `ee`, `lv`, `lt`, `bg`, `pl`, and `ie` for searches in English
  - news and official sources: see the [documentation](https://api.polias.eu/search)
  - law: `de`, `at`, `ch`, `eu`, `es`, `fr`, `ie`, `nl`

  The code is passed on as it is, so countries added later work without an update. If a country is not available for an
  area, the error message lists the available ones.
- `api_key`: use this instead of the environment variable.

Documentation: [api.polias.eu](https://api.polias.eu/) · Questions: hallo@polias.eu
