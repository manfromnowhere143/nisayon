# Every start counts

N128 · [Decision](README.md) · [Protocol](PLAN.md) · [Machine record](evidence/assessment.json) · [Reproduction](REPRODUCE.md)

Pairs share a reset and challenge. The reference appears first. Trial numbers give execution order. Wins and losses describe the candidate. A tie at zero can include two stops. Matched means the histories agree through the assigned observation and already applied input. Reached requires both exposures.

| Phase | Condition | Block | Trials | Matched | Reached | Task | Task with coverage |
|---|---|---:|---|---|---|---|---|
| observer | ordinary | 7 | 0 → 1 | Yes | Yes | Tie | Tie |
| observer | ordinary | 2 | 3 → 2 | Yes | Yes | Tie | Tie |
| observer | worker | 5 | 4 → 5 | No | No | Tie | Tie |
| observer | worker | 7 | 7 → 6 | Yes | Yes | Win | Win |
| wait | ordinary | 7 | 9 → 8 | Yes | Yes | Tie | Tie |
| wait | ordinary | 2 | 10 → 11 | Yes | Yes | Tie | Tie |
| wait | worker | 5 | 13 → 12 | Yes | Yes | Loss | Loss |
| wait | worker | 7 | 14 → 15 | Yes | Yes | Tie | Tie |
| wait | wait | 7 | 17 → 16 | No | Yes | Tie | Tie |
| wait | before | 2 | 18 → 19 | Yes | Yes | Tie | Tie |
| wait | after | 5 | 21 → 20 | Yes | Yes | Tie | Tie |
| wait | driver | 2 | 22 → 23 | Yes | Yes | Tie | Tie |
| wait | relay | 2 | 25 → 24 | Yes | Yes | Tie | Tie |
| wait | source | 2 | 26 → 27 | Yes | Yes | Tie | Tie |
| source | budget | 2 | 28 → 29 | Yes | Yes | Tie | Tie |
| source | budget | 7 | 31 → 30 | No | Yes | Tie | Tie |
| light | ordinary | 7 | 33 → 32 | Yes | Yes | Tie | Tie |
| light | ordinary | 2 | 34 → 35 | Yes | Yes | Tie | Tie |
| light | worker | 5 | 37 → 36 | Yes | Yes | Tie | Tie |
| light | worker | 7 | 38 → 39 | Yes | Yes | Tie | Tie |

## Service histories

Trial and job numbers start at zero. Coverage counts a qualified publication. Each empty run gives its first job and length. Refusals include startup and fallback. Vetoes count worker replies with at least one reason. A job without a solve has no numerical veto. The record preserves each reason and the first difference in each pair.

