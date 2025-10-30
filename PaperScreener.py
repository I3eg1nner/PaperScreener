
#!/usr/bin/env python3

import os
import sys
import json
import time
from datetime import datetime

from config_manager import get_config_manager
from query.semantic_query import ss_search_papers
from query.dblp_query import dblp, make_output_filename
from query.llm_query import *
from query.crawler_query import crawl_abstracts


def get_titles_from_dblp(json_path) -> list:
    """Extract titles and document pages from DBLP JSON output"""
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Read json file fail: {e}")
        sys.exit(1)

    titles = []
    documentPage = []
    for item in data:
        title = item.get("title")
        page = item.get("documentpage")
        if title:
            titles.append(title)
            documentPage.append(page)

    return titles, documentPage


def search_from_semantic_scholar(titles: list, output_path: str, config_manager):
    """Search papers from Semantic Scholar and save results"""
    all_results = []
    result_limit = config_manager.get_semantic_scholar_result_limit()
    s2_api_key = config_manager.get_semantic_scholar_api_key()
    
    for title in titles:
        print(f"\n🔎 Searching Semantic Scholar for title: {title}")
        results, total = ss_search_papers(title, result_limit=result_limit, apikey=s2_api_key)
        if total == 0:
            print("  ❌ No results found.")
            continue
        all_results.append(results)
        time.sleep(2)  # polite pause between queries

    try:
        with open(output_path, "w", encoding="utf-8") as out_f:
            json.dump(all_results, out_f, indent=2, ensure_ascii=False)
        print(f"\n✅ All results saved to {output_path}")
    except Exception as e:
        print(f"❌ Failed to write results to {output_path}: {e}")
        sys.exit(1)


def check_title(title: str, config_manager) -> str:
    """Check if a title is relevant using LLM"""
    topics = config_manager.get_topics()
    interests = config_manager.get_interests()
    llm_url = config_manager.get_llm_base_url()
    llm_api_key = config_manager.get_llm_api_key()
    model = config_manager.get_llm_model()
    max_tokens = config_manager.get_llm_max_tokens()
    temperature = config_manager.get_llm_temperature()
    
    prompt = build_title_prompt(title, topics, interests)
    response = query_llm(
        url=llm_url,
        api_key=llm_api_key,
        prompt=prompt,
        model=model,
        max_tokens=max_tokens,
        temperature=temperature
    )
    return response


def check_abstract(title: str, abstract: str, config_manager) -> str:
    """Check if an abstract is relevant using LLM"""
    topics = config_manager.get_topics()
    interests = config_manager.get_interests()
    llm_url = config_manager.get_llm_base_url()
    llm_api_key = config_manager.get_llm_api_key()
    model = config_manager.get_llm_model()
    max_tokens = config_manager.get_llm_max_tokens()
    temperature = config_manager.get_llm_temperature()
    
    prompt = build_abstract_prompt(title, abstract, topics, interests)
    response = query_llm(
        url=llm_url,
        api_key=llm_api_key,
        prompt=prompt,
        model=model,
        max_tokens=max_tokens,
        temperature=temperature
    )
    return response


def title_filter(input_json: str, output_json: str, config_manager):
    """Filter papers based on title relevance"""
    titles, documentpage = get_titles_from_dblp(input_json)
    confirmed_title = []
    tbd_titles = []
    # count = 10
    for index, title in enumerate(titles):
        # count -= 1
        # if count < 0:
        #     break
        print(f"\n📝 Checking title relevance for: {title}")
        decision = check_title(title, config_manager)
        print(f"  ➡️ LLM Decision: {decision}")
        if decision:
            if decision.lower() == "yes":
                confirmed_title.append((title, documentpage[index]))
            elif decision.lower() == "tbd":
                tbd_titles.append((title, documentpage[index]))
    
    results = {
        "confirmed_titles": confirmed_title,
        "tbd_titles": tbd_titles
    }
    
    try:
        with open(output_json, "w", encoding="utf-8") as out_f:
            json.dump(results, out_f, indent=2, ensure_ascii=False)
        print(f"\n✅ Filtered titles saved to {output_json}")
        print(f"  ✔️ Confirmed: {len(confirmed_title)} titles")
        print(f"  ❓ TBD: {len(tbd_titles)} titles")
    except Exception as e:
        print(f"❌ Failed to write filtered titles to {output_json}: {e}")
        sys.exit(1)


