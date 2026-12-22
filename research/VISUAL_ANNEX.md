# NutriTrack — 1-Page Visual Annex (Anexa 2 Companion)

> **Exported Deliverable:** [`research/MoldSEF_Visual_Annex.pdf`](MoldSEF_Visual_Annex.pdf) (1 Page, A4, `< 1 MB`).

---

## 1. Accuracy & Cost Comparison Across 4 Planners ($N = 120$)

![NutriTrack Empirical Benchmark Chart](benchmark_chart.svg)

---

## 2. Beam-Width Ablation ($K \in \{2, 4, 8, 16\}$) & Latency vs. Budget Tier

![NutriTrack Beam Ablation & Latency Chart](latency_ablation_chart.svg)

---

## 3. Summary Quantitative Table (Windows 10 AMD64, 4 CPU Cores, Python 3.12.10)

| Budget Tier / Configuration | Cheapest Greedy | Nutrient Greedy | Single-Store Beam-DP ($K=8$) | Multi-Store Beam-DP ($K=8$) |
| :--- | :---: | :---: | :---: | :---: |
| **Low Budget (`45–75 MDL`)** | 41.81% | 8.23% | **0.84%** (`118.6 ms` at K=8) | 0.86% |
| **Medium Budget (`76–115 MDL`)** | 43.74% | 6.15% | **0.69%** (`185.8 ms` at K=8) | **0.65%** |
| **High Budget (`116–160 MDL`)** | 44.05% | 4.76% | **0.79%** (`260.7 ms` at K=8) | 0.80% |
| **Overall Mean ± SD (`N=120`)** | 43.20% ± 6.21% | 6.38% ± 2.44% | **0.77% ± 0.32%** | **0.77% ± 0.41%** |
| **Mean Transit Cost (`6 MDL/hop`)** | 0.00 MDL | +6.00 MDL (100% multi) | **0.00 MDL (0% multi)** | +5.40 MDL (90% multi) |
