# 3. TF-IDF & Text Representation

> **Honest Code-Mentor Check:** **TF-IDF is not used anywhere in this codebase.**
> Neither `scikit-learn` (`TfidfVectorizer`) nor any custom TF-IDF code appears in `pyproject.toml`, `uv.lock`, or `src/`. Every setting you asked about (`tokenizer`, `ngram_range`, `max_features`, `sublinear_tf`, `stop_words`, and output matrix shape) is **not applicable / absent** from this project.

Below is (1) what your code **actually** does with text, and (2) a short mentor explanation of TF-IDF using **3 real sentences from your project** so you understand the concept if an interviewer compares your LLM pipeline to classic NLP.

---

## 1. How TravelBrain Actually Represents & Searches Text

Instead of TF-IDF vectors:

1. **LLM Subword Tokenization (Hosted on Groq):**
   - `src/clients/llm.py:12-13` creates `ChatGroq(model=model, api_key=api_key)` using `GROQ_MODEL = "openai/gpt-oss-20b"` (`src/config/settings.py:48`).
   - Your code sends raw strings (`SystemMessage`, `HumanMessage`, and formatted prompts from `src/agents/prompts.py`) over HTTPS to Groq. Tokenization happens on Groq's servers, not in your Python code.
2. **External Web Search (Tavily MCP):**
   - `src/agents/hotel_agent.py:12-14` formats `"Best hotels for {user_query}"` and sends it to `tavily_mcp_search` (`src/mcp_servers/remote.py:35-40`). Tavily handles search indexing and ranking remotely.
3. **Deterministic Cache Fingerprinting (SHA-256):**
   - `src/clients/cache.py:135-146` (`build_key`) serializes function arguments to JSON and hashes them with `hashlib.sha256` for exact-match Redis caching. This is exact string matching, not similarity search.

### TF-IDF Settings in This Project
- **Tokenizer:** Not present in code (`unsure` / handled server-side by Groq's LLM tokenizer, not TF-IDF).
- **n-gram range:** Not present in code.
- **max_features:** Not present in code (the closest budget limit is character truncation `AIRPORT_DATA_CHAR_LIMIT = 3000` and `AIRLINE_DATA_CHAR_LIMIT = 3000` in `src/config/settings.py:55-56`).
- **sublinear_tf:** Not present in code.
- **stop_words:** Not present in code.
- **Output matrix (rows, columns, sparsity):** Not present in code.

---

## 2. Concept Refresher: TF × IDF (Using 3 Real Sentences from Your Repo)

If you are asked *"Why didn't you use TF-IDF, and how does it work?"*, here is the formula and a tiny worked example using 3 real example queries from your `README.md` (`README.md:121, 123`) and `src/graph/runner.py:44-47`:

- **D1 (`README.md:121`):** `"Plan a 10 day Europe trip from India in April, mid-range budget"`
- **D2 (`README.md:123`):** `"I want a relaxed 5 day trip to Rome and Florence in September for two people"`
- **D3 (`src/graph/runner.py:45`):** `"I want to plan a trip to Paris in July."`

### Formula
For a term $t$ in document $d$ across a corpus of $N$ documents:

$$\text{TF}(t, d) = \frac{\text{count of } t \text{ in } d}{\text{total terms in } d}$$

$$\text{IDF}(t) = \ln\left(\frac{1 + N}{1 + \text{df}(t)}\right) + 1 \quad \text{(scikit-learn smoothed IDF)}$$

$$\text{TF-IDF}(t, d) = \text{TF}(t, d) \times \text{IDF}(t)$$

*(With `sublinear_tf=True`, raw term count $c$ is replaced by $1 + \ln(c)$ so repeated words don't dominate.)*

### Worked Example (`N = 3`)
Look at two words: **`trip`** (appears in all 3 docs: $\text{df} = 3$) vs. **`paris`** (appears only in D3: $\text{df} = 1$):

1. **Common word `"trip"`** ($\text{df} = 3$):
   $$\text{IDF}(\text{"trip"}) = \ln\left(\frac{1 + 3}{1 + 3}\right) + 1 = \ln(1) + 1 = 1.0$$
   In **D3** (9 words, `"trip"` appears 1 time): $\text{TF} = 1/9 \approx 0.111$, so $\text{TF-IDF} \approx 0.111 \times 1.0 = 0.111$.
2. **Specific word `"paris"`** ($\text{df} = 1$):
   $$\text{IDF}(\text{"paris"}) = \ln\left(\frac{1 + 3}{1 + 1}\right) + 1 = \ln(2) + 1 \approx 1.693$$
   In **D3**: $\text{TF} = 1/9 \approx 0.111$, so $\text{TF-IDF} \approx 0.111 \times 1.693 \approx 0.188$.

`"paris"` gets a higher weight than `"trip"` because it distinguishes D3 from D1 and D2.

### Word vs. Character TF-IDF & Matrix Shape
- **Word TF-IDF:** Splits text into words (or word n-grams like `"day trip"`). Good for topic matching, weak on typos (`"Florense"`).
- **Character TF-IDF:** Splits text into character chunks (e.g., 3–5 chars like `"par"`, `"ari"`, `"ris"`). Tolerates typos and morphological variations, at the cost of more columns.
- **Matrix Shape:** A TF-IDF matrix has shape `(num_documents, vocabulary_size)` — e.g., `(3, ~25)` for those 3 sentences. Most entries are `0` because each short sentence only uses a few words from the total vocabulary, making the matrix **sparse** (usually stored as a `scipy.sparse.csr_matrix` rather than a dense array).
