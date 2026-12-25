# CiteRAG evaluation

**FAKE/MIXED PROVIDERS: MECHANICS ONLY — RETRIEVAL ONLY; no LLM calls or answer metrics**

| Mode | Strategy | Chunk words | k | Questions | Errors | Recall@k | MRR@k | Citation validity | Refusal accuracy | p50 ms | p95 ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| retrieval | keyword | 400 | 5 | 30 | 0 | 0.0600 | 0.0800 | N/A | N/A | 3.5004 | 5.2377 |

Retrieval-only run: latency covers retrieval and bookkeeping only. Citations, refusals, and answer quality were not evaluated. N/A does not mean a perfect score or a failure.


Answerable: 25; unanswerable: 5; correct refusals: 0.
Raw citation counts before refusal filtering/deduplication: 0 valid / 0 proposed. Zero denominators are N/A.

Recall and MRR are macro averages over answerable questions. k counts chunks; recall deduplicates pages, while MRR uses the first matching chunk rank. Retrieval failures score zero; generation failures retain retrieval measurements. Errors are never counted as correct refusals. End-to-end latency includes retrieval, generation, validation, and retries for every attempted question, including failures. Intentional pauses between questions are excluded from latency.

No LLM judge is used. Citation validity measures quote provenance, not answer entailment. Faithfulness is not measured. A fixed seed controls question order; live providers, network conditions, database caches, and latencies are not bit-for-bit reproducible. Fake/mixed provider results are mechanics checks, not semantic-quality evidence.

## Reproduction metadata

```json
{
  "options": {
    "strategy": "keyword",
    "k": 5,
    "seed": 42,
    "question_delay_seconds": 0.0,
    "retrieval_only": true
  },
  "created_at": "2026-12-25T08:06:38.226715+00:00",
  "git_commit": "d85187677419a4d7239939159242aaa9e129cb23",
  "working_tree_dirty": false,
  "python_version": "3.12.3",
  "scripted_response_sha256": "c547dc157222dbf03a5e0f87bdd8642b35d7a29ed965586328d2076769d56ef1",
  "golden_sha256": "b1307136fd933bf5b2cf36a1208304e1dfc06dc69f8c939a4a73b95e78224c56",
  "system_prompt_sha256": "ffc7155da6a849fa265d697f4cb084cb598794b5d3de7c27f4bf93adc0d0b4fe",
  "index_profile": "8952c9e3a0116cc9bf07a5c0cd3915b179300af2eb0851671fd29ebb79a1c004",
  "embedding_model": "fake/hash-word-count-v1",
  "mechanics_only": true,
  "settings": {
    "enable_real_providers": false,
    "embedding_provider": "fake",
    "gemini_embedding_model": "gemini-embedding-2",
    "openai_embedding_model": "text-embedding-3-small",
    "llm_provider": "fake",
    "gemini_chat_model": "gemini-3.5-flash-lite",
    "openai_chat_model": "",
    "answer_min_vector_score": 0.35,
    "answer_min_keyword_score": 0.05,
    "answer_context_characters": 24000,
    "answer_max_characters": 12000,
    "answer_max_citations": 8,
    "answer_max_quote_characters": 2000,
    "model_max_output_characters": 50000,
    "chat_max_completion_tokens": 4096,
    "chunk_size_words": 400,
    "chunk_overlap_words": 80,
    "provider_timeout_seconds": 30.0,
    "provider_max_attempts": 3,
    "provider_backoff_seconds": 1.0,
    "provider_max_backoff_seconds": 8.0,
    "gemini_chat_requests_per_minute": 12,
    "gemini_embedding_inputs_per_minute": 90,
    "max_query_characters": 2000,
    "hybrid_candidate_k": 20,
    "rrf_constant": 60
  },
  "corpus": [
    {
      "doc_id": "6e73620ab6b64e90ef2c04bf0e0d6246185a2f4b1b13cab0df494496cff89b6a",
      "title": "NIST Generative AI Risk Management Profile",
      "pdf_pages": 64,
      "indexed_pages": [
        1,
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        9,
        10,
        11,
        12,
        13,
        14,
        15,
        16,
        17,
        18,
        19,
        20,
        21,
        22,
        23,
        24,
        25,
        26,
        27,
        28,
        29,
        30,
        31,
        32,
        33,
        34,
        35,
        36,
        37,
        38,
        39,
        40,
        41,
        42,
        43,
        44,
        45,
        46,
        47,
        48,
        49,
        50,
        51,
        52,
        53,
        54,
        55,
        56,
        57,
        58,
        59,
        60,
        61,
        62,
        63,
        64
      ]
    },
    {
      "doc_id": "7576edb531d9848825814ee88e28b1795d3a84b435b4b797d3670eafdc4a89f1",
      "title": "NIST AI Risk Management Framework 1.0",
      "pdf_pages": 48,
      "indexed_pages": [
        1,
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        9,
        10,
        11,
        12,
        13,
        14,
        15,
        16,
        17,
        18,
        19,
        20,
        21,
        22,
        23,
        24,
        25,
        26,
        27,
        28,
        29,
        30,
        31,
        32,
        33,
        34,
        35,
        36,
        37,
        38,
        39,
        40,
        41,
        42,
        43,
        44,
        45,
        46,
        47,
        48
      ]
    }
  ],
  "faithfulness": "not measured; no LLM judge"
}
```
