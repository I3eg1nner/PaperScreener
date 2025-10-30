#!/usr/bin/env python3

import time
import random
from typing import List, Tuple, Optional
from query.semantic_query import ss_search_papers

try:
    from tavily import TavilyClient
    TAVILY_AVAILABLE = True
except ImportError:
    TAVILY_AVAILABLE = False
    print("⚠️ tavily-python not installed. Install with: pip install tavily-python")


def search_with_tavily(query: str, api_key: str, max_retries: int = 3) -> Optional[dict]:
    """
    Search using Tavily API for paper-related content.
    
    Args:
        query: Search query (typically paper title)
        api_key: Tavily API key
        max_retries: Maximum number of retry attempts
    
    Returns:
        Dictionary with search results or None if failed
    """
    if not TAVILY_AVAILABLE:
        print("❌ Tavily API not available. Please install tavily-python.")
        return None
    
    if not api_key:
        print("❌ Tavily API key not provided.")
        return None
    
    try:
        client = TavilyClient(api_key=api_key)
        
        for attempt in range(1, max_retries + 1):
            try:
                # Use basic search with include_answer to get a concise summary
                # include_answer="basic" provides a summary answer from Tavily
                response = client.search(
                    query=query,
                    search_depth="basic",  # Basic search costs 1 credit
                    include_answer=True,  # Get Tavily's answer summary
                )
                
                return response
                
            except Exception as e:
                if attempt == max_retries:
                    print(f"❌ Tavily API error after {attempt} attempts: {e}")
                    return None
                
                wait = 2 * attempt + random.uniform(1, 3)
                print(f"⚠️ Tavily API error: {e}. Retrying in {wait:.1f}s (attempt {attempt}/{max_retries})...")
                time.sleep(wait)
        
        return None
        
    except Exception as e:
        print(f"❌ Failed to initialize Tavily client: {e}")
        return None


def extract_abstract_from_tavily_result(result: dict, title_hint: Optional[str] = None) -> Optional[str]:
    """
    Extract abstract from Tavily search result.
    Prioritizes the 'answer' field which provides a concise summary from Tavily.
    
    Args:
        result: Tavily search result dictionary
        title_hint: Paper title for validation (not used currently)
    
    Returns:
        Extracted abstract/answer or None
    """
    if not result:
        return None
    
    # Priority 1: Use Tavily's 'answer' field - this is the best summary
    answer = result.get("answer")
    if answer and isinstance(answer, str) and len(answer.strip()) > 20:
        return answer.strip()
    
    # Priority 2: Fallback to results content if answer is not available
    results = result.get("results", [])
    if not results:
        return None
    
    # Try to find the most relevant result
    for item in results:
        content = item.get("content", "")
        
        if content and len(content.strip()) > 50:
            # Clean up the content
            import re
            content = re.sub(r'\s+', ' ', content).strip()
            # Return first substantial content (limit to reasonable length)
            return content[:500] if len(content) > 500 else content
    
    return None


def crawl_abstract_with_tavily(title: str, url: Optional[str], api_key: str) -> Optional[str]:
    """
    Fetch abstract using Tavily API, with fallback to Semantic Scholar.
    Uses Tavily's 'answer' field which provides a concise summary of the paper.
    
    Args:
        title: Paper title
        url: Optional document page URL (not used with Tavily but kept for compatibility)
        api_key: Tavily API key
    
    Returns:
        Abstract/answer text or None
    """
    # Try Tavily first
    if api_key and TAVILY_AVAILABLE:
        # print(f"  🔍 Searching with Tavily API...")
        # Search using the paper title directly
        search_result = search_with_tavily(title, api_key)
        
        if search_result:
            abstract = extract_abstract_from_tavily_result(search_result, title)
            if abstract:
                # print(f"  ✅ Got answer from Tavily")
                return abstract
            else:
                print(f"  ⚠️ Tavily returned results but no valid answer")
    
    # Fallback to Semantic Scholar without API key
    print(f"  🔄 Falling back to Semantic Scholar...")
    try:
        result, total = ss_search_papers(title, result_limit=1, apikey=None)
        if total and isinstance(result, dict):
            abstract = result.get('abstract')
            if abstract:
                print(f"  ✅ Got abstract from Semantic Scholar")
                return abstract
    except Exception as e:
        print(f"  ⚠️ Semantic Scholar fallback failed: {e}")
    
    return None


def crawl_abstracts(tbd_entries: List[Tuple[str, Optional[str]]], output_path: str, tavily_api_key: Optional[str] = None) -> str:
    """
    Crawl abstracts for TBD entries using Tavily API.
    
    Note: When using Tavily API, the 'abstract' field in the output will contain
    Tavily's 'answer' - an AI-generated summary of the paper. This answer serves
    as the basis for LLM to determine relevance to research interests.
    
    Args:
        tbd_entries: List of (title, documentpage URL or None) tuples
        output_path: Path to save results
        tavily_api_key: Tavily API key (optional)
    
    Returns:
        Output file path
    """
    results = []
    successful_crawls = 0
    failed_crawls = 0
    
    # Check if Tavily is available
    if tavily_api_key and TAVILY_AVAILABLE:
        print("✅ Using Tavily API for abstract retrieval")
    else:
        print("⚠️ Tavily API not available, using Semantic Scholar fallback only")
    
    for i, (title, url) in enumerate(tbd_entries):
        print(f"\n🔍 Fetching abstract for: {title}")
        print(f"  📊 Progress: {i+1}/{len(tbd_entries)} | Success: {successful_crawls} | Failed: {failed_crawls}")
        
        abstract = crawl_abstract_with_tavily(title, url, tavily_api_key)
        
        if abstract:
            results.append({
                "title": title,
                "url": url or "N/A",
                "abstract": abstract,
            })
            successful_crawls += 1
            print(f"  ✅ Successfully retrieved abstract ({len(abstract)} chars)")
            # Polite delay between requests
            # time.sleep(random.uniform(2.0, 4.0))
        else:
            failed_crawls += 1
            print("  ❌ Failed to retrieve abstract.")
            # Shorter delay after failure
            time.sleep(random.uniform(1.0, 2.0))

    # Save to disk
    try:
        import json
        with open(output_path, "w", encoding="utf-8") as out_f:
            json.dump(results, out_f, indent=2, ensure_ascii=False)
        print(f"\n✅ Retrieved abstracts saved to {output_path}")
        print(f"  📈 Total: {len(tbd_entries)} | Success: {successful_crawls} | Failed: {failed_crawls}")
    except Exception as e:
        print(f"❌ Failed to write abstracts to {output_path}: {e}")
        raise

    return output_path
