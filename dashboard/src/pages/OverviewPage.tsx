import type { ReactNode } from "react";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ArrowDownRight, Database } from "lucide-react";
import { api } from "../lib/api";
import { chartColors, ECHARTS_PALETTE } from "../lib/chartTheme";
import { LeakageBars } from "../charts/LeakageBars";
import { SensorSmallMultiples } from "../charts/SensorSmallMultiples";
import { ChartCard } from "../components/ChartCard";
import { EChartBox } from "../components/EChartBox";
import { EvidenceBadge } from "../components/EvidenceBadge";
import { KpiCard } from "../components/KpiCard";
import { StateView } from "../components/StateView";

export function OverviewPage(): ReactNode {
  const [selectedWell, setSelectedWell] = useState("15-9-F-5");

  const profileQ = useQuery({ queryKey: ["profile"], queryFn: api.profile });
  const replayQ = useQuery({
    queryKey: ["replay", selectedWell],
    queryFn: () => api.replay(selectedWell),
    enabled: Boolean(selectedWell),
  });

  if (profileQ.isLoading) {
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

  const barRows = [
    { config: "LR_sensor", random10: 0.209, lowo: 0.160, prevalence: 0.139 },
    { config: "HGB_sensor", random10: 0.535, lowo: 0.158, prevalence: 0.139 },
    { config: "HGB_sensor_hist", random10: 0.578, lowo: 0.147, prevalence: 0.139 },
    { config: "HGB_sensor_hist_text", random10: 0.638, lowo: 0.177, prevalence: 0.139 },
  ];

  const donutData = [
    { name: "Other", value: 52 },
    { name: "Repair", value: 24 },
    { name: "Wait", value: 9 },
    { name: "Casing", value: 7 },
    { name: "Lainnya", value: 8 },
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
      {/* BARIS 1 — 4 Kartu KPI Utama */}
      <section id="section-kpi" aria-label="Ringkasan KPI Utama">
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-4">
          <KpiCard
            id="kpi-pr-lowo"
            accentHex="#6F42C1"
            iconType="model"
            title="Akurasi di Sumur Baru (PR-AUC LOWO)"
            description="Model HGB_sensor_hist horizon 360 mnt (π = 0.139)."
            value="0.147"
            evidence="MODEL"
            artifact="runs/*.json"
            definition="Luas di bawah kurva Precision-Recall saat satu sumur penuh ditahan sebagai data uji (Leave-One-Well-Out)."
            formula="PR-AUC(y_test, p_cal)"
          />
          <KpiCard
            id="kpi-leakage"
            accentHex="#007BFF"
            iconType="leakage"
            title="Penurunan Akurasi (Δ Kebocoran)"
            description="Selisih uji acak (0.578) vs sumur baru (0.147)."
            value="+0.431"
            evidence="MODEL"
            artifact="runs/*.json"
            definition="Mengukur optimisme palsu saat titik waktu berdekatan diacak ke latih dan uji."
            formula="PR-AUC(random10) - PR-AUC(LOWO)"
          />
          <KpiCard
            id="kpi-calibration"
            accentHex="#17A2B8"
            iconType="calibration"
            title="Kepercayaan Skor Risiko (BSS)"
            description="Brier Skill Score pasca-isotonik (ECE B=10)."
            value="-0.002"
            evidence="MODEL"
            artifact="calibration"
            definition="Skor > 0 lebih akurat daripada tebakan frekuensi dasar; <= 0 berarti kalibrasi tidak membantu."
            formula="1 - (Brier_model / Brier_climatology)"
          />
          <KpiCard
            id="kpi-dataset"
            accentHex="#00CCCC"
            iconType="data"
            title="Cakupan Data Aktual Volve"
            description="1.750 laporan DDR · 347 kejadian uji."
            value="10 sumur"
            unit="/ 765 NPT"
            evidence="ACTUAL"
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
            subtitle="Batang biru menunjukkan uji acak yang berisiko bocor; batang ungu menunjukkan akurasi jujur pada sumur baru."
            evidence="MODEL"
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
            accentHex="#007BFF"
            dataRows={donutData.map(d => ({ kategori: d.name, persentase: d.value }))}
          >
            {donutData.length ? (
              <EChartBox
                option={{
                  tooltip: { trigger: "item", formatter: "{b}: <strong>{c}%</strong>" },
                  legend: {
                    bottom: 0,
                    left: "center",
                    itemGap: 16,
                    width: "90%",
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
          <h2 className="text-base font-semibold text-[#1C273C]">Peta Status Bukti</h2>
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
              <EvidenceBadge evidence="ESTIMATE" showCounts={false} compact />
            </li>
          </ul>
        </div>

        <div className="surface-card rounded-[10px] border border-[#E2E8F0] border-t-[3px] border-t-[#6F42C1] bg-white p-5 shadow-[0_1px_3px_rgba(28,39,60,0.05)] lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-[#1C273C]">Provenans Dataset &amp; Ringkasan Fitur</h2>
            <span className="mono rounded-md bg-[#F3EEFA] px-2.5 py-1 text-[11px] font-semibold text-[#6F42C1]">
              1.577.970 menit · 347/765 evaluable
            </span>
          </div>
          <p className="mt-1.5 text-xs text-[#596882]">
            Sumber Data: Equinor Volve Open Dataset (Sensor Pengeboran &amp; Daily Drilling Reports)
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
