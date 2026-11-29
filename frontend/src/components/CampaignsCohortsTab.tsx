"use client";

import React, { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  CampaignAnalyticsItem,
  CohortAnalyticsItem,
  DrilldownDimension,
} from "@/lib/api";
import { formatCompactINR, formatINR, formatNumber, formatPct } from "@/lib/format";

interface CampaignsCohortsTabProps {
  campaigns: CampaignAnalyticsItem[];
  cohorts: CohortAnalyticsItem[];
  onDrilldown: (dimension: DrilldownDimension, value: string, label: string) => void;
}

const SEGMENTS = ["ALL", "VIP", "Regular", "New", "At-Risk"];

export function CampaignsCohortsTab({
  campaigns,
  cohorts,
  onDrilldown,
}: CampaignsCohortsTabProps) {
  const [segmentFilter, setSegmentFilter] = useState("ALL");

  const filteredCohorts = useMemo(() => {
    if (segmentFilter === "ALL") return cohorts;
    return cohorts.filter((c) => c.segment === segmentFilter);
  }, [cohorts, segmentFilter]);

  const segmentSummary = useMemo(() => {
    const map = new Map<
      string,
      {
        segment: string;
        customers: number;
        orders: number;
        net_sales: number;
        estimated_contribution: number;
      }
    >();
    for (const c of cohorts) {
      const existing = map.get(c.segment) ?? {
        segment: c.segment,
        customers: 0,
        orders: 0,
        net_sales: 0,
        estimated_contribution: 0,
      };
      existing.customers += c.customer_count;
      existing.orders += c.order_count;
      existing.net_sales += c.net_sales;
      existing.estimated_contribution += c.estimated_contribution;
      map.set(c.segment, existing);
    }
    return Array.from(map.values());
  }, [cohorts]);

  return (
    <div className="space-y-5">
      {/* Campaign ROI & Discount Burn Chart */}
      <Card>
        <CardHeader>
          <CardTitle>Campaign ROI &amp; Promotional Discount Burn</CardTitle>
          <CardDescription>
            Net Sales vs. Discount Burn vs. Estimated Contribution per campaign (click any bar or row to inspect orders)
          </CardDescription>
        </CardHeader>
        <CardContent className="h-[300px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={campaigns} margin={{ top: 10, right: 20, left: 10, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
              <XAxis
                dataKey="campaign_id"
                tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }}
                axisLine={{ stroke: "hsl(var(--border))" }}
                tickLine={false}
              />
              <YAxis
                tickFormatter={(v) => formatCompactINR(Number(v))}
                tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
                width={74}
              />
              <Tooltip
                cursor={{ fill: "hsl(var(--muted)/0.35)" }}
                contentStyle={{
                  backgroundColor: "hsl(var(--card))",
                  borderColor: "hsl(var(--border))",
                  borderRadius: "8px",
                  fontSize: "12px",
                }}
                formatter={(val, name) => {
                  const labels: Record<string, string> = {
                    net_sales: "Net Sales",
                    discount_burn: "Discount Burn",
                    estimated_contribution: "Est. Contribution",
                  };
                  return [formatINR(Number(val)), labels[String(name)] ?? String(name)];
                }}
              />
              <Legend
                formatter={(v) =>
                  v === "net_sales"
                    ? "Net Sales"
                    : v === "discount_burn"
                      ? "Discount Burn"
                      : "Est. Contribution"
                }
                wrapperStyle={{ fontSize: "12px" }}
              />
              <Bar
                dataKey="net_sales"
                fill="#3b82f6"
                radius={[4, 4, 0, 0]}
                className="cursor-pointer"
                onClick={(entry) => {
                  const c = entry as unknown as CampaignAnalyticsItem;
                  if (c?.campaign_id) {
                    onDrilldown("campaign", c.campaign_id, `${c.campaign_id} — ${c.campaign_name}`);
                  }
                }}
              />
              <Bar
                dataKey="discount_burn"
                fill="#f59e0b"
                radius={[4, 4, 0, 0]}
                className="cursor-pointer"
                onClick={(entry) => {
                  const c = entry as unknown as CampaignAnalyticsItem;
                  if (c?.campaign_id) {
                    onDrilldown("campaign", c.campaign_id, `${c.campaign_id} — ${c.campaign_name}`);
                  }
                }}
              />
              <Bar
                dataKey="estimated_contribution"
                fill="#10b981"
                radius={[4, 4, 0, 0]}
                className="cursor-pointer"
                onClick={(entry) => {
                  const c = entry as unknown as CampaignAnalyticsItem;
                  if (c?.campaign_id) {
                    onDrilldown("campaign", c.campaign_id, `${c.campaign_id} — ${c.campaign_name}`);
                  }
                }}
              />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Ranked Campaign Table */}
      <Card>
        <CardHeader>
          <CardTitle>Campaign Reconciliation Ledger</CardTitle>
          <CardDescription>
            Identifies high-revenue promo campaigns eroding contribution margin via stacked discounts &amp; returns
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="rounded-lg border border-border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Campaign</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead className="text-right">Orders</TableHead>
                  <TableHead className="text-right">Gross Sales</TableHead>
                  <TableHead className="text-right">Discount Burn</TableHead>
                  <TableHead className="text-right">Net Sales</TableHead>
                  <TableHead className="text-right">Return %</TableHead>
                  <TableHead className="text-right">Est. Contrib.</TableHead>
                  <TableHead className="text-right">Margin %</TableHead>
                  <TableHead className="text-right">ROI %</TableHead>
                  <TableHead>Flag</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {campaigns.map((c) => (
                  <TableRow
                    key={c.campaign_id}
                    onClick={() =>
                      onDrilldown("campaign", c.campaign_id, `${c.campaign_id} — ${c.campaign_name}`)
                    }
                    className={`cursor-pointer ${c.is_leakage_trap ? "bg-rose-500/10 hover:bg-rose-500/15" : ""}`}
                  >
                    <TableCell className="whitespace-nowrap">
                      <span className="font-mono font-semibold text-foreground">{c.campaign_id}</span>
                      <span className="ml-2 text-foreground">{c.campaign_name}</span>
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline" className="text-[10px]">
                        {c.discount_type}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums">
                      {formatNumber(c.order_count)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums">
                      {formatINR(c.gross_sales, 0)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums text-amber-500">
                      -{formatINR(c.discount_burn, 0)}
                    </TableCell>
                    <TableCell className="text-right font-mono font-medium tabular-nums">
                      {formatINR(c.net_sales, 0)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums">
                      <span className={c.return_rate_pct > 30 ? "text-rose-400 font-semibold" : ""}>
                        {formatPct(c.return_rate_pct)}
                      </span>
                    </TableCell>
                    <TableCell
                      className={`text-right font-mono font-semibold tabular-nums ${
                        c.estimated_contribution < 0 ? "text-rose-400" : "text-emerald-400"
                      }`}
                    >
                      {formatINR(c.estimated_contribution, 0)}
                    </TableCell>
                    <TableCell
                      className={`text-right font-mono font-semibold tabular-nums ${
                        c.contribution_margin_pct < 10 ? "text-rose-400" : "text-emerald-400"
                      }`}
                    >
                      {formatPct(c.contribution_margin_pct)}
                    </TableCell>
                    <TableCell
                      className={`text-right font-mono tabular-nums ${
                        c.roi_pct < 0 ? "text-rose-400" : "text-muted-foreground"
                      }`}
                    >
                      {formatPct(c.roi_pct)}
                    </TableCell>
                    <TableCell>
                      {c.is_leakage_trap ? (
                        <Badge variant="destructive" className="font-mono text-[10px]">
                          Leakage Trap
                        </Badge>
                      ) : (
                        <Badge variant="success" className="font-mono text-[10px]">
                          Healthy
                        </Badge>
                      )}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>

      {/* Customer Segment & Acquisition Cohort Analysis */}
      <Card>
        <CardHeader>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <CardTitle>Customer Segment &amp; Acquisition Cohort Profitability</CardTitle>
              <CardDescription>
                2024-Q1 through 2026-Q3 cohorts segmented by VIP, Regular, New, and At-Risk · Click any row or segment card to drill down
              </CardDescription>
            </div>
            <div className="flex flex-wrap gap-1">
              {SEGMENTS.map((seg) => (
                <button
                  key={seg}
                  type="button"
                  onClick={() => setSegmentFilter(seg)}
                  className={`rounded-md border px-2.5 py-1 text-[11px] font-medium transition-colors ${
                    segmentFilter === seg
                      ? "border-primary bg-primary/15 text-primary"
                      : "border-border bg-background text-muted-foreground hover:text-foreground"
                  }`}
                >
                  {seg}
                </button>
              ))}
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {segmentSummary.map((s) => (
              <button
                key={s.segment}
                type="button"
                onClick={() => onDrilldown("segment", s.segment, `Segment Audit: ${s.segment}`)}
                className="rounded-lg border border-border bg-background/60 p-3.5 text-left transition-colors hover:border-primary/50 hover:bg-accent/40"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-foreground">{s.segment}</span>
                  <Badge variant="outline" className="font-mono text-[10px]">
                    {formatNumber(s.orders)} orders
                  </Badge>
                </div>
                <div className="mt-2 font-mono text-base font-bold text-foreground tabular-nums">
                  {formatCompactINR(s.net_sales)}
                </div>
                <div className="mt-1 font-mono text-[11px] text-emerald-400 tabular-nums">
                  Contrib: {formatCompactINR(s.estimated_contribution)}
                </div>
              </button>
            ))}
          </div>

          <div className="rounded-lg border border-border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Cohort</TableHead>
                  <TableHead>Segment</TableHead>
                  <TableHead className="text-right">Customers</TableHead>
                  <TableHead className="text-right">Orders</TableHead>
                  <TableHead className="text-right">Gross Sales</TableHead>
                  <TableHead className="text-right">Discounts</TableHead>
                  <TableHead className="text-right">Refunds</TableHead>
                  <TableHead className="text-right">Net Sales</TableHead>
                  <TableHead className="text-right">Return %</TableHead>
                  <TableHead className="text-right">Est. Contrib.</TableHead>
                  <TableHead className="text-right">Margin %</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredCohorts.map((c) => (
                  <TableRow
                    key={c.cohort_key}
                    onClick={() =>
                      onDrilldown("cohort", c.cohort_key, `Cohort Audit: ${c.cohort_key}`)
                    }
                    className="cursor-pointer"
                  >
                    <TableCell className="font-mono font-semibold text-foreground">
                      {c.signup_cohort}
                    </TableCell>
                    <TableCell>
                      <Badge variant="outline" className="text-[10px]">
                        {c.segment}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums">
                      {formatNumber(c.customer_count)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums">
                      {formatNumber(c.order_count)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums">
                      {formatINR(c.gross_sales, 0)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums text-amber-500">
                      -{formatINR(c.total_discounts, 0)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums text-rose-400">
                      -{formatINR(c.total_refunds, 0)}
                    </TableCell>
                    <TableCell className="text-right font-mono font-medium tabular-nums">
                      {formatINR(c.net_sales, 0)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums">
                      {formatPct(c.return_rate_pct)}
                    </TableCell>
                    <TableCell
                      className={`text-right font-mono font-semibold tabular-nums ${
                        c.estimated_contribution < 0 ? "text-rose-400" : "text-emerald-400"
                      }`}
                    >
                      {formatINR(c.estimated_contribution, 0)}
                    </TableCell>
                    <TableCell
                      className={`text-right font-mono font-semibold tabular-nums ${
                        c.contribution_margin_pct < 10 ? "text-rose-400" : "text-emerald-400"
                      }`}
                    >
                      {formatPct(c.contribution_margin_pct)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
