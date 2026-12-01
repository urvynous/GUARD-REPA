import type { ReactNode } from "react";
import { useState } from "react";
import {
  flexRender,
  getCoreRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  getSortedRowModel,
  useReactTable,
} from "@tanstack/react-table";
import type { ColumnDef, SortingState } from "@tanstack/react-table";
import { ChevronLeft, ChevronRight, FileDown, Search } from "lucide-react";
import { downloadRowsCsv } from "../lib/export";
import { notify } from "./StateView";

export type TableValue = string | number | boolean | null;
export type TableRow = Record<string, TableValue>;

export function DataTable({
  columns,
  rows,
  pageSizes = [10, 25, 50],
}: {
  columns?: string[];
  rows: TableRow[];
  pageSizes?: number[];
}): ReactNode {
  const columnDefs: ColumnDef<TableRow>[] = (columns ?? (rows[0] ? Object.keys(rows[0]) : [])).map(
    key => ({
      accessorKey: key,
      header: key.replace(/_/g, " "),
      cell: info => {
        const value = info.getValue();
        return (
          <span className={typeof value === "number" ? "mono text-[#1C273C]" : "text-[#1C273C]"}>
            {value === null || value === undefined ? "—" : String(value)}
          </span>
        );
      },
    }),
  );

  const [globalFilter, setGlobalFilter] = useState("");
  const [sorting, setSorting] = useState<SortingState>([]);

  const table = useReactTable({
    data: rows,
    columns: columnDefs,
    state: { globalFilter, sorting },
    onGlobalFilterChange: setGlobalFilter,
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    initialState: { pagination: { pageSize: pageSizes[0] ?? 10 } },
  });

  function exportFiltered(): void {
    const visibleColumns = table.getVisibleLeafColumns();
    const filteredRows = table.getFilteredRowModel().rows.map(row =>
      Object.fromEntries(visibleColumns.map(column => [column.id, row.getValue(column.id) as TableValue])),
    );
    downloadRowsCsv(filteredRows, "guardrepa-tabel.csv");
    notify("CSV tabel diekspor");
  }

  return (
    <div className="data-table rounded-[10px] border border-[#E2E8F0] bg-white p-4">
      <div className="no-print mb-3 flex flex-wrap items-center gap-2">
        <label className="relative min-w-[200px] flex-1">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-[#596882]" />
          <input
            className="focus-ring h-9 w-full rounded-[8px] border border-[#E2E8F0] bg-[#F8F9FA] pl-8 pr-3 text-xs text-[#1C273C]"
            placeholder="Cari baris..."
            value={globalFilter}
            onChange={event => setGlobalFilter(event.target.value)}
          />
        </label>
        <button className="focus-ring control-button" onClick={exportFiltered}>
          <FileDown size={14} />
          Ekspor CSV
        </button>
      </div>
      <div className="max-h-[45vh] overflow-auto rounded-[8px] border border-[#E2E8F0]">
        <table className="w-full border-collapse text-left text-xs">
          <thead className="sticky top-0 z-10 bg-[#F8F9FA]">
            {table.getHeaderGroups().map(group => (
              <tr key={group.id}>
                {group.headers.map(header => (
                  <th key={header.id} className="border-b border-[#E2E8F0] px-3 py-2.5 font-semibold uppercase tracking-wider text-[#596882]">
                    {header.isPlaceholder ? null : (
                      <button
                        className="focus-ring inline-flex items-center gap-1 hover:text-[#1C273C]"
                        onClick={header.column.getToggleSortingHandler()}
                      >
                        {flexRender(header.column.columnDef.header, header.getContext())}
                        {header.column.getIsSorted() === "asc" ? "↑" : header.column.getIsSorted() === "desc" ? "↓" : null}
                      </button>
                    )}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map(row => (
              <tr key={row.id} className="hover:bg-[#F8F9FA]">
                {row.getVisibleCells().map(cell => (
                  <td key={cell.id} className="border-b border-[#E2E8F0]/70 px-3 py-2">
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="no-print mt-3 flex flex-wrap items-center justify-between gap-2 text-xs text-[#596882]">
        <span>
          {table.getFilteredRowModel().rows.length.toLocaleString("id-ID")} baris · hal{" "}
          {table.getState().pagination.pageIndex + 1}/{Math.max(1, table.getPageCount())}
        </span>
        <div className="flex items-center gap-1.5">
          <button
            aria-label="Sebelumnya"
            className="focus-ring control-button !px-2"
            disabled={!table.getCanPreviousPage()}
            onClick={() => table.previousPage()}
          >
            <ChevronLeft size={14} />
          </button>
          <button
            aria-label="Berikutnya"
            className="focus-ring control-button !px-2"
            disabled={!table.getCanNextPage()}
            onClick={() => table.nextPage()}
          >
            <ChevronRight size={14} />
          </button>
        </div>
      </div>
    </div>
  );
}
