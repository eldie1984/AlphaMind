import os
from utils.logger import get_logger

logger = get_logger("news_tool")


def fetch_news(query: str, max_results: int = 5) -> dict:
    """Fetch recent news for a crypto asset. Auto-fallback to DuckDuckGo."""
    try:
        if os.getenv("TAVILY_API_KEY"):
            from langchain_community.tools.tavily_search import TavilySearchResults

            tool = TavilySearchResults(max_results=max_results)
            results = tool.invoke(query)
            logger.info(
                "news_fetched", extra={"source": "tavily", "query": query[:50]}
            )
            return {"query": query, "source": "tavily", "results": results}
        else:
            from langchain_community.tools import DuckDuckGoSearchRun

            tool = DuckDuckGoSearchRun()
            result = tool.invoke(query)
            logger.info(
                "news_fetched", extra={"source": "duckduckgo", "query": query[:50]}
            )
            return {"query": query, "source": "duckduckgo", "results": result}
    except Exception as e:
        logger.error("news_fetch_failed", extra={"error": str(e), "query": query[:50]})
        raise