| Trial | Phase and arm | Block | Challenge | Reached | Qualified | Empty runs | Vetoes | Peak refusals | Outcome |
|---:|---|---:|---|---|---:|---|---:|---:|---|
| 0 | observer / off | 7 | ordinary | Yes | 800/800 | — | 1 | 1 | Both |
| 1 | observer / trace | 7 | ordinary | Yes | 800/800 | — | 1 | 1 | Both |
| 2 | observer / trace | 2 | ordinary | Yes | 800/800 | — | 3 | 1 | Both |
| 3 | observer / off | 2 | ordinary | Yes | 800/800 | — | 3 | 1 | Both |
| 4 | observer / off | 5 | worker | Yes | 707/708 | 705 × 1 | 1 | 3 | unresolved |
| 5 | observer / trace | 5 | worker | No | 22/24 | 22 × 2 | 1 | 3 | unresolved |
| 6 | observer / trace | 7 | worker | Yes | 800/800 | — | 3 | 1 | Both |
| 7 | observer / off | 7 | worker | Yes | 145/147 | 144 × 2 | 1 | 3 | unresolved |
| 8 | wait / short | 7 | ordinary | Yes | 800/800 | — | 1 | 1 | Both |
| 9 | wait / trace | 7 | ordinary | Yes | 800/800 | — | 1 | 1 | Both |
| 10 | wait / trace | 2 | ordinary | Yes | 800/800 | — | 3 | 1 | Both |
| 11 | wait / short | 2 | ordinary | Yes | 800/800 | — | 3 | 1 | Both |
| 12 | wait / short | 5 | worker | Yes | 408/408 | — | 2 | 3 | unresolved |
| 13 | wait / trace | 5 | worker | Yes | 800/800 | — | 2 | 1 | Both |
| 14 | wait / trace | 7 | worker | Yes | 800/800 | — | 3 | 1 | Both |
| 15 | wait / short | 7 | worker | Yes | 800/800 | — | 3 | 1 | Both |
| 16 | wait / short | 7 | wait | Yes | 799/800 | 490 × 1 | 1 | 1 | Task only |
| 17 | wait / trace | 7 | wait | Yes | 799/800 | 490 × 1 | 1 | 1 | Task only |
| 18 | wait / trace | 2 | before | Yes | 799/800 | 198 × 1 | 1 | 1 | Task only |
| 19 | wait / short | 2 | before | Yes | 799/800 | 198 × 1 | 1 | 1 | Task only |
| 20 | wait / short | 5 | after | Yes | 799/800 | 725 × 1 | 2 | 2 | Task only |
| 21 | wait / trace | 5 | after | Yes | 799/800 | 725 × 1 | 2 | 1 | Task only |
| 22 | wait / trace | 2 | driver | Yes | 800/800 | — | 1 | 1 | Both |
| 23 | wait / short | 2 | driver | Yes | 800/800 | — | 1 | 1 | Both |
| 24 | wait / short | 2 | relay | Yes | 799/800 | 325 × 1 | 1 | 1 | Task only |
| 25 | wait / trace | 2 | relay | Yes | 799/800 | 325 × 1 | 1 | 1 | Task only |
| 26 | wait / trace | 2 | source | Yes | 799/800 | 325 × 1 | 1 | 1 | Task only |
| 27 | wait / short | 2 | source | Yes | 799/800 | 325 × 1 | 1 | 1 | Task only |
| 28 | source / trace | 2 | budget | Yes | 799/800 | 325 × 1 | 1 | 1 | Task only |
| 29 | source / earlier | 2 | budget | Yes | 799/800 | 325 × 1 | 1 | 1 | Task only |
| 30 | source / earlier | 7 | budget | Yes | 799/800 | 31 × 1 | 1 | 1 | Task only |
| 31 | source / trace | 7 | budget | Yes | 799/800 | 31 × 1 | 4 | 1 | Task only |
| 32 | light / light | 7 | ordinary | Yes | 800/800 | — | 1 | 1 | Both |
| 33 | light / off | 7 | ordinary | Yes | 800/800 | — | 1 | 1 | Both |
| 34 | light / off | 2 | ordinary | Yes | 800/800 | — | 3 | 1 | Both |
| 35 | light / light | 2 | ordinary | Yes | 800/800 | — | 3 | 1 | Both |
| 36 | light / light | 5 | worker | Yes | 800/800 | — | 2 | 1 | Both |
| 37 | light / off | 5 | worker | Yes | 800/800 | — | 2 | 1 | Both |
| 38 | light / off | 7 | worker | Yes | 800/800 | — | 3 | 1 | Both |
| 39 | light / light | 7 | worker | Yes | 800/800 | — | 3 | 1 | Both |

## Time and work

Excess is the seal time minus the later of integration and the deadline. Percentiles use nearest ranks within a trial. Setup and drain fall inside the elapsed time. CPU includes the parent and waited children. Memory sums the parent peak and the child high-water statistic. Full attempt adds startup, checks after motion and recording. The phase receipts include preflight and gaps between starts.