def abstract_filter(input_json: str, output_json: str, config_manager):
    """Filter papers based on abstract relevance"""
    try:
        with open(input_json, "r", encoding="utf-8") as f:
            papers = json.load(f)
    except Exception as e:
        print(f"❌ Read json file fail: {e}")
        sys.exit(1)

    confirmed_papers = []
    tbd_papers = []
    for paper in papers:
        abstract = paper.get("abstract", "")
        title = paper.get("title", "Unknown Title")
        print(f"\n📝 Checking abstract relevance for: {title}")
        decision = check_abstract(title, abstract, config_manager)
        print(f"  ➡️ LLM Decision: {decision}")
        # Separate papers marked as "yes" and "tbd"
        if decision:
            if decision.lower() == "yes":
                confirmed_papers.append(paper)
            elif decision.lower() == "tbd":
                tbd_papers.append(paper)
        # time.sleep(1)  # polite pause between queries

    results = {
        "confirmed_papers": confirmed_papers,
        "tbd_papers": tbd_papers
    }

    try:
        with open(output_json, "w", encoding="utf-8") as out_f:
            json.dump(results, out_f, indent=2, ensure_ascii=False)
        print(f"\n✅ Filtered abstracts saved to {output_json}")
        print(f"  ✔️ Confirmed: {len(confirmed_papers)} papers")
        print(f"  ❓ TBD: {len(tbd_papers)} papers")
    except Exception as e:
        print(f"❌ Failed to write filtered abstracts to {output_json}: {e}")
        sys.exit(1)


def PaperScreener(config_path: str = "./config.json"):
    """Main function to run the paper screening pipeline"""
    # Initialize configuration manager
    config_manager = get_config_manager(config_path)
    config = config_manager.get_config()
    
    print("🚀 Starting PaperScreener...")
    print(f"📋 Configuration loaded from: {config_path}")
    print(f"🏛️ Conferences: {config_manager.get_conferences()}")
    print(f"📅 Year(s): {config_manager.get_year()}")
    print(f"🔍 Topics: {config_manager.get_topics()}")
    
    # Step 1: Query DBLP for papers
    print("\n📚 Step 1: Querying DBLP for papers...")
    dblp_output = dblp(config)
    
    # Step 2: Filter papers by title
    print("\n🔍 Step 2: Filtering papers by title relevance...")
    # Use the same year format as in config for output filename
    year_for_filename = config_manager.get_year()
    if isinstance(year_for_filename, list):
        year_str = "_".join(map(str, sorted(year_for_filename)))
    else:
        year_str = str(year_for_filename)
    potential_titles_file = make_output_filename("", year_str, "title_filter")
    title_filter(dblp_output, potential_titles_file, config_manager)

    # Step 3: Search by Semantic Scholar or tavily for TBD titles
    with open(potential_titles_file, "r", encoding="utf-8") as f:
        data = json.load(f)
        tbd_entries = data.get("tbd_titles", [])
        if len(tbd_entries) == 0:
            print("😌 No titles to search from title filtering step.")
            return

    s2_api_key = config_manager.get_semantic_scholar_api_key()
    tavily_api_key = config_manager.get_tavily_api_key()
    
    if tavily_api_key:
        print(f"\n🔍 Step 3: Search with Tavily API for {len(tbd_entries)} TBD titles...")
        search_output_file = make_output_filename("", year_str, "crawled_abstracts")
        crawl_abstracts(tbd_entries, search_output_file, tavily_api_key)
    else:
        titles_to_search = [title for title, _ in tbd_entries]
        print(f"\n🔎 Step 3:  Fetching abstracts from Semantic Scholar for {len(titles_to_search)} TBD titles...")
        search_output_file = make_output_filename("", year_str, "semantic_scholar_search")
        search_from_semantic_scholar(titles_to_search, search_output_file, config_manager)
    
    # Step 4: Filter papers by abstract (if search results exist)
    if os.path.exists(search_output_file):
        print("\n📄 Step 4: Filtering papers by abstract relevance...")
        final_output_file = make_output_filename("", year_str, "final_filtered")
        abstract_filter(search_output_file, final_output_file, config_manager)
        print(f"\n🎉 Pipeline completed! Final results saved to: {final_output_file}")
    else:
        print("\n⚠️ No search results found, skipping abstract filtering.")


if __name__ == "__main__":
    config_path = "./config.json"
    PaperScreener(config_path)

