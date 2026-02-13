
from duckduckgo_search import DDGS
from typing import List, Dict, Any

def search_news(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """
    Search for news articles using DuckDuckGo.
    """
    try:
        results = []
        with DDGS() as ddgs:
            ddgs_gen = ddgs.news(query, safesearch='off', timelimit='d', max_results=max_results)
            for r in ddgs_gen:
                results.append({
                    "title": r['title'],
                    "body": r['body'],
                    "url": r['url'],
                    "source": r['source'],
                    "date": r['date']
                })
        return results
    except Exception as e:
        return [{"error": f"Search failed: {str(e)}"}]

def search_general(query: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """
    General web search for financial concepts or company details.
    """
    try:
        results = []
        with DDGS() as ddgs:
            ddgs_gen = ddgs.text(query, safesearch='off', max_results=max_results)
            for r in ddgs_gen:
                results.append({
                    "title": r['title'],
                    "body": r['body'],
                    "href": r['href']
                })
        return results
    except Exception as e:
        return [{"error": f"Search failed: {str(e)}"}]
