#!/usr/bin/env python3

import requests
import json
import sys
import os
import time
import random
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

DBLP_SPARQL_ENDPOINT = "https://sparql.dblp.org/sparql"

def parse_retry_after(header_value):
    """
    Parse Retry-After header which can be either integer seconds or an HTTP-date.
    Returns number of seconds to wait (int). If parsing fails, returns default 30.
    """
    if not header_value:
        return 30
    header_value = header_value.strip()
    # If it's numeric seconds
    if header_value.isdigit():
        try:
            return int(header_value)
        except ValueError:
            return 30
    # Otherwise try parse HTTP-date
    try:
        dt = parsedate_to_datetime(header_value)
        # convert to UTC
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        delta = (dt - now).total_seconds()
        return int(delta) if delta > 0 else 0
    except Exception:
        return 30

def safe_post_sparql(sparql, max_retries=6):
    """
    POST the SPARQL query with proper headers; handle 429 Retry-After and network errors.
    Returns response object on success, or None on permanent failure.
    """
    headers = {
        "Accept": "application/sparql-results+json",
        "Content-type": "application/sparql-query"
    }

    backoff_base = 4  # seconds

    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.post(DBLP_SPARQL_ENDPOINT, data=sparql.encode('utf-8'), headers=headers, timeout=60)
            # Handle 429
            if resp.status_code == 429:
                retry_after = parse_retry_after(resp.headers.get("Retry-After"))
                wait = max(1, retry_after) + 1  # small safety margin
                print(f"⚠️  429 Too Many Requests — server asks to wait {retry_after}s. Sleeping {wait}s (attempt {attempt}/{max_retries})...")
                time.sleep(wait)
                continue
            # Other non-success
            resp.raise_for_status()
            return resp
        except requests.exceptions.RequestException as e:
            # exponential backoff with jitter
            if attempt == max_retries:
                print(f"❌ Request failed after {attempt} attempts: {e}")
                return None
            sleep_for = backoff_base * (2 ** (attempt - 1))
            # add jitter
            sleep_for = sleep_for + random.uniform(0.5, 2.0)
            print(f"⚠️ Request error ({e}); retrying in {sleep_for:.1f}s (attempt {attempt}/{max_retries})...")
            time.sleep(sleep_for)
    return None

def build_sparql_for_conf_year(conf_short_name, year):
    """
    Build SPARQL query using the pattern you provided (POST curl example).
    Note: the query requires documentPage to exist (no OPTIONAL).
    Filter out proceedings/collections by ensuring the paper has an author,
    but don't select the author to avoid duplicate rows.
    """
    conf_uri = f"https://dblp.org/streams/conf/{conf_short_name}"
    sparql = f"""   PREFIX dblp: <https://dblp.org/rdf/schema#>
                    PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
                    PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
                    SELECT DISTINCT ?paper ?title ?documentpage ?year WHERE {{
                    ?paper dblp:publishedInStream <{conf_uri}> .
                    ?paper dblp:yearOfPublication ?year .
                    FILTER(?year = "{year}"^^xsd:gYear)
                    ?paper dblp:title ?title.
                    ?paper dblp:documentPage ?documentpage .
                    ?paper dblp:authoredBy ?author .
                    FILTER NOT EXISTS {{ ?paper rdf:type dblp:Editorship }}
                    }}
            """
    # Note: We use ?author in the WHERE clause to ensure papers have authors,
    # but don't include it in SELECT to avoid getting one row per author.
    # Sadly, USENIX conferences don't have DOIs in DBLP.
                    # ?paper dblp:doi ?doi .
    return sparql

