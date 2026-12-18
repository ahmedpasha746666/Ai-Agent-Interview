import { ChartLine, Table2 } from "lucide-react";
import { useState, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";

export const axisProps = {
  tick: { fill: "var(--muted-foreground)", fontSize: 12 },
  tickLine: false,
  axisLine: { stroke: "var(--border)" },
} as const;

export const gridProps = { stroke: "var(--border)", strokeWidth: 1 } as const;

export interface TableData {
  columns: string[];
  rows: (string | number)[][];
}

/** Chart panel with a table view of the same values. */
export function ChartCard({
  title,
  description,
  table,
  children,
  className,
  legend,
}: {
  title: string;
  description?: string;
  table: TableData;
  children: ReactNode;
  className?: string;
  legend?: { label: string; color: string }[];
}) {
  const [asTable, setAsTable] = useState(false);
  return (
    <Card className={className}>
      <CardHeader
        title={title}
        description={description}
        action={
          <Button
            variant="ghost"
            size="icon"
            className="size-9"
            aria-label={asTable ? `Show ${title} as a chart` : `Show ${title} as a table`}
            onClick={() => setAsTable((value) => !value)}
          >
            {asTable ? <ChartLine /> : <Table2 />}
          </Button>
        }
      />
      {asTable ? (
        <div className="max-h-80 overflow-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-left text-xs text-muted-foreground">
                {table.columns.map((column) => (
                  <th key={column} scope="col" className="py-2 pr-4 font-medium">
                    {column}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {table.rows.map((row, index) => (
                <tr key={index} className="border-b border-border/60">
                  {row.map((cell, column) => (
                    <td key={column} className="py-2 pr-4 tabular-nums">
                      {cell}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <>
          {legend && (
            <ul className="mb-3 flex flex-wrap gap-4 text-xs text-muted-foreground">
              {legend.map((item) => (
                <li key={item.label} className="flex items-center gap-2">
                  <span aria-hidden className="size-2.5 rounded-sm" style={{ background: item.color }} />
                  {item.label}
                </li>
              ))}
            </ul>
          )}
          {children}
        </>
      )}
    </Card>
  );
}

export function TooltipBox({ title, rows }: { title: string; rows: { label: string; value: string; color?: string }[] }) {
  return (
    <div className="max-w-64 rounded-lg border border-border bg-popover px-3 py-2 text-xs text-popover-foreground shadow-xl">
      <p className="mb-1 font-medium">{title}</p>
      {rows.map((row) => (
        <p key={row.label} className="flex items-center justify-between gap-4 text-muted-foreground">
          <span className="flex items-center gap-1.5">
            {row.color && <span aria-hidden className="size-2 rounded-sm" style={{ background: row.color }} />}
            {row.label}
          </span>
          <span className="font-medium text-foreground tabular-nums">{row.value}</span>
        </p>
      ))}
    </div>
  );
}
