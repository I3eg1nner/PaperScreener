# 🧠 PaperScreener

**PaperScreener** is a lightweight Python tool that automatically collects academic papers from DBLP and filters them based on research interests using a LLM.
It helps researchers quickly find relevant papers from top conferences.

---

## 🚀 Features

* 📚 **Automatic paper collection** — Fetch papers from specific conferences and years via DBLP’s SPARQL endpoint.
* 🤖 **LLM-based topic filtering** — Automatically determine whether a paper title or abstract matches your research interests.
* 🔍 **Two-stage filtering pipeline** —

  1. Check relevance based on the *title*.
  2. If uncertain, fetch the *abstract* from Semantic Scholar and check again.
* 💾 **Structured output** — Results are stored in a JSON file with clearly separated categories for confirmed and uncertain papers.

---

## ⚙️ Configuration

Before running, create a `config.json` file in the same directory:

```json
{
    "conferences": ["icse", "ccs", "uss"],
    "year": 2024,
    "topics": ["software Security", "Hardware Security"],
    "interests": ["Hardware Security", "System Security"],
    "llm_url": "YOUR_LLM_ENDPOINT_HERE",
    "interval": "monthly"
}
```

### Notes:

* `conferences` accepts multiple conference names (e.g., `"ccs"`, `"micro"`, `"uss (USENIX Security Symposium)"`).
* `year` can be set to any year (default: current year).
* `llm_url` should be your personal API URL for ChatGPT or any OpenAI-compatible LLM (e.g., DeepSeek).

---

## ▶️ Usage

Simply run the script:

```bash
python PaperScreener.py
```

The tool will:

1. Fetch all papers from DBLP for the specified conferences and year.
2. Use the LLM to determine whether each paper title is relevant to your research topics/interests.
3. If the model returns an uncertain result (`tbd`), the script fetches the abstract from [Semantic Scholar](https://www.semanticscholar.org/) for a deeper analysis.
4. Finally, results are saved as a JSON file.

---

## 🧠 Example Workflow

1. Configure your `config.json`.
2. Run `python PaperScreener.py` before configure `apikey`.
3. Review the generated `json` for relevant papers.

---

## 💡 Future Improvements

* Extend to USENIX.
* Monthly check.