def query_dblp(conferences, year=None, per_query_pause=(1.5, 3.5)):
    """
    Query DBLP for each conference in `conferences` for `year`.
    Returns list of dicts (one dict per paper) with fields extracted from bindings.
    """
    if year is None:
        year = datetime.now().year

    all_papers = []

    for conf in conferences:
        conf_low = conf.strip()
        if not conf_low:
            continue
        print(f"\n🔎 Querying conference '{conf_low}' for year {year} ...")
        sparql = build_sparql_for_conf_year(conf_low, year)

        resp = safe_post_sparql(sparql)
        if resp is None:
            print(f"❌ Failed to get results for {conf_low}. Skipping.")
            continue

        try:
            data = resp.json()
        except ValueError:
            print("❌ Failed to parse JSON response. Skipping this conference.")
            continue

        bindings = data.get("results", {}).get("bindings", [])
        print(f"  → {len(bindings)} results returned by DBLP for {conf_low}.")
        if(len(bindings) == 0):
            continue

        # Use a dict to deduplicate by paper URI (keep first occurrence)
        papers_dict = {}
        filtered_count = 0
        
        for b in bindings:
            # take all variables present in the binding and store their .value
            paper = {}
            for var, entry in b.items():
                # entry might be {"type": "...", "value": "..."}
                paper[var] = entry.get("value")
            
            # Filter out proceedings/conference entries by checking title
            title = paper.get("title", "")
            if title.lower().startswith("proceedings of") or \
               "conference proceedings" in title.lower() or \
               title.lower().startswith("companion proceedings"):
                filtered_count += 1
                continue
            
            # Deduplicate by paper URI (some papers have multiple documentpage entries)
            paper_uri = paper.get("paper", "")
            if paper_uri and paper_uri not in papers_dict:
                papers_dict[paper_uri] = paper
        
        # Add deduplicated papers to results
        all_papers.extend(papers_dict.values())
        
        duplicate_count = len(bindings) - filtered_count - len(papers_dict)
        if filtered_count > 0:
            print(f"  ⚠️  Filtered out {filtered_count} proceedings/conference entries.")
        if duplicate_count > 0:
            print(f"  ⚠️  Removed {duplicate_count} duplicate entries (same paper, different documentpage).")
        print(f"  ✓ Added {len(papers_dict)} unique papers from {conf_low}.")

        # polite pause between queries
        pause = random.uniform(per_query_pause[0], per_query_pause[1])
        print(f"⏸ Waiting {pause:.2f}s before next conference query...")
        time.sleep(pause)

    return all_papers

def make_output_filename(conferences, year, step: str) -> str:
    safe_confs = [c.replace(" ", "").lower() for c in conferences if c]
    conf_part = "_".join(safe_confs) if safe_confs else "confs"
    filename = f"./output/{step}_{conf_part}_{year}.json"
    if not os.path.exists("./output/"):
        os.makedirs("./output/")
    return filename


def dblp_config(config):
    conferences = config.get("conferences", [])
    if not isinstance(conferences, list) or not conferences:
        print("❌ 'conferences' must be a non-empty list in config.json.")
        sys.exit(1)

    year = config.get("year")
    if year is None:
        year = datetime.now().year
    elif isinstance(year, list):
        # For multiple years, we'll process them all
        years = []
        for y in year:
            try:
                years.append(int(y))
            except Exception:
                print(f"❌ Each year in the list must be an integer, got: {y}")
                sys.exit(1)
        year = years
    else:
        try:
            year = int(year)
        except Exception:
            print("❌ 'year' in config.json must be an integer (e.g., 2024) or list of integers if present.")
            sys.exit(1)
    
    # Generate appropriate filename based on year type
    if isinstance(year, list):
        year_str = "_".join(map(str, sorted(year)))
    else:
        year_str = str(year)
    
    output_file = make_output_filename(conferences, year_str, "dblp")
    print(f"➡️ Output will be saved to: {output_file}")
    return output_file, conferences, year


def dblp(config)-> str:
    output, conferences, year = dblp_config(config)
    
    # Handle multiple years
    if isinstance(year, list):
        all_papers = []
        for y in year:
            print(f"\n🗓️ Processing year: {y}")
            papers = query_dblp(conferences, year=y)
            all_papers.extend(papers)
        papers = all_papers
    else:
        papers = query_dblp(conferences, year=year)
    
    if(len(papers) == 0):
        print("❌ No papers found; not writing output file.")
        sys.exit(1)

    with open(output, "w", encoding="utf-8") as out_f:
        json.dump(papers, out_f, indent=2, ensure_ascii=False)

    print(f"\n✅ Saved {len(papers)} paper records to '{output}'")

    return output
