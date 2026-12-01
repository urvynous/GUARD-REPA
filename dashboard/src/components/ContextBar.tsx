import type { ReactNode } from "react";
import { useEffect } from "react";
import { Printer } from "lucide-react";
import { useContextStore } from "../store/context";

export function ContextBar(): ReactNode {
  const { syncFromUrl } = useContextStore();

  useEffect(() => {
    syncFromUrl();
    window.addEventListener("popstate", syncFromUrl);
    return () => window.removeEventListener("popstate", syncFromUrl);
  }, [syncFromUrl]);

  return (
    <div className="context-bar no-print flex flex-wrap items-center gap-2">
      <button
        className="focus-ring control-button !h-8"
        onClick={() => window.print()}
        title="Ekspor / Cetak halaman sebagai PDF"
      >
        <Printer size={13} />
        Export PDF
      </button>
    </div>
  );
}
