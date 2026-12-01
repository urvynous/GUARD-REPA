export type ExportValue = string | number | boolean | null | undefined;
export type ExportRow = Record<string, ExportValue>;

export function downloadRowsCsv(rows: ExportRow[], filename: string): void {
  const columns = rows.length ? Object.keys(rows[0]) : [];
  const escape = (value: ExportValue): string => `"${String(value ?? "").replace(/"/g, '""')}"`;
  const csv = [
    columns.map(escape).join(","),
    ...rows.map(row => columns.map(column => escape(row[column])).join(",")),
  ].join("\r\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename.toLowerCase().replace(/[^a-z0-9._-]+/g, "-");
  anchor.click();
  URL.revokeObjectURL(url);
}

export function downloadJsonFile(data: unknown, filename: string): void {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: "application/json;charset=utf-8" }),
  );
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function downloadChartCanvasPng(container: HTMLElement | null, title: string): boolean {
  const canvas = container?.querySelector<HTMLCanvasElement>("canvas");
  if (!canvas) return false;
  const anchor = document.createElement("a");
  anchor.href = canvas.toDataURL("image/png");
  anchor.download = `${title.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.png`;
  anchor.click();
  return true;
}