| Trial | Releases | p50 ms | p95 | p99 | p99.9 | Max | Setup s | Drain s | Elapsed s | CPU s | Peak MiB | Full attempt s |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 800 | 0.026 | 0.068 | 0.144 | 0.451 | 0.451 | 1.578 | 0.113 | 17.755 | 10.775 | 1388.0 | 20.287 |
| 1 | 800 | 0.036 | 0.088 | 0.160 | 2.714 | 2.714 | 1.444 | 0.086 | 17.592 | 10.755 | 1406.7 | 20.324 |
| 2 | 800 | 0.038 | 0.096 | 0.142 | 0.493 | 0.493 | 1.447 | 0.127 | 17.636 | 10.609 | 1415.4 | 20.344 |
| 3 | 800 | 0.025 | 0.073 | 0.120 | 1.340 | 1.340 | 1.505 | 0.120 | 17.689 | 10.861 | 1397.4 | 20.273 |
| 4 | 708 | 0.026 | 0.070 | 0.173 | 11.767 | 11.767 | 1.437 | 0.119 | 15.780 | 9.707 | 1398.7 | 18.244 |
| 5 | 24 | 0.043 | 0.187 | 4.479 | 4.479 | 4.479 | 1.487 | 0.095 | 2.151 | 1.830 | 1380.7 | 4.399 |
| 6 | 800 | 0.037 | 0.079 | 0.139 | 0.460 | 0.460 | 1.429 | 0.132 | 17.623 | 10.961 | 1360.7 | 20.254 |
| 7 | 147 | 0.027 | 0.072 | 0.120 | 5.051 | 5.051 | 1.490 | 0.148 | 4.656 | 3.223 | 1376.3 | 6.892 |
| 8 | 800 | 0.241 | 0.736 | 0.825 | 1.387 | 1.387 | 1.427 | 0.130 | 17.619 | 10.070 | 1391.1 | 20.176 |
| 9 | 800 | 0.036 | 0.079 | 0.137 | 0.251 | 0.251 | 1.435 | 0.130 | 17.627 | 9.992 | 1401.0 | 20.328 |
| 10 | 800 | 0.035 | 0.075 | 0.148 | 0.196 | 0.196 | 1.422 | 0.129 | 17.613 | 9.947 | 1400.2 | 20.323 |
| 11 | 800 | 0.245 | 0.717 | 0.777 | 0.900 | 0.900 | 1.391 | 0.121 | 17.575 | 9.866 | 1413.3 | 20.156 |
| 12 | 408 | 0.249 | 0.771 | 0.883 | 0.918 | 0.918 | 1.397 | 0.120 | 9.740 | 5.799 | 1386.6 | 12.092 |
| 13 | 800 | 0.036 | 0.074 | 0.137 | 0.437 | 0.437 | 1.388 | 0.129 | 17.579 | 10.032 | 1382.1 | 20.214 |
| 14 | 800 | 0.035 | 0.081 | 0.152 | 0.233 | 0.233 | 1.437 | 0.126 | 17.625 | 10.070 | 1390.5 | 20.379 |
| 15 | 800 | 0.240 | 0.768 | 0.809 | 0.917 | 0.917 | 1.397 | 0.131 | 17.591 | 10.036 | 1408.1 | 20.301 |
| 16 | 800 | 0.240 | 0.763 | 0.860 | 27.076 | 27.076 | 1.433 | 0.133 | 17.628 | 10.019 | 1395.2 | 20.349 |
| 17 | 800 | 0.035 | 0.079 | 0.179 | 27.049 | 27.049 | 1.392 | 0.117 | 17.571 | 9.994 | 1393.0 | 20.181 |
| 18 | 800 | 0.035 | 0.076 | 0.142 | 0.212 | 0.212 | 1.393 | 0.126 | 17.581 | 9.947 | 1396.1 | 20.148 |
| 19 | 800 | 0.241 | 0.761 | 0.808 | 0.886 | 0.886 | 1.390 | 0.085 | 17.537 | 9.993 | 1397.9 | 20.090 |
| 20 | 800 | 0.240 | 0.705 | 0.846 | 0.862 | 0.862 | 1.387 | 0.095 | 17.545 | 10.020 | 1408.8 | 20.090 |
| 21 | 800 | 0.036 | 0.078 | 0.123 | 0.201 | 0.201 | 1.388 | 0.127 | 17.578 | 9.961 | 1415.0 | 20.165 |
| 22 | 800 | 0.037 | 0.084 | 0.150 | 0.237 | 0.237 | 1.391 | 0.117 | 17.570 | 9.978 | 1409.6 | 20.148 |
| 23 | 800 | 0.243 | 0.709 | 0.847 | 0.896 | 0.896 | 1.389 | 0.127 | 17.579 | 9.971 | 1401.5 | 20.163 |
| 24 | 800 | 0.242 | 0.750 | 0.798 | 0.926 | 0.926 | 1.454 | 0.131 | 17.647 | 10.051 | 1399.9 | 20.282 |
| 25 | 800 | 0.035 | 0.074 | 0.115 | 0.210 | 0.210 | 1.390 | 0.117 | 17.569 | 9.978 | 1393.5 | 20.277 |
| 26 | 800 | 1.512 | 1.786 | 1.871 | 1.889 | 1.889 | 1.397 | 0.090 | 17.549 | 10.042 | 1404.9 | 20.126 |
| 27 | 800 | 1.507 | 1.751 | 1.848 | 1.893 | 1.893 | 1.497 | 0.133 | 17.693 | 10.132 | 1249.1 | 20.285 |
| 28 | 800 | 1.523 | 1.754 | 1.850 | 1.882 | 1.882 | 1.439 | 0.132 | 17.634 | 10.068 | 1375.5 | 20.281 |
| 29 | 800 | 1.502 | 1.784 | 1.889 | 2.024 | 2.024 | 1.430 | 0.093 | 17.586 | 10.080 | 1385.0 | 20.277 |
| 30 | 800 | 1.530 | 1.781 | 1.869 | 1.913 | 1.913 | 1.500 | 0.128 | 17.692 | 10.119 | 1373.8 | 20.356 |
| 31 | 800 | 1.523 | 1.767 | 1.891 | 1.961 | 1.961 | 1.386 | 0.123 | 17.573 | 10.023 | 1400.3 | 20.155 |
| 32 | 800 | 1.504 | 1.738 | 1.833 | 1.892 | 1.892 | 1.392 | 0.074 | 17.532 | 9.990 | 1385.4 | 19.992 |
| 33 | 800 | 1.508 | 1.768 | 1.870 | 1.899 | 1.899 | 1.431 | 0.077 | 17.572 | 9.966 | 1402.4 | 20.077 |
| 34 | 800 | 1.534 | 1.765 | 1.865 | 1.929 | 1.929 | 1.388 | 0.106 | 17.561 | 9.928 | 1384.2 | 20.006 |
| 35 | 800 | 1.498 | 1.741 | 1.838 | 1.901 | 1.901 | 1.414 | 0.077 | 17.556 | 9.929 | 1396.0 | 20.088 |
| 36 | 800 | 1.511 | 1.758 | 1.868 | 1.909 | 1.909 | 1.395 | 0.073 | 17.532 | 9.967 | 1387.3 | 20.094 |
| 37 | 800 | 1.509 | 1.782 | 1.877 | 1.929 | 1.929 | 1.408 | 0.074 | 17.547 | 9.921 | 1392.0 | 20.100 |
| 38 | 800 | 1.509 | 1.777 | 1.869 | 1.899 | 1.899 | 1.402 | 0.073 | 17.540 | 9.936 | 1397.8 | 20.105 |
| 39 | 800 | 1.523 | 1.753 | 1.838 | 1.892 | 1.892 | 1.639 | 0.113 | 17.816 | 10.088 | 1371.0 | 21.471 |

