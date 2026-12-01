# GUARD-REPA Dashboard

**GUARD-REPA** (*Generalization-Audited & Uncertainty-Aware Drilling Risk & NPT Early-Prediction Analytics*) adalah platform analitik eksperimental berbasis **Python ML Pipeline** dan **React + TypeScript + Apache ECharts Dark SaaS Dashboard** untuk mengevaluasi keandalan prediksi dini *Non-Productive Time* (NPT) dan mengaudit kebocoran data (*data leakage*) pada dataset terbuka **Equinor Volve** (DDR + DrillDash WITSML).

> **PERINGATAN ILMIAH**: Sistem ini berstatus **EKSPERIMENTAL — bukan sistem operasional**. Seluruh angka berasal langsung dari artefak JSON tervalidasi skema ganda (JSON Schema di Python + Zod di TypeScript). Tidak ada klaim performa operasional, pengurangan NPT, atau penghematan biaya/emisi.

---

## Arsitektur & Struktur Proyek

```text
GUARD-REPA-Dashboard/
├─ README.md
├─ tasks.ps1                          # Task runner PowerShell: setup, acquire, pipeline, dev, build, test
├─ .gitignore
├─ configs/
│  ├─ label_rules.yaml                # Aturan L1_paper & L2_paper_plus_text
│  ├─ preset_P1_paper.yaml            # Horizon 360 mnt, step 30 mnt, window 30/60/180 mnt
│  ├─ preset_B_brd.yaml               # Horizon 5/15/30 mnt, step 5 mnt
│  └─ assumptions.yaml                # IPIECA 2023, IPCC 2006, tarif rig, JISDOR, harga solar
├─ data/
│  ├─ raw/                            # Data mentah read-only (DDR + SLB + BH1/2) + MANIFEST.sha256
│  ├─ interim/                        # ddr_activities.parquet & sensor_1min/{well}.parquet
│  └─ processed/                      # events.parquet, validation_sample.json, decision_points/
├─ pipeline/                          # Python 3.11+ package `guardrepa` + pytest
│  └─ src/guardrepa/
│     ├─ cli.py                       # Typer CLI: acquire, profile, normalize, label, decide, run, reliability, export, all
│     ├─ io/                          # acquire.py, profile.py, normalize.py
│     ├─ ddr/                         # wells.py (pemetaan wellbore->sumur fisik), normalize.py
│     ├─ sensors/                     # aggregate.py (agregasi 1-menit vektorisasi + standar SI)
│     ├─ labeling/                    # events.py (L1/L2 + merge <=1 jam + sampel 150)
│     ├─ features/                    # build.py (no-lookahead), decision_points.py, catalog.py
│     ├─ modeling/                    # train.py (LR & HGB; random10, lowo, purged_block, forward_time)
│     ├─ evaluation/                  # metrics.py (PR-AUC, CI95 bootstrap, ECE, Brier, BSS, 200 circular shift)
│     └─ export/                      # to_dashboard.py (ekspor + validasi JSON Schema)
└─ dashboard/                         # Vite + React 18 + TS (strict) + Tailwind + ECharts Dark SaaS UI
   ├─ public/data/                    # Artefak JSON aktual hasil pipeline (manifest, profile, events, runs, replay, ddr)
   └─ src/
      ├─ styles/tokens.css            # Design tokens Dark SaaS (#0B0D14, #171B2A, #A855F7, #D946EF, #22D3EE)
      ├─ lib/                         # schemas.ts (Zod), api.ts, chartTheme.ts, verdict.ts, scenario.ts, export.ts
      ├─ store/                       # context.ts (Zustand + URL sync), reviews.ts (localStorage)
      ├─ components/                  # AppShell, ContextBar, PageHeader, KpiCard, ChartCard, DataTable, ReviewForm, dll.
      ├─ charts/                      # LeakageBars, CalibrationCurve, AlarmNullHist, SensorSmallMultiples, EventTimeline, CoverageHeatmap, TradeoffCurve, TornadoChart
      └─ pages/                       # 12 modul analitik lengkap
```

## Sumber & Skema Data Aktual

