
import requests
import sys

def query_llm(
        url: str,
        api_key: str,
        prompt: str,
        model: str = "Qwen/Qwen3-30B-A3B-Instruct-2507",
        max_tokens: int = 0x64,
        temperature: float = 0.7,
        additional_headers: dict = None
    ):
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    if additional_headers:
        headers.update(additional_headers)

    payload = {
        "model": model,
        "messages": [
                {
                    "role": "user", 
                    "content": prompt
                }
            ],
        "max_tokens": max_tokens,
        "temperature": temperature
    }

    try:
        response = requests.post(url, headers=headers, json = payload, timeout=60)
        response.raise_for_status()
        result = response.json()
        content = result["choices"][0]["message"]["content"]
        return content
    except requests.exceptions.RequestException as e:
        print(f"❌ Request failed: {e}")
        sys.exit(1)
        return None


def build_title_prompt(title: str, topic: list, interests: list = None) -> str:
    prompt = f"""
        You are an expert in computer science paper review. 
        Given the title of a research paper and the following fields:
        Topics: {topic}
        Interests: {interests}
        
        Assess relevance to Topics first; if relevant, then assess relevance to Interests.
        Rules:
        1. Only output one of the following three answers: 
        - "yes" if it is clearly relevant, 
        - "not" if it is clearly not relevant, 
        - "TBD" if it is ambiguous or cannot determine relevance from the title alone.
        2. Do NOT provide any explanation, reasoning, or additional text.
        3. Output only the single answer.

        Paper Title: "{title}"
    """
    return prompt

def build_abstract_prompt(title, abstract, topics, interests):
    prompt = f"""
        You are an expert in computer science paper review.
        Given the abstract of a research paper and the following fields:
        Topics: {topics}
        Interests: {interests}

        Assess relevance to Topics first; if relevant, then assess relevance to Interests.
        Rules:
        1. Only output one of the following three answers:
        - "yes" if it is clearly relevant,
        - "not" if it is clearly not relevant,
        - "TBD" if it is ambiguous or cannot determine relevance from the abstract alone.
        2. Do NOT provide any explanation, reasoning, or additional text.
        3. Output only the single answer.

        Paper Title: "{title}"
        Paper Abstract:
            "{abstract}"
    """
    return prompt

