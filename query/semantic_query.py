
import requests
import time

def ss_search_papers(query, result_limit = 1, apikey = None):
    '''
        query: search string, paper title
        returns: list of paper dicts from Semantic Scholar API and total number of results
    '''
    if apikey is not None:
        rsp = requests.get('https://api.semanticscholar.org/graph/v1/paper/search',
                        headers={'X-API-KEY': apikey},
                        params={'query': query, 'limit': result_limit, 'fields': 'title,url,venue,year,abstract'})
    else:
        rsp = requests.get('https://api.semanticscholar.org/graph/v1/paper/search',
                        params={'query': query, 'limit': result_limit, 'fields': 'title,url,venue,year,abstract'})
    if rsp.status_code == 429:
        # Will cause deadloop?
        time.sleep(2)
        return ss_search_papers(query, result_limit, apikey)
    rsp.raise_for_status()
    results = rsp.json()
    total = results["total"]
    if not total:
        return {"reponse": "No Research Paper Found"}, 0
    data = results["data"]
    new_data = {
        "title": data[0]["title"],
        "url": data[0]["url"],
        "venue": data[0]["venue"],
        "year": data[0]["year"],
        "abstract": data[0]["abstract"]
    }
    # print(new_data["abstract"])
    return new_data, total
