# Lab Exercise 8 - Offline Generative AI System using Transformer Models

**Course:** Applied Machine Intelligence  
**Name:** rkaran  **Class:** MCA B  **Reg. No.:** 2547241  
**Notebook:** `ML_2547241_Lab8.ipynb`  **Knowledge base:** `knowledge_base.json` / `knowledge_base.txt`

> **How to finish this report:** run the notebook once (Colab, `Runtime -> Run all`). Every `[FILL ...]` marker below refers to a table/plot/answer printed by the notebook - copy the number or paste the screenshot. The "expected behaviour" text is the typical outcome; keep it only where your run agrees, and edit it where it does not.

---

## 1. Objective and set-up
An offline Generative AI pipeline was built with Hugging Face Transformers. Four local models were used, and no cloud LLM API:

| Task | Model | Params |
|---|---|---|
| Text generation | `gpt2` | ~124 M |
| Sentiment analysis | `distilbert-base-uncased-finetuned-sst-2-english` | ~67 M |
| Instruction-tuned chat / RAG generator | `Qwen/Qwen2.5-0.5B-Instruct` | ~0.5 B |
| Sentence embeddings | `sentence-transformers/all-MiniLM-L6-v2` | ~22 M (384-dim) |

Libraries: transformers, sentence-transformers, PyTorch, accelerate. Device used: `[FILL cpu / GPU name]`. All four models loaded successfully (screenshot: model-loading table, Section 1).

## 2. Observations

### 2.1 GPT-2 text generation and temperature (Section 2)
Prompt: `[FILL prompt]`. Screenshot: samples for greedy, T = 0.2 / 0.7 / 1.0 / 1.5 and the distinct-1 / overlap plots.

| Setting | avg distinct-1 | cross-sample overlap | Qualitative observation |
|---|---|---|---|
| greedy | `[FILL]` | n/a | `[FILL e.g. repeats phrases]` |
| T = 0.2 | `[FILL]` | `[FILL]` | `[FILL]` |
| T = 0.7 | `[FILL]` | `[FILL]` | `[FILL]` |
| T = 1.0 | `[FILL]` | `[FILL]` | `[FILL]` |
| T = 1.5 | `[FILL]` | `[FILL]` | `[FILL]` |

*Expected:* low T -> repetitive, near-identical samples; moderate T -> fluent and varied; high T -> diverse but incoherent text.

### 2.2 Sentiment analysis (Section 3)
`[FILL x/10]` of the demo sentences were classified as intended. Screenshot: prediction + confidence table and bar chart.
*Expected:* clear positive/negative reviews get confidence > 95 %; sarcasm, the neutral sentence ("The package arrived on Tuesday.") and the mixed review are the weak spots because the SST-2 model has only two classes. Note which sentences surprised you: `[FILL]`.

### 2.3 Instruction-tuned LLM (Section 4)
Screenshot: multi-turn chat (the follow-up "How can I reduce it?" is answered using the previous turn) and the temperature comparison table.
*Expected:* T = 0 is deterministic and concise; T = 0.3-0.7 gives natural variation; T = 1.2 is wordier and drifts or makes more errors. Observed: `[FILL]`.

### 2.4 Semantic retrieval (Section 5)
Knowledge base: 15 documents (12 factual NLP notes + 3 about a fictional "Nimbus AI Lab"), 384-dimensional embeddings, cosine similarity.

| Method | Top-1 accuracy | Top-3 accuracy |
|---|---|---|
| Semantic (MiniLM) | `[FILL]` | `[FILL]` |
| TF-IDF keyword baseline | `[FILL]` | `[FILL]` |

Screenshot: Top-k results for the sample queries, evaluation table, similarity heat-map. Questions that were retrieved wrongly and why: `[FILL]`.

### 2.5 Mini-RAG (Section 6)
| | Without retrieval | With retrieval |
|---|---|---|
| Correct answers (of the answerable questions) | `[FILL]` | `[FILL]` |

Out-of-knowledge-base question ("Who won the 2018 FIFA World Cup?") with RAG: `[FILL: abstained / answered anyway]`.
Screenshot: side-by-side answers and the bar chart. Example of a hallucination without retrieval: `[FILL]`.

### 2.6 Menu-driven application (Section 7)
All five menu options work (text generation, sentiment, retrieval, RAG QA, exit) including the invalid-choice handler. Screenshot: scripted demo run.

### 2.7 Speed (from the performance log, Section 8.1)
GPT-2: `[FILL] tokens/s`; Qwen2.5-0.5B-Instruct: `[FILL] tokens/s` on `[FILL device]`.

---

## 3. Inference and Discussion
*(Typical conclusions - adjust to match your results.)*

**GPT-2 vs. instruction-tuned LLM.** GPT-2 only continues text; given a question it often produces more text of the same kind. Qwen2.5-0.5B-Instruct has been fine-tuned on instruction/response pairs and uses a chat template, so it answers, follows constraints ("three sentences") and remembers the conversation. Alignment matters more than raw size or raw language-modelling quality.

**Effect of temperature.** Temperature divides the logits before the softmax. Low values sharpen the distribution (deterministic, repetitive); high values flatten it (diverse but incoherent). A value of about 0.7-1.0 balances fluency and variety, and factual Q&A should use low temperatures.

**Semantic retrieval.** Dense sentence embeddings match meaning rather than words, so paraphrased queries still find the right document, whereas keyword methods depend on shared vocabulary. Errors arise between topically close documents, so retrieving Top-3 is safer than Top-1.

**Quality improvement through RAG.** The small model cannot know private or new facts (the fictional lab); with retrieval the facts are supplied in the prompt, answers become correct and traceable to a document, and the "answer only from the context" instruction reduces hallucination. RAG quality is bounded by retrieval quality - wrong passages produce confidently wrong answers.

**Limitations of offline LLM systems.** (1) Smaller models are weaker in reasoning and factual accuracy. (2) Memory and compute limit model size; CPU generation is slow. (3) Knowledge is frozen at the training cut-off. (4) Hallucination without grounding. (5) Limited context window; no tools or web access. (6) The user must download, update and secure the models. (7) Component limits, e.g. the sentiment model is binary only. **Benefits:** privacy, no internet, no per-token cost, reproducibility.

**Additional self-learning.** TF-IDF baseline and heat-map for retrieval evaluation, diversity metrics for temperature, automated correctness/abstention checks for RAG, and tokens-per-second logging.
