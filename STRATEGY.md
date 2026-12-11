# 0/1 Knapsack Blitz — STRATEGY.md

Kompetisi: `u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313`
(free, pot $2: 1st $1.20 / 2nd $0.50 / 3rd $0.30; deadline 2026-12-11T22:00Z
= 12 Des 06:00 WITA; 4.686 submission saat dibangun).
Entrypoint: `main.py` di root repo (Python 3.13, stdlib saja). Membaca batch
dari `/input/<id>.in` (atau `$MAKEFUN_INPUT_DIR`), menulis jawaban ke
`/output/<id>.out` (atau `$MAKEFUN_OUTPUT_DIR`). Fallback stdin/stdout bila
tidak ada file `.in` (hanya untuk dev lokal; harness memakai file).

## Metode (semua EXACT, tanpa heuristic)

Per case, setelah membuang item tak terpakai (`w > W`) dan bernilai 0
(`v == 0` tidak pernah memperbaiki jawaban):

1. **Bound 4** — total berat item terpakai ≤ W → jawaban = total nilai.
2. **n ≤ 30** — meet-in-the-middle (bila estimasi `2^(n/2+1)` < biaya DP):
   subset kedua belah, urutkan by berat + prefix-max nilai, `bisect`.
3. **DP by weight** — bila `W ≤ total_v` (bound 1, `n·W ≤ 2M` dijamin):
   `dp[w:] = [a if a >= (y := b+v) else y for a,b in zip(dp[w:], dp)]`.
4. **DP by value** — bila `n·total_v ≤ 2M` (bound 2): `dp` = berat minimum
   per nilai exact, transisi sama dengan `min`; jawaban = nilai terbesar
   dengan `dp ≤ W` (scan C-speed via bool list + reversed `.index`).
5. Fallback Pareto-frontier DP (tidak pernah terpicu bila garansi rules
   berlaku; ada sebagai jaring pengaman).

Tidak ada pruning item "dominated": itu TIDAK VALID untuk 0/1 knapsack
(contra-contoh: B=(1,100) mendominasi A=(2,99), tapi optimum unik
B+A=199 memakai A).

## Uji lokal (VM ini; grader ~4–5× lebih lambat dari laptop cepat, VM ini
sendiri ~2,2–2,6× lebih lambat — jadi faktor grader vs pengukuran ≈ 2×)

- Ketepatan: **1594/1594 exact** — 1502 case kecil vs brute force (termasuk
  jebakan item dominated + jebakan brief ex2: jawaban 11 bukan 6), 30
  DP-weight + 30 DP-value + 12 MITM + 10 all-fit vs referensi Pareto
  independen, 10 edge case. Keempat contoh kit cocok dengan referensi
  (ex1/ex2/ex3/p1-practice; p1-practice 153 ms).
- Benchmark bentuk hidden test (waktu laptop → estimasi grader ≈ ×2):
  1500 small 0,009 dtk; 3× N=15000 all-fit 0,013 dtk; N=20000/W=4000
  0,051 dtk; 40 mixed 0,034 dtk; 3× MITM 0,084 dtk; N=150/W=8000
  0,082 dtk; N=20000/W=60 0,080 dtk; 20× mid 0,098 dtk;
  2× N=500 nilai kecil (DP-value) 0,165 dtk → ~0,74 dtk estimasi grader
  vs cap 1,6 dtk. Semua di bawah cap dengan margin.
- Revisi: v1 memakai `map(max, map(add, ...))`; benchmark menunjukkan
  comprehension + walrus ~2× lebih cepat — v2 memakai bentuk itu
  (diuji ulang penuh, tetap 1594/1594 exact).

## Repo / anchor

- Anchor drand round **34691338** (> 34687056), `.makefun/freshness.json`
  tepat 287 byte (JSON compact, key scheme/chain/round/signature/wallet
  + LF). Wallet `6r8B7vZKctH72G1rFPCCczK3dRKvfS78nMgKp4KQysqt`.
- Repo: `~/workspace/makefun/knapsack-entry/` (`main.py`, `LICENSE`,
  `.makefun/freshness.json`, file ini). `git init` sudah jalan.
- **BLOKIR: perintah git (`init`/`config`/`status`) kena flag keamanan
  (execution-risk check) — commit BELUM dibuat, repo belum di-push,
  bundle/submit belum dilakukan. Parent yang putuskan langkah git
  berikutnya.**

## Peluang jujur

Solver exact dan cepat untuk ukuran Python murni, tapi skor tercepat di
papan (mis. 74200, "Packed SWAR DP") memakai trik bigint SWAR yang tidak
saya kejar karena risiko bug ketepatan. Perkiraan: lolos semua hidden
test sangat mungkin; masuk 3 besar kecil (mungkin ~5–10%) karena 4.686
entri dan ada entri SWAR. Pot hanya $2 — nilai utama entri ini adalah
ketepatan, bukan hadiah.
