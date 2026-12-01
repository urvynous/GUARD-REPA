import type { ReactNode } from "react";
import { useState } from "react";
import { Clipboard } from "lucide-react";

export function notify(message: string): void {
  window.dispatchEvent(new CustomEvent<string>("guardrepa:toast", { detail: message }));
}

export function StateView({
  state,
  message,
  detail,
  commandText = "python -m guardrepa all",
}: {
  state: "loading" | "empty" | "error" | "unavailable";
  message?: string;
  detail?: string;
  commandText?: string;
}): ReactNode {
  const [copied, setCopied] = useState(false);

  if (state === "loading") {
    return (
      <div aria-label="Memuat data" className="grid gap-4 md:grid-cols-2">
        <div className="skeleton h-28 rounded-[10px] border border-[#E2E8F0]" />
        <div className="skeleton h-28 rounded-[10px] border border-[#E2E8F0]" />
        <div className="skeleton h-56 rounded-[10px] border border-[#E2E8F0] md:col-span-2" />
      </div>
    );
  }

  const title =
    state === "unavailable"
      ? "Data belum tersedia"
      : state === "error"
      ? "Data tidak dapat dibaca"
      : "Belum ada data";

  return (
    <section
      className={`surface-card rounded-[10px] border bg-white p-6 shadow-card ${
        state === "error" ? "border-red-300" : "border-[#E2E8F0]"
      }`}
    >
      <h2 className="text-base font-semibold text-[#1C273C]">{title}</h2>
      <p className="mt-1 text-[13px] leading-5 text-[#596882]">
        {message ??
          (state === "unavailable"
            ? "Jalankan pipeline untuk menghasilkan artefak dashboard."
            : "Tidak ada baris yang cocok dengan konteks saat ini.")}
      </p>
      {detail && (
        <pre className="mono mt-3 max-h-40 overflow-auto rounded-[8px] border border-red-200 bg-red-50 p-3 text-xs text-red-800">
          {detail}
        </pre>
      )}
      {state === "unavailable" && (
        <div className="no-print mt-4 flex flex-wrap items-center gap-2">
          <code className="mono rounded-[8px] border border-[#E2E8F0] bg-[#F8F9FA] px-3 py-2 text-xs text-[#6F42C1]">
            {commandText}
          </code>
          <button
            className="focus-ring control-button"
            onClick={() => {
              void navigator.clipboard
                .writeText(commandText)
                .then(() => {
                  setCopied(true);
                  notify("Perintah pipeline disalin");
                })
                .catch(err => notify(`Clipboard tidak tersedia: ${String(err)}`));
            }}
          >
            <Clipboard size={14} />
            {copied ? "Tersalin" : "Salin perintah"}
          </button>
        </div>
      )}
    </section>
  );
}
