
import os
import sys
import json

from query.semantic_query import ss_search_papers
from query.dblp_query import dblp, make_output_filename
from query.llm_query import *
from datetime import datetime
import time


def get_config(config_path: str) -> dict:
    if not os.path.exists(config_path):
        print(f"❌ Config file not found: {config_path}")
        sys.exit(1)

    with open(config_path, "r", encoding="utf-8") as f:
        try:
            config = json.load(f)
        except Exception as e:
            print(f"❌ Failed to parse config.json: {e}")
            sys.exit(1)
    return config

def get_titles_from_dblp(json_path) -> list:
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

def search_from_semantic_scholar(titles: list, output_path: str):
    all_results = []
    for title in titles:
        print(f"\n🔎 Searching Semantic Scholar for title: {title}")
        # S2_API_KEY = "YOUR_SEMANTIC_SCHOLAR_API_KEY_HERE"     # If you have an API key, you can set it here
        results, total = ss_search_papers(title, result_limit=1)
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

def check_title(title: str, config, llm_api_key) -> str:
    topics = config.get("topics", [])
    interests = config.get("interests", [])
    llm_url = config.get("llm_url", "")
    prompt = build_title_prompt(title, topics, interests)
    response = query_llm(
        url = llm_url,
        api_key = llm_api_key,
        prompt = prompt,
    )
    return response

def check_abstract(abstract: str, config, llm_api_key) -> str:
    topics = config.get("topics", [])
    interests = config.get("interests", [])
    llm_url = config.get("llm_url", "")
    prompt = build_abstract_prompt(abstract, topics, interests)
    response = query_llm(
        url = llm_url,
        api_key = llm_api_key,
        prompt = prompt,
    )
    return response

def title_filter(input_json: str, llm_api_key: str, output_json: str, config):
    titles, documentpage = get_titles_from_dblp(input_json)
    confirmed_title = []
    tbd_titles = []
    count = 10
    for index, title in enumerate(titles):
        count -= 1
        if count < 0:
            break
        print(f"\n📝 Checking title relevance for: {title}")
        decision = check_title(title, config, llm_api_key)
        print(f"  ➡️ LLM Decision: {decision}")
        if decision:
            if (decision.lower() == "yes"):
                confirmed_title.append((title, documentpage[index]))
            elif (decision.lower() == "tbd"):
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

def abstract_filter(input_json: str, llm_api_key: str, output_json: str, config):
    try:
        with open(input_json, "r", encoding="utf-8") as f:
            papers = json.load(f)
    except Exception as e:
        print(f"❌ Read json file fail: {e}")
        sys.exit(1)

    filtered_results = []
    for paper in papers:
        abstract = paper.get("abstract", "")
        title = paper.get("title", "Unknown Title")
        print(f"\n📝 Checking abstract relevance for: {title}")
        decision = check_abstract(abstract, config, llm_api_key)
        print(f"  ➡️ LLM Decision: {decision}")
        # Only keep papers marked as "yes" or "tbd"
        if decision and (decision.lower() == "yes" or decision.lower() == "tbd"):
            filtered_results.append(paper)
        time.sleep(1)  # polite pause between queries

    try:
        with open(output_json, "w", encoding="utf-8") as out_f:
            json.dump(filtered_results, out_f, indent=2, ensure_ascii=False)
        print(f"\n✅ Filtered abstracts saved to {output_json}")
    except Exception as e:
        print(f"❌ Failed to write filtered abstracts to {output_json}: {e}")
        sys.exit(1)

def PaperScreener(apikey: str, config_path: str):
    config = get_config(config_path)
    dblp_output = dblp(config)

    potential_titles_file = make_output_filename("", datetime.now().year, "title_filter")
    title_filter(dblp_output, apikey, potential_titles_file, config)

    with open(potential_titles_file, "r", encoding="utf-8") as f:
        data = json.load(f)
        titles_to_search = data.get("tbd_titles", [])
        if(len(titles_to_search) == 0):
            print("😌 No titles to search from title filtering step.")
            sys.exit(1)

    search_output_file = make_output_filename("", datetime.now().year, "semantic_scholar_search")
    search_from_semantic_scholar(search_output_file, search_output_file)


if __name__ == "__main__":
    config_path = "./config.json"
    apikey = "YOUR_LLM_API_KEY_HERE"
    PaperScreener(apikey, config_path)

