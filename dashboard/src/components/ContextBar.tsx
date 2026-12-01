import type { ReactNode } from "react";
import { useEffect, useState } from "react";
import { Clipboard, Printer, RotateCcw } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { api } from "../lib/api";
import { useContextStore } from "../store/context";
import { notify } from "./StateView";

const command = "python -m guardrepa all";

export function ContextBar(): ReactNode {
  const { run, horizon, config, well, setField, syncFromUrl } = useContextStore();
  const [labelRule, setLabelRule] = useState("L2_paper_plus_text");
  const [copied, setCopied] = useState(false);

  const { data: runsData } = useQuery({
    queryKey: ["runs-index"],
    queryFn: api.runsIndex,
    retry: false,
  });

  useEffect(() => {
    syncFromUrl();
    window.addEventListener("popstate", syncFromUrl);
    return () => window.removeEventListener("popstate", syncFromUrl);
  }, [syncFromUrl]);

  async function copyReproduction(): Promise<void> {
    try {
      await navigator.clipboard.writeText(command);
      setCopied(true);
      notify("Perintah reproduksi disalin");
      window.setTimeout(() => setCopied(false), 1800);
    } catch (error) {
      notify(`Clipboard tidak tersedia: ${error instanceof Error ? error.message : "kesalahan"}`);
    }
  }

  function resetFilters(): void {
    setField("run", "");
    setField("horizon", "");
    setField("config", "");
    setField("well", "");
    setLabelRule("L2_paper_plus_text");
    notify("Filter konteks direset");
  }

  const hasActiveFilter = Boolean(run || horizon || config || well || labelRule !== "L2_paper_plus_text");
  const runIds = Array.from(new Set(runsData?.runs.map(r => r.run_id) ?? []));
  const horizons = Array.from(new Set(runsData?.runs.map(r => r.horizon) ?? [])).sort((a, b) => a - b);
  const configs = Array.from(new Set(runsData?.runs.map(r => r.config) ?? [])).sort();

  return (
    <div className="context-bar no-print flex flex-wrap items-center gap-2">
      <HeaderSelect
        label="Run"
        value={run}
        options={[["", "Semua Run"], ...runIds.slice(0, 24).map(id => [id, id] as [string, string])]}
        disabled={!runsData}
        onChange={val => setField("run", val)}
      />
      <HeaderSelect
        label="Horizon"
        value={horizon}
        options={[["", "360 mnt (Default)"], ...horizons.map(h => [String(h), `${h} menit`] as [string, string])]}
        disabled={!runsData}
        onChange={val => setField("horizon", val)}
      />
      <HeaderSelect
        label="Konfigurasi"
        value={config}
        options={[["", "Semua Model"], ...configs.map(c => [c, c] as [string, string])]}
        disabled={!runsData}
        onChange={val => setField("config", val)}
      />
      <HeaderSelect
        label="Aturan Label"
        value={labelRule}
        options={[
          ["L2_paper_plus_text", "L2 (Kode + Teks)"],
          ["L1_paper", "L1 (Kode NPT)"],
        ]}
        onChange={val => {
          setLabelRule(val);
          window.dispatchEvent(new CustomEvent("guardrepa:label-rule", { detail: val }));
        }}
      />

      {hasActiveFilter && (
        <button
          className="focus-ring control-button !h-8"
          onClick={resetFilters}
          title="Reset semua filter"
        >
          <RotateCcw size={13} />
          Reset
        </button>
      )}

      <button
        className="focus-ring control-button !h-8"
        onClick={() => window.print()}
        title="Ekspor / Cetak halaman sebagai PDF"
      >
        <Printer size={13} />
        Export PDF
      </button>

      <button
        className="focus-ring inline-flex h-8 items-center gap-1.5 whitespace-nowrap rounded-[8px] bg-[#6F42C1] px-3 text-xs font-semibold text-white transition hover:bg-[#5A32A3]"
        onClick={() => void copyReproduction()}
      >
        <Clipboard size={13} />
        {copied ? "Tersalin" : "Salin Pipeline"}
      </button>
    </div>
  );
}

function HeaderSelect({
  label,
  value,
  options,
  disabled = false,
  onChange,
}: {
  label: string;
  value: string;
  options: Array<[string, string]>;
  disabled?: boolean;
  onChange: (value: string) => void;
}): ReactNode {
  return (
    <label className="flex items-center gap-1.5 text-[11px] font-medium text-[#596882]">
      <span className="hidden sm:inline">{label}:</span>
      <select
        aria-label={label}
        disabled={disabled}
        className="focus-ring h-8 max-w-[148px] rounded-[8px] border border-[#E2E8F0] bg-[#F8F9FA] px-2 text-xs font-medium text-[#1C273C] disabled:cursor-not-allowed disabled:opacity-60"
        value={value}
        onChange={event => onChange(event.target.value)}
      >
        {options.map(([key, text]) => (
          <option value={key} key={key}>
            {text}
          </option>
        ))}
      </select>
    </label>
  );
}