## Communication

One driver exchange includes a request and return. Worker jobs include the feedback handshake. Times below are pooled medians in milliseconds for describing the path. Every per-trial distribution, including p99.9 and maximum, appears under `tails`. The paths overlap. Adding medians would give a misleading cycle time.

| Phase and arm | Driver exchanges | Round trip | Worker jobs | Outbound | Controller | Inbound | Validation | Feedback to ACK |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| observer/off | 2455 | 0.740 | 2449 | 0.279 | 3.399 | 0.158 | 0.043 | 0.102 |
| observer/trace | 2424 | 0.761 | 2422 | 0.278 | 3.384 | 0.160 | 0.044 | 0.113 |
| wait/short | 7608 | 0.685 | 7601 | 0.265 | 3.242 | 0.152 | 0.040 | 0.096 |
| wait/trace | 8000 | 0.685 | 7994 | 0.266 | 3.233 | 0.149 | 0.040 | 0.096 |
| source/trace | 1600 | 0.698 | 1598 | 0.268 | 3.266 | 0.144 | 0.041 | 0.094 |
| source/earlier | 1600 | 0.704 | 1598 | 0.268 | 3.258 | 0.158 | 0.041 | 0.095 |
| light/light | 3200 | 0.693 | 3200 | 0.267 | 3.243 | 0.150 | 0.041 | 0.085 |
| light/off | 3200 | 0.690 | 3200 | 0.268 | 3.232 | 0.152 | 0.041 | 0.088 |
