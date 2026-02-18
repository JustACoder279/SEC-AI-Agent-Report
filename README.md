# SEC-Grounded Equity Research Agent

An open-source AI system that generates structured equity research reports grounded in official SEC filings (10-K and 10-Q). The application uses retrieval-augmented generation (RAG) to ensure outputs are based strictly on primary source documents.

All processing is done locally using a small language model via Ollama. No paid APIs are required.

---

## What It Does

1. Downloads a company’s latest SEC filing
2. Splits the document into searchable sections
3. Stores sections in a local vector database
4. Retrieves relevant evidence for a given question
5. Generates a cited analysis using a local language model
6. Optionally audits whether claims are supported by evidence

---

## Tech Stack

* Python
* Streamlit
* Ollama (phi3:mini)
* Sentence Transformers
* ChromaDB
* SEC EDGAR public filings

---

## How to Run

1. Install Ollama and pull a model:

```
ollama pull phi3:mini
```

2. Create and activate a virtual environment:

```
python -m venv .venv
.venv\Scripts\activate
```

3. Install dependencies:

```
pip install streamlit requests beautifulsoup4 lxml pandas chromadb sentence-transformers
```

4. Run the app:

```
streamlit run app.py
```

---

## Purpose

This project demonstrates how to build a citation-constrained, SEC-grounded research system using open-source tools and local models.

It is intended for research and educational purposes only and does not constitute investment advice.
