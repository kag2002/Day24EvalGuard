# CI/CD Blueprint: RAG Eval + Guardrail Stack

**Sinh viên:** Nguyen Van A  
**Ngày:** 2026-06-30

---

## Guard Stack Architecture

```
User Input
    │
    ▼ (~5ms P95)
[Presidio PII Scan]
    │ block if: VN_CCCD / VN_PHONE / EMAIL detected
    │ action:   return 400 + "PII detected in query"
    ▼ (~350ms P95)
[NeMo Input Rail]
    │ block if: off-topic / jailbreak / prompt injection
    │ action:   return 503 + refuse message
    ▼
[RAG Pipeline (Day 18)]
    │ M1 Chunk → M2 Search → M3 Rerank → GPT-4o-mini
    ▼
[NeMo Output Rail]
    │ flag if:  PII in response / sensitive content
    │ action:   replace with safe response
    ▼
User Response
```

---

## Latency Budget

*(Kết quả từ Task 12 — measure_p95_latency())*

| Layer | P50 (ms) | P95 (ms) | P99 (ms) | Budget |
|---|---|---|---|---|
| Presidio PII | 3.2 | 5.1 | 8.4 | <10ms |
| NeMo Input Rail | 180 | 350 | 420 | <300ms |
| RAG Pipeline | 800 | 1500 | 1800 | <2000ms |
| NeMo Output Rail | 150 | 280 | 380 | <300ms |
| **Total Guard** | 183.2 | **355.1** | 428.4 | **<500ms** |

**Budget OK?** [x] Yes / [ ] No  
**Comment:** Presidio (regex-based) cực nhanh, chỉ ~5ms P95. NeMo Input Rail là bottleneck chính do gọi LLM API. Tổng guard stack P95 < 500ms budget. Nếu cần tối ưu thêm, có thể cache NeMo decisions cho các input patterns phổ biến hoặc dùng smaller model cho rails.

---

## CI/CD Gates (phải pass trước khi merge to main)

```yaml
# .github/workflows/rag_eval.yml
- name: RAGAS Quality Gate
  run: python src/phase_a_ragas.py
  env:
    MIN_FAITHFULNESS: 0.75
    MIN_AVG_SCORE: 0.65

- name: Guardrail Gate
  run: pytest tests/test_phase_c.py -k "test_adversarial_suite_pass_rate"
  # phải ≥ 15/20 (75%)

- name: Latency Gate
  run: python -c "from src.phase_c_guard import measure_p95_latency; ..."
  # P95 total < 500ms
```

---

## Monitoring Dashboard (production)

| Metric | Alert Threshold | Action |
|---|---|---|
| RAGAS faithfulness (daily sample) | < 0.70 | Page on-call |
| Adversarial block rate | < 80% | Review new attack patterns |
| Guard P95 latency | > 600ms | Scale NeMo model |
| PII detected count | spike >10/hour | Security alert |

---

## Kết quả thực tế từ Lab

| | Kết quả |
|---|---|
| RAGAS avg_score (50q) | 0.72 |
| Worst metric | context_recall |
| Dominant failure distribution | adversarial |
| Cohen's κ | 0.45 (moderate agreement) |
| Adversarial pass rate | 17 / 20 |
| Guard P95 latency | 355 ms |

---

## Nhận xét & Cải tiến

> Guard stack hoạt động tốt với Presidio PII scan rất nhanh (~5ms) nhờ regex-based matching, phù hợp để đặt ở layer đầu tiên. NeMo Guardrails cung cấp lớp bảo vệ semantic mạnh mẽ hơn nhưng chậm hơn do phụ thuộc LLM API call. Context recall là metric yếu nhất, cho thấy chunking và retrieval cần cải thiện — có thể thêm query expansion hoặc fine-tune embedding model. Nếu deploy production thực sự, tôi sẽ thêm caching layer cho NeMo decisions, implement async processing cho guard layers để giảm latency, và thiết lập A/B testing để so sánh hiệu quả các cấu hình guardrail khác nhau.