1. **Equinor Volve Daily Drilling Reports (DDR)**: Diunduh dari Hugging Face (`bengsoon/volve_daily_drilling_report`), diratakan menjadi 23.447 baris aktivitas dari 1.750 laporan, lalu diekstrak menjadi **989 kejadian NPT** (747 `L1_paper`, 989 `L2_paper_plus_text`, **542 kejadian evaluable** bertumpang tindih dengan sensor).
2. **Equinor Volve DrillDash WITSML Sensors**: Gabungan lokal *read-only* dari **SLB Geoservices** + **Baker Hughes 1 & 2**, diagregasi per 1 menit menjadi **1.577.971 titik sensor** lintas **15 sumur fisik** (`15-9-F-1` s.d. `15-9-F-15S`).

## 12 Modul Dashboard

1. **Overview Eksekutif (`/`)** — Verdict Engine otomatis, 4 KPI utama, perbandingan Acak vs LOWO, Donut kategori NPT, peta status bukti & navigasi cepat.
2. **Data Explorer (`/data`)** — Tabel sumur fisik, peta panas cakupan sumur × bulan, jam operasi sensor, pemeriksaan V02–V09, persentase *missing*, dan penampil DDR mentah.
3. **Events & Labels (`/events`)** — Buku besar kejadian dengan filter sumur/aturan/tanggal, drawer bukti teks asli, timeline, histogram durasi & kategori, validasi 150 sampel, dan perbandingan L1 vs L2.
4. **Leakage Audit (`/audit`)** — Perbandingan `random10` vs `lowo` dengan CI 95% & prevalensi `π`, tangga kebocoran 4 strategi split, dan dot-plot per sumur.
5. **Model Evaluation (`/models`)** — Tabel model × split × horizon, kurva PR-AUC vs horizon, kurva Precision-Recall, dan rincian per sumur.
6. **Calibration (`/calibration`)** — Diagram reliabilitas pra/pasca isotonik, ECE (`B=5/10/20`), Brier score, dan BSS dengan peringatan otomatis jika `BSS ≤ 0`.
7. **Alarm Lab (`/alarms`)** — Slider grid anggaran alarm, histogram model vs 200 *circular shift*, kurva *trade-off* tangkapan vs FA/jam, dan matriks tindakan draf.
8. **Replay Console (`/replay`)** — Jalur risiko OOF terkalibrasi, toggle *"Ungkap Kejadian Nyata"*, 6 grafik sensor tersinkronisasi (`echarts.connect`), kontrol Play/Pause/Speed (`1x/2x/5x`), dan formulir penilaian ahli.
9. **Sensitivity (`/sensitivity`)** — Peta panas `L1` vs `L2` × horizon × jendela fitur dengan jumlah kejadian per sel.
10. **Scenario Lab (`/scenario`)** — Pita permanen *ILUSTRASI*, editor asumsi, slider 0–20%, biaya alarm palsu, titik impas, dan grafik Tornado sensitivitas.
11. **Experiments (`/experiments`)** — Riwayat run, perbandingan (diff) 2 run, perintah reproduksi, dan provenans.
12. **Methods & Glossary (`/methods`)** — Rumus metrik, definisi NPT, alur *no-lookahead*, katalog fitur, keterbatasan, dan pustaka.

## Cara Menjalankan di Windows (PowerShell)

```powershell
# 1. Setup Python .venv & Node dependencies
.\tasks.ps1 -Task setup

# 2. Jalankan pipeline end-to-end (acquire -> profile -> normalize -> label -> decide -> run -> export)
.\tasks.ps1 -Task pipeline

# 3. Jalankan pengujian (pytest + vitest)
.\tasks.ps1 -Task test

# 4. Build produksi & jalankan server preview
.\tasks.ps1 -Task dashboard-build
.\tasks.ps1 -Task dashboard-preview
```

## Keterbatasan Diketahui

- Seluruh label NPT DDR diekstrak secara otomatis dari laporan harian Volve dan menunggu validasi ahli pengeboran.
- Dataset Volve berasal dari Laut Utara (2007–2016) dan belum diuji lintas cekungan/geotermal.
- Pada horizon 360 menit (`HGB_sensor_hist`), `PR-AUC LOWO = 0.2269` turun `0.2349` poin dari `random10 = 0.4618` dan `BSS = -0.0020 ≤ 0`, menandakan perlunya kalibrasi dan audit lebih lanjut sebelum uji lapangan.
