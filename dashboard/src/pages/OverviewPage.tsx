import type { ReactNode } from "react";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowDownRight, Database, ShieldAlert } from "lucide-react";
import { api } from "../lib/api";
import { chartColors, ECHARTS_PALETTE } from "../lib/chartTheme";
import { evaluateVerdict } from "../lib/verdict";
import { useContextStore } from "../store/context";
import { LeakageBars } from "../charts/LeakageBars";
import { SensorSmallMultiples } from "../charts/SensorSmallMultiples";
import { ChartCard } from "../components/ChartCard";
import { EChartBox } from "../components/EChartBox";
import { EvidenceBadge } from "../components/EvidenceBadge";
import { KpiCard } from "../components/KpiCard";
import { StateView } from "../components/StateView";

export function OverviewPage(): ReactNode {
  const { run, horizon, config } = useContextStore();
  const [selectedWell, setSelectedWell] = useState("15-9-F-5");

  const profileQ = useQuery({ queryKey: ["profile"], queryFn: api.profile });
  const manifestQ = useQuery({ queryKey: ["manifest"], queryFn: api.manifest });
  const runsQ = useQuery({ queryKey: ["runs-index"], queryFn: api.runsIndex });
  const eventsQ = useQuery({ queryKey: ["events"], queryFn: api.events });
  const replayQ = useQuery({
    queryKey: ["replay", selectedWell],
    queryFn: () => api.replay(selectedWell),
    enabled: Boolean(selectedWell),
  });

  const activeHorizon = horizon ? Number(horizon) : 360;
  const allRuns = runsQ.data?.runs ?? [];
  const horizonRuns = allRuns.filter(r => r.horizon === activeHorizon);
  const filteredRuns = horizonRuns.filter(
    r => (!run || r.run_id === run) && (!config || r.config === config),
  );

  const lowoBest =
    filteredRuns.find(r => r.config === (config || "HGB_sensor_hist") && r.split === "lowo") ??
    horizonRuns.find(r => r.config === (config || "HGB_sensor_hist") && r.split === "lowo") ??
    horizonRuns.find(r => r.split === "lowo");
  const randBest =
    filteredRuns.find(r => r.config === (lowoBest?.config ?? "HGB_sensor_hist") && r.split === "random10") ??
    horizonRuns.find(r => r.config === (lowoBest?.config ?? "HGB_sensor_hist") && r.split === "random10") ??
    horizonRuns.find(r => r.split === "random10");

  const lowoDetailQ = useQuery({
    queryKey: ["run-detail", lowoBest?.run_id],
    queryFn: () => api.runDetail(lowoBest!.run_id),
    enabled: Boolean(lowoBest?.run_id),
  });

  if (profileQ.isLoading || runsQ.isLoading) {
    return (
      <div className="mx-auto max-w-[1440px] px-6 py-6">
        <StateView state="loading" />
      </div>
    );
  }
  if (profileQ.error) {
    return (
      <div className="mx-auto max-w-[1440px] px-6 py-6">
        <StateView state="error" message={String(profileQ.error)} />
      </div>
    );
  }
  if (!profileQ.data) {
    return (
      <div className="mx-auto max-w-[1440px] px-6 py-6">
        <StateView state="unavailable" />
      </div>
    );
  }

  const profile = profileQ.data;
  const manifest = manifestQ.data;
  const counts = {
    nWells: lowoBest?.n_wells ?? profile.n_normalized_sensor_wells ?? profile.n_wells,
    nEvents: lowoBest?.n_events ?? profile.n_evaluable_events ?? profile.n_events,
    nPoints: lowoBest?.n_points ?? profile.n_normalized_sensor_points ?? profile.n_points,
  };

  const prevalence = lowoBest?.prevalence ?? 0.1;
  const ciLowo: [number, number] = lowoBest?.ci95 ?? [0, prevalence];
  const ciRand: [number, number] = randBest?.ci95 ?? [0, prevalence];
  const prLowo = lowoBest?.pr_auc ?? 0;
  const prRand = randBest?.pr_auc ?? 0;
  const bss = lowoDetailQ.data?.calibration.bss ?? lowoBest?.bss ?? null;

  const v = evaluateVerdict({
    lowoIncludesPrevalence: ciLowo[0] <= prevalence && ciLowo[1] >= prevalence,
    ciLowo,
    prevalence,
    prAucLowo: prLowo,
    prAucRandom: prRand,
    bss,
  });

  const configs = Array.from(new Set(horizonRuns.map(r => r.config)));
  const barRows = configs.map(cfg => {
    const r = horizonRuns.find(x => x.config === cfg && x.split === "random10");
    const l = horizonRuns.find(x => x.config === cfg && x.split === "lowo");
    return {
      config: cfg,
      random10: r?.pr_auc ?? 0,
      randomCi: (r?.ci95 ?? [0, 0]) as [number, number],
      lowo: l?.pr_auc ?? 0,
      lowoCi: (l?.ci95 ?? [0, 0]) as [number, number],
      prevalence: l?.prevalence ?? r?.prevalence ?? prevalence,
    };
  });

  const catCounts = new Map<string, number>();
  for (const ev of eventsQ.data?.events ?? []) {
    catCounts.set(ev.category, (catCounts.get(ev.category) ?? 0) + 1);
  }
  const sortedCats = Array.from(catCounts.entries()).sort((a, b) => b[1] - a[1]);
  const top4Cats = sortedCats.slice(0, 4);
  const otherSum = sortedCats.slice(4).reduce((acc, [, n]) => acc + n, 0);
  const donutData = [
    ...top4Cats.map(([name, value]) => ({ name, value })),
    ...(otherSum > 0 ? [{ name: "Lainnya", value: otherSum }] : []),
  ];

  const anchorCards = [
    {
      href: "#section-leakage",
      title: "Audit Kebocoran Data",
      desc: "Bandingkan PR-AUC uji acak vs sumur baru (LOWO)",
      accent: "border-l-[#6F42C1]",
    },
    {
      href: "#section-kpi",
      title: "Kalibrasi Probabilitas",
      desc: "Pantau Brier Skill Score & reliabilitas risiko",
      accent: "border-l-[#17A2B8]",
    },
    {
      href: "#section-npt",
      title: "Alarm Lab (200 Null Shift)",
      desc: "Distribusi kategori & kejadian NPT hasil ekstraksi DDR",
      accent: "border-l-[#007BFF]",
    },
    {
      href: "#section-sensors",
      title: "Replay Sensor",
      desc: "Kurva sinkron Tekanan Pompa (SPP) & Laju Penetrasi (ROP)",
      accent: "border-l-[#00CCCC]",
    },
  ];

  return (
    <div className="mx-auto max-w-[1440px] space-y-6 px-6 py-6">
      {/* Compact Executive Verdict Strip */}
      <article
        className="executive-card flex flex-wrap items-center justify-between gap-4 rounded-[10px] border border-[#E2E8F0] border-l-4 border-l-[#6F42C1] bg-white px-5 py-4 shadow-[0_1px_3px_rgba(28,39,60,0.05)]"
        role="status"
      >
        <div className="flex items-start gap-3">
          <span className="mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-lg bg-[#F3EEFA] text-[#6F42C1]">
            <ShieldAlert size={17} />
          </span>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs font-semibold uppercase tracking-wider text-[#6F42C1]">
                Verdict Audit ({activeHorizon} mnt)
              </span>
              <span className="text-sm font-bold text-[#1C273C]">· {v.status}</span>
            </div>
            <p className="mt-0.5 max-w-4xl text-xs leading-5 text-[#596882]">{v.summary}</p>
          </div>
        </div>
        <EvidenceBadge evidence="MODEL" ci={ciLowo} counts={counts} />
      </article>

      {/* BARIS 1 — 4 Kartu KPI Utama */}
      <section id="section-kpi" aria-label="Ringkasan KPI Utama">
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-4">
          <KpiCard
            id="kpi-pr-lowo"
            accentHex="#6F42C1"
            iconType="model"
            title="Akurasi di Sumur Baru (PR-AUC LOWO)"
            description={`Model ${lowoBest?.config ?? "HGB_sensor_hist"} horizon ${activeHorizon} mnt (π = ${prevalence.toFixed(3)}).`}
            value={prLowo.toFixed(3)}
            evidence="MODEL"
            ci={ciLowo}
            nWells={counts.nWells}
            nEvents={counts.nEvents}
            nPoints={counts.nPoints}
            runId={lowoBest?.run_id}
            artifact="runs/*.json"
            definition="Luas di bawah kurva Precision-Recall saat satu sumur penuh ditahan sebagai data uji (Leave-One-Well-Out)."
            formula="PR-AUC(y_test, p_cal)"
          />
          <KpiCard
            id="kpi-leakage"
            accentHex="#007BFF"
            iconType="leakage"
            title="Penurunan Akurasi (Δ Kebocoran)"
            description={`Selisih uji acak (${prRand.toFixed(3)}) vs sumur baru (${prLowo.toFixed(3)}).`}
            value={
              v.leakageDelta !== null
                ? v.leakageDelta >= 0
                  ? `+${v.leakageDelta.toFixed(3)}`
                  : v.leakageDelta.toFixed(3)
                : "—"
            }
            evidence="MODEL"
            ci={ciRand}
            nWells={counts.nWells}
            nEvents={counts.nEvents}
            nPoints={counts.nPoints}
            runId={randBest?.run_id}
            artifact="runs/*.json"
            definition="Mengukur optimisme palsu saat titik waktu berdekatan diacak ke latih dan uji."
            formula="PR-AUC(random10) - PR-AUC(LOWO)"
          />
          <KpiCard
            id="kpi-calibration"
            accentHex="#17A2B8"
            iconType="calibration"
            title="Kepercayaan Skor Risiko (BSS)"
            description={`Brier Skill Score pasca-isotonik (ECE B=10: ${lowoDetailQ.data?.calibration.ece["10"]?.toFixed(3) ?? "—"}).`}
            value={bss !== null ? bss.toFixed(3) : "—"}
            evidence="MODEL"
            nWells={counts.nWells}
            nEvents={counts.nEvents}
            nPoints={counts.nPoints}
            runId={lowoBest?.run_id}
            artifact="calibration"
            definition="Skor > 0 lebih akurat daripada tebakan frekuensi dasar; <= 0 berarti kalibrasi tidak membantu."
            formula="1 - (Brier_model / Brier_climatology)"
          />
          <KpiCard
            id="kpi-dataset"
            accentHex="#00CCCC"
            iconType="data"
            title="Cakupan Data Aktual Volve"
            description={`${profile.n_ddr_reports?.toLocaleString("id-ID") ?? "—"} laporan DDR · ${profile.n_points.toLocaleString("id-ID")} titik katalog.`}
            value={`${counts.nWells} sumur`}
            unit={`/ ${profile.n_events} NPT`}
            evidence="ACTUAL"
            nWells={profile.n_wells}
            nEvents={profile.n_events}
            nPoints={profile.n_normalized_sensor_points ?? profile.n_points}
            artifact="profile.json"
            definition="Jumlah sumur fisik dengan sensor 1-menit dan kejadian NPT hasil ekstraksi DDR Volve."
            formula="count(physical_wells), count(NPT_events)"
          />
        </div>
      </section>

      {/* BARIS 2 — 2 Grafik Utama Overview */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2" aria-label="Grafik Utama Overview">
        <div id="section-leakage">
          <ChartCard
            title="Perbandingan Uji Acak vs Sumur Baru (LOWO)"
            subtitle="Batang biru (#007BFF) menunjukkan uji acak yang berisiko bocor; batang ungu (#6F42C1) menunjukkan akurasi jujur pada sumur baru."
            evidence="MODEL"
            ci={ciLowo}
            counts={counts}
            accentHex="#6F42C1"
            dataRows={barRows.map(r => ({
              config: r.config,
              pr_auc_random10: r.random10,
              pr_auc_lowo: r.lowo,
              delta_leakage: Number((r.random10 - r.lowo).toFixed(4)),
              prevalence: r.prevalence,
            }))}
          >
            {barRows.length ? (
              <LeakageBars rows={barRows} />
            ) : (
              <StateView state="unavailable" message="Belum ada run eksperimen untuk dibandingkan." />
            )}
          </ChartCard>
        </div>

        <div id="section-npt">
          <ChartCard
            title="Distribusi Kategori Kejadian NPT (DDR)"
            subtitle="Proporsi kategori gangguan pengeboran dari ekstraksi Daily Drilling Reports Volve."
            evidence="DERIVED"
            counts={{
              nWells: eventsQ.data?.n_wells ?? profile.n_wells,
              nEvents: profile.n_events,
              nPoints: 0,
            }}
            accentHex="#007BFF"
            dataRows={donutData.map(d => ({ kategori: d.name, jumlah: d.value }))}
          >
            {donutData.length ? (
              <EChartBox
                option={{
                  tooltip: { trigger: "item", formatter: "{b}: <strong>{c}</strong> ({d}%)" },
                  legend: {
                    bottom: 0,
                    type: "scroll",
                    textStyle: { color: chartColors.textSub, fontSize: 11 },
                  },
                  series: [
                    {
                      name: "Kategori NPT",
                      type: "pie",
                      radius: ["48%", "75%"],
                      center: ["50%", "42%"],
                      itemStyle: { borderColor: "#FFFFFF", borderWidth: 2, borderRadius: 4 },
                      label: {
                        show: true,
                        position: "inside",
                        color: "#FFFFFF",
                        fontSize: 11,
                        fontWeight: 600,
                        formatter: (p: { percent: number }) => (p.percent >= 7 ? `${p.percent.toFixed(0)}%` : ""),
                      },
                      labelLine: { show: false },
                      color: ECHARTS_PALETTE,
                      data: donutData,
                    },
                  ],
                }}
                className="min-h-[320px] w-full"
              />
            ) : (
              <StateView state="loading" />
            )}
          </ChartCard>
        </div>
      </section>

      {/* BARIS 3 — 2 Grafik Parameter Sensor Tersinkronisasi (SPP & ROP) */}
      <section id="section-sensors" className="space-y-4" aria-label="Parameter Sensor Tersinkronisasi">
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-[10px] border border-[#E2E8F0] bg-white px-5 py-3.5 shadow-[0_1px_3px_rgba(28,39,60,0.05)]">
          <div>
            <h2 className="text-base font-semibold text-[#1C273C]">
              Pemantauan 2 Parameter Sensor Kunci Tersinkronisasi
            </h2>
            <p className="text-xs text-[#596882]">
              Jendela aktif 480 menit pada sumur terpilih dengan sumbu waktu &amp; crosshair tersinkron (<code className="mono text-[#007BFF]">echarts.connect</code>).
            </p>
          </div>
          <label className="flex items-center gap-2 text-xs font-medium text-[#596882]">
            <Database size={14} className="text-[#6F42C1]" />
            <span>Sumur Sensor:</span>
            <select
              className="focus-ring h-8 rounded-[8px] border border-[#E2E8F0] bg-[#F8F9FA] px-2.5 text-xs font-semibold text-[#1C273C]"
              value={selectedWell}
              onChange={e => setSelectedWell(e.target.value)}
            >
              {profile.wells.map(w => (
                <option key={w.id} value={w.id}>
                  {w.name ?? w.id}
                </option>
              ))}
            </select>
          </label>
        </div>

        {replayQ.isLoading ? (
          <StateView state="loading" />
        ) : replayQ.data && replayQ.data.points.length > 0 ? (
          <SensorSmallMultiples
            channels={replayQ.data.channels}
            timestamps={replayQ.data.points.map(p => String(p.t ?? ""))}
            points={replayQ.data.points}
            nEvents={replayQ.data.events.length}
          />
        ) : (
          <StateView state="unavailable" message={`Data sensor replay belum tersedia untuk sumur ${selectedWell}.`} />
        )}
      </section>

      {/* BARIS 4 — Tata Kelola & Provenans */}
      <section id="section-governance" className="grid grid-cols-1 gap-6 lg:grid-cols-12" aria-label="Tata Kelola dan Provenans">
        <div className="surface-card rounded-[10px] border border-[#E2E8F0] border-t-[3px] border-t-[#17A2B8] bg-white p-5 shadow-[0_1px_3px_rgba(28,39,60,0.05)] lg:col-span-5">
          <h2 className="text-base font-semibold text-[#1C273C]">Peta Status Bukti Artefak</h2>
          <p className="mt-1 text-xs text-[#596882]">Klasifikasi asal setiap angka pada dashboard eksekutif.</p>
          <ul className="mt-4 space-y-3 text-xs leading-5 text-[#596882]">
            <li className="flex items-center justify-between gap-3 border-b border-[#E2E8F0] pb-2.5">
              <span className="font-medium text-[#1C273C]">Sensor DrillDash (SLB + BH 1 &amp; 2)</span>
              <EvidenceBadge evidence="ACTUAL" showCounts={false} compact />
            </li>
            <li className="flex items-center justify-between gap-3 border-b border-[#E2E8F0] pb-2.5">
              <span className="font-medium text-[#1C273C]">Ekstraksi Kejadian NPT DDR (L1 &amp; L2)</span>
              <EvidenceBadge evidence="DERIVED" showCounts={false} compact />
            </li>
            <li className="flex items-center justify-between gap-3 border-b border-[#E2E8F0] pb-2.5">
              <span className="font-medium text-[#1C273C]">Evaluasi Silang LOWO &amp; 200 Circular Shift</span>
              <EvidenceBadge evidence="MODEL" showCounts={false} compact />
            </li>
            <li className="flex items-center justify-between gap-3">
              <span className="font-medium text-[#1C273C]">Simulasi Biaya &amp; Emisi (Scenario Lab)</span>
              <EvidenceBadge evidence="ILLUSTRATIVE" showCounts={false} compact />
            </li>
          </ul>
        </div>

        <div className="surface-card rounded-[10px] border border-[#E2E8F0] border-t-[3px] border-t-[#6F42C1] bg-white p-5 shadow-[0_1px_3px_rgba(28,39,60,0.05)] lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-[#1C273C]">Provenans Dataset &amp; Ringkasan Fitur</h2>
            <span className="mono rounded-md bg-[#F3EEFA] px-2.5 py-1 text-[11px] font-semibold text-[#6F42C1]">
              {(profile.n_normalized_sensor_points ?? 0).toLocaleString("id-ID")} menit ·{" "}
              {manifest?.n_evaluable_events ?? profile.n_evaluable_events ?? 0}/{profile.n_events} evaluable
            </span>
          </div>
          <p className="mt-1.5 text-xs text-[#596882]">
            Sumber sensor: <strong className="text-[#1C273C]">{(profile.stores_found ?? ["slb-geoservices", "bakerhughes-1", "bakerhughes-2"]).join(", ")}</strong> + Hugging Face{" "}
            <code className="mono text-[#007BFF]">bengsoon/volve_daily_drilling_report</code>
          </p>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {anchorCards.map(card => (
              <a
                key={card.title}
                href={card.href}
                className={`group flex items-center justify-between rounded-[10px] border border-[#E2E8F0] border-l-4 ${card.accent} bg-[#F8F9FA] p-3.5 no-underline transition hover:border-[#6F42C1]/40 hover:bg-white`}
              >
                <div>
                  <div className="text-xs font-semibold text-[#1C273C]">{card.title}</div>
                  <div className="mt-0.5 text-[11px] text-[#596882]">{card.desc}</div>
                </div>
                <ArrowDownRight size={15} className="shrink-0 text-[#596882] transition group-hover:text-[#6F42C1]" />
              </a>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
