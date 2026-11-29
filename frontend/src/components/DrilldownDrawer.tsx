"use client";

import React, { useEffect, useState } from "react";
import { FileSearch, Loader2, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { DrilldownDimension, DrilldownResponse, fetchDrilldown } from "@/lib/api";
import { formatINR, formatNumber, formatPct } from "@/lib/format";

export interface DrilldownTarget {
  dimension: DrilldownDimension;
  value: string;
  label: string;
}

interface DrilldownDrawerProps {
  target: DrilldownTarget | null;
  onClose: () => void;
}

function getStatusBadgeVariant(status: string): "success" | "destructive" | "warning" | "secondary" {
  if (status === "Completed" || status === "Delivered") return "success";
  if (status === "RTO_Failed" || status === "Cancelled" || status === "Refunded") return "destructive";
  if (status === "Partially_Refunded") return "warning";
  return "secondary";
}

export function DrilldownDrawer({ target, onClose }: DrilldownDrawerProps) {
  const [data, setData] = useState<DrilldownResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!target) {
      setData(null);
      return;
    }
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetchDrilldown({ dimension: target.dimension, value: target.value, limit: 100 })
      .then((res) => {
        if (!cancelled) setData(res);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load audit rows");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [target]);

  if (!target) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-xs">
      <div className="flex h-full w-full max-w-5xl flex-col border-l border-border bg-card shadow-2xl">
        <div className="flex items-center justify-between border-b border-border px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-primary/30 bg-primary/10 text-primary">
              <FileSearch className="h-4 w-4" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-sm font-semibold text-foreground">{target.label}</h2>
                <Badge variant="outline" className="font-mono text-[10px]">
                  {target.dimension}={target.value}
                </Badge>
              </div>
              <p className="text-xs text-muted-foreground">
                {data
                  ? `Showing ${formatNumber(data.items.length)} of ${formatNumber(data.total)} reconciled orders (audit evidence)`
                  : "Fetching reconciled order-level audit trail..."}
              </p>
            </div>
          </div>
          <Button variant="ghost" size="icon" onClick={onClose} aria-label="Close drilldown drawer">
            <X className="h-4 w-4" />
          </Button>
        </div>

        <div className="flex-1 overflow-auto p-5">
          {loading && (
            <div className="flex h-48 items-center justify-center gap-2 text-xs text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin text-primary" />
              Loading order-level evidence from DuckDB...
            </div>
          )}

          {error && (
            <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-4 text-xs text-rose-400">
              {error}
            </div>
          )}

          {!loading && !error && data && (
            <div className="rounded-lg border border-border">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Order ID</TableHead>
                    <TableHead>Date &amp; Customer</TableHead>
                    <TableHead>Original vs Reconciled</TableHead>
                    <TableHead className="text-right">Gross</TableHead>
                    <TableHead className="text-right">Discounts</TableHead>
                    <TableHead className="text-right">Refund</TableHead>
                    <TableHead className="text-right">Net Sales</TableHead>
                    <TableHead className="text-right">COGS</TableHead>
                    <TableHead className="text-right">Logistics</TableHead>
                    <TableHead className="text-right">Contrib.</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {data.items.map((row) => (
                    <TableRow key={row.order_id}>
                      <TableCell className="font-mono font-semibold text-foreground whitespace-nowrap">
                        <div>{row.order_id}</div>
                        {row.campaign_id && (
                          <span className="text-[10px] font-normal text-muted-foreground">
                            {row.campaign_id}
                          </span>
                        )}
                      </TableCell>
                      <TableCell>
                        <div className="font-medium text-foreground whitespace-nowrap">
                          {row.customer_name}
                        </div>
                        <div className="font-mono text-[10px] text-muted-foreground">
                          {row.order_date.slice(0, 10)} · {row.segment} ({row.signup_cohort})
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="flex flex-wrap items-center gap-1">
                          <span className="font-mono text-[10px] text-muted-foreground">
                            {row.order_status}/{row.delivery_status} →
                          </span>
                          <Badge
                            variant={getStatusBadgeVariant(row.reconciled_status)}
                            className="font-mono text-[10px]"
                          >
                            {row.reconciled_status}
                          </Badge>
                        </div>
                      </TableCell>
                      <TableCell className="text-right font-mono tabular-nums">
                        {formatINR(row.gross_sales)}
                      </TableCell>
                      <TableCell className="text-right font-mono tabular-nums text-amber-500">
                        -{formatINR(row.total_discounts)}
                      </TableCell>
                      <TableCell className="text-right font-mono tabular-nums text-rose-400">
                        {row.allocated_refund > 0 ? `-${formatINR(row.allocated_refund)}` : "₹0.00"}
                      </TableCell>
                      <TableCell className="text-right font-mono font-medium tabular-nums">
                        {formatINR(row.net_sales)}
                      </TableCell>
                      <TableCell className="text-right font-mono tabular-nums text-muted-foreground">
                        {formatINR(row.adjusted_cogs)}
                      </TableCell>
                      <TableCell className="text-right font-mono tabular-nums text-muted-foreground">
                        {formatINR(row.logistics_cost)}
                      </TableCell>
                      <TableCell
                        className={`text-right font-mono font-semibold tabular-nums whitespace-nowrap ${
                          row.estimated_contribution < 0 ? "text-rose-400" : "text-emerald-400"
                        }`}
                      >
                        <div>{formatINR(row.estimated_contribution)}</div>
                        <div className="text-[10px] font-normal text-muted-foreground">
                          {formatPct(row.contribution_margin_pct)}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                  {data.items.length === 0 && (
                    <TableRow>
                      <TableCell colSpan={10} className="py-10 text-center text-muted-foreground">
                        No matching orders found for this filter.
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
