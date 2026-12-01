export interface VerdictInput {
  lowoIncludesPrevalence: boolean;
  ciLowo: [number, number];
  prevalence: number;
  prAucLowo?: number;
  prAucRandom?: number;
  bss?: number | null;
}

export interface VerdictResult {
  status: "Tidak dapat dinyatakan andal" | "Memerlukan validasi tambahan" | "Layak dikaji lebih lanjut (eksperimental)";
  tone: "danger" | "warning" | "info";
  summary: string;
  leakageDelta: number | null;
}

export function verdict(input: VerdictInput): VerdictResult["status"] {
  if (input.lowoIncludesPrevalence && input.ciLowo[0] <= input.prevalence && input.ciLowo[1] >= input.prevalence) {
    return "Tidak dapat dinyatakan andal";
  }
  if ((input.bss !== undefined && input.bss !== null && input.bss <= 0) || (input.prAucLowo !== undefined && input.prAucLowo < 0.1)) {
    return "Tidak dapat dinyatakan andal";
  }
  return "Memerlukan validasi tambahan";
}

export function evaluateVerdict(input: VerdictInput): VerdictResult {
  const status = verdict(input);
  const delta =
    input.prAucRandom !== undefined && input.prAucLowo !== undefined
      ? Number((input.prAucRandom - input.prAucLowo).toFixed(4))
      : null;

  if (status === "Tidak dapat dinyatakan andal") {
    const reasons: string[] = [];
    if (input.ciLowo[0] <= input.prevalence && input.ciLowo[1] >= input.prevalence) {
      reasons.push("Interval kepercayaan 95% PR-AUC LOWO masih menyentuh garis prevalensi acak.");
    }
    if (input.bss !== undefined && input.bss !== null && input.bss <= 0) {
      reasons.push(`Brier Skill Score (${input.bss.toFixed(3)}) <= 0 sehingga kalibrasi lebih buruk daripada tebakan frekuensi dasar.`);
    }
    if (input.prAucLowo !== undefined && input.prAucLowo < 0.1) {
      reasons.push(`Akurasi di sumur baru (PR-AUC LOWO = ${input.prAucLowo.toFixed(3)}) masih terlalu rendah (< 0,10).`);
    }
    return {
      status,
      tone: "danger",
      summary: reasons.join(" ") || "Bukti pengujian pada sumur baru belum memenuhi batas keandalan.",
      leakageDelta: delta,
    };
  }

  if (delta !== null && delta > 0.15) {
    return {
      status: "Memerlukan validasi tambahan",
      tone: "warning",
      summary: `Terdeteksi penurunan akurasi signifikan antara pemisahan acak dan sumur baru (Δ kebocoran = ${delta.toFixed(3)} > 0,15), menandakan risiko model menghafal pola sumur latih. Seluruh label NPT otomatis juga menunggu tinjauan ahli.`,
      leakageDelta: delta,
    };
  }

  return {
    status: "Memerlukan validasi tambahan",
    tone: "info",
    summary: "Model menunjukkan sinyal di atas prevalensi pada uji sumur baru, namun label otomatis DDR masih berstatus belum ditinjau ahli dan harus diaudit sebelum kajian operasional.",
    leakageDelta: delta,
  };
}
