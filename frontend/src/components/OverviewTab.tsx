"use client";

import React, { useMemo } from "react";
import {
  AlertOctagon,
  ArrowRight,
  Flame,
  TrendingDown,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  CampaignAnalyticsItem,
  DrilldownDimension,
  KPIResponse,
  ProductAnalyticsItem,
} from "@/lib/api";
import { formatCompactINR, formatINR, formatPct } from "@/lib/format";

interface OverviewTabProps {
  kpis: KPIResponse | null;
  products: ProductAnalyticsItem[];
  campaigns: CampaignAnalyticsItem[];
  onDrilldown: (dimension: DrilldownDimension, value: string, label: string) => void;
}

interface WaterfallDatum {
  step: string;
  base: number;
  delta: number;
  displayValue: number;
  fill: string;
  isTotal?: boolean;
  drillDim?: DrilldownDimension;
  drillVal?: string;
}

export function OverviewTab({ kpis, products, campaigns, onDrilldown }: OverviewTabProps) {
  const waterfallData = useMemo<WaterfallDatum[]>(() => {
    if (!kpis) return [];
    const gross = kpis.gross_sales;
    const disc = kpis.total_discounts;
    const netBilled = gross - disc;
    const refundAndRto = Math.max(0, netBilled - kpis.net_sales);
    const netSales = kpis.net_sales;
    const cogs = kpis.total_cogs;
    const afterCogs = netSales - cogs;
    const logCost = kpis.logistics_cost;
    const contrib = kpis.estimated_contribution;

    return [
      {
        step: "Gross Sales",
        base: 0,
        delta: gross,
        displayValue: gross,
        fill: "#3b82f6",
        isTotal: true,
        drillDim: "status",
        drillVal: "Completed",
      },
      {
        step: "Discounts",
        base: Math.max(0, gross - disc),
        delta: disc,
        displayValue: -disc,
        fill: "#f59e0b",
        drillDim: "campaign",
        drillVal: "CAMP-04",
      },
      {
        step: "Refunds & RTO",
        base: Math.max(0, netBilled - refundAndRto),
        delta: refundAndRto,
        displayValue: -refundAndRto,
        fill: "#f43f5e",
        drillDim: "status",
        drillVal: "RTO_Failed",
      },
      {
        step: "Net Sales",
        base: 0,
        delta: netSales,
        displayValue: netSales,
        fill: "#6366f1",
        isTotal: true,
        drillDim: "status",
        drillVal: "Completed",
      },
      {
        step: "Adj. COGS",
        base: Math.max(0, afterCogs),
        delta: cogs,
        displayValue: -cogs,
        fill: "#64748b",
        drillDim: "status",
        drillVal: "Completed",
      },
      {
        step: "Logistics",
        base: Math.max(0, afterCogs - logCost),
        delta: logCost,
        displayValue: -logCost,
        fill: "#fb923c",
        drillDim: "status",
        drillVal: "Refunded",
      },
      {
        step: "Est. Contrib.",
        base: 0,
        delta: Math.max(0, contrib),
        displayValue: contrib,
        fill: contrib >= 0 ? "#10b981" : "#f43f5e",
        isTotal: true,
        drillDim: "status",
        drillVal: "Completed",
      },
    ];
  }, [kpis]);

  const categoryData = useMemo(() => {
    const map = new Map<
      string,
      { category: string; net_sales: number; estimated_contribution: number }
    >();
    for (const p of products) {
      const existing = map.get(p.category) ?? {
        category: p.category,
        net_sales: 0,
        estimated_contribution: 0,
      };
      existing.net_sales += p.net_sales;
      existing.estimated_contribution += p.estimated_contribution;
      map.set(p.category, existing);
    }
    return Array.from(map.values()).sort((a, b) => b.net_sales - a.net_sales);
  }, [products]);

  const trapCampaigns = useMemo(
    () => campaigns.filter((c) => c.is_leakage_trap),
    [campaigns]
  );
  const trapProducts = useMemo(
    () => products.filter((p) => p.is_leakage_trap),
    [products]
  );

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        {/* Revenue Leakage Waterfall / Bridge Chart */}
        <Card className="xl:col-span-7">
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <div>
                <CardTitle>Revenue Leakage Waterfall &amp; Margin Bridge</CardTitle>
                <CardDescription>
                  Gross Sales → Discounts → Refunds &amp; RTO Loss → Net Sales → COGS &amp; Logistics → Contribution
                </CardDescription>
              </div>
              <Badge variant="outline" className="font-mono text-[10px]">
                CLICK BAR TO DRILL DOWN
              </Badge>
            </div>
          </CardHeader>
          <CardContent className="h-[340px]">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={waterfallData} margin={{ top: 12, right: 16, left: 8, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
                <XAxis
                  dataKey="step"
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
                  formatter={(_val, _name, item) => {
                    const d = item?.payload as WaterfallDatum | undefined;
                    if (!d) return ["", ""];
                    return [formatINR(d.displayValue), d.step];
                  }}
                />
                <Bar dataKey="base" stackId="wf" fill="transparent" isAnimationActive={false} />
                <Bar
                  dataKey="delta"
                  stackId="wf"
                  radius={[4, 4, 4, 4]}
                  className="cursor-pointer"
                  onClick={(entry) => {
                    const d = entry as unknown as WaterfallDatum;
                    if (d?.drillDim && d?.drillVal) {
                      onDrilldown(d.drillDim, d.drillVal, `${d.step} Audit Evidence`);
                    }
                  }}
                >
                  {waterfallData.map((entry) => (
                    <Cell key={entry.step} fill={entry.fill} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Leakage Traps Alert Panel */}
        <Card className="border-rose-500/30 xl:col-span-5">
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Flame className="h-4 w-4 text-rose-500" />
                <CardTitle>High-Sales / Low-Contribution Leakage Traps</CardTitle>
              </div>
              <Badge variant="destructive" className="font-mono text-[10px]">
                {trapCampaigns.length + trapProducts.length} FLAGGED
              </Badge>
            </div>
            <CardDescription>
              Entities exceeding group median Net Sales with &lt;10% (or negative) contribution margin
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {trapCampaigns.map((c) => (
              <div
                key={c.campaign_id}
                className="flex flex-col justify-between gap-2 rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 sm:flex-row sm:items-center"
              >
                <div className="space-y-0.5">
                  <div className="flex items-center gap-2">
                    <Badge variant="destructive" className="font-mono text-[10px]">
                      CAMPAIGN TRAP
                    </Badge>
                    <span className="font-mono text-xs font-semibold text-foreground">
                      {c.campaign_id}
                    </span>
                    <span className="text-xs font-medium text-foreground">{c.campaign_name}</span>
                  </div>
                  <p className="font-mono text-[11px] text-muted-foreground tabular-nums">
                    Net Sales {formatCompactINR(c.net_sales)} · Burn {formatCompactINR(c.discount_burn)} ·
                    Contrib{" "}
                    <span className="font-semibold text-rose-400">
                      {formatINR(c.estimated_contribution)} ({formatPct(c.contribution_margin_pct)})
                    </span>
                  </p>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  className="shrink-0 border-rose-500/40 text-xs hover:bg-rose-500/20"
                  onClick={() =>
                    onDrilldown("campaign", c.campaign_id, `${c.campaign_id} — ${c.campaign_name}`)
                  }
                >
                  Inspect Orders
                  <ArrowRight className="h-3 w-3" />
                </Button>
              </div>
            ))}

            {trapProducts.map((p) => (
              <div
                key={p.product_id}
                className="flex flex-col justify-between gap-2 rounded-lg border border-border bg-background/70 p-3 sm:flex-row sm:items-center"
              >
                <div className="space-y-0.5">
                  <div className="flex items-center gap-2">
                    <AlertOctagon className="h-3.5 w-3.5 text-rose-400" />
                    <span className="font-mono text-xs font-semibold text-foreground">
                      {p.product_id}
                    </span>
                    <span className="text-xs font-medium text-foreground">{p.product_name}</span>
                    <Badge variant="outline" className="text-[10px]">
                      {p.category}
                    </Badge>
                  </div>
                  <p className="font-mono text-[11px] text-muted-foreground tabular-nums">
                    Net {formatCompactINR(p.net_sales)} · Return {formatPct(p.return_rate_pct)} · Contrib{" "}
                    <span className="font-semibold text-rose-400">
                      {formatINR(p.estimated_contribution)} ({formatPct(p.contribution_margin_pct)})
                    </span>
                  </p>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  className="shrink-0 text-xs"
                  onClick={() =>
                    onDrilldown("product", p.product_id, `${p.product_id} — ${p.product_name}`)
                  }
                >
                  Inspect
                  <ArrowRight className="h-3 w-3" />
                </Button>
              </div>
            ))}

            {trapCampaigns.length === 0 && trapProducts.length === 0 && (
              <div className="flex items-center gap-2 rounded-lg border border-border p-4 text-xs text-muted-foreground">
                <TrendingDown className="h-4 w-4" />
                No High-Sales / Low-Contribution leakage traps detected in current dataset.
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Category Profitability Comparison */}
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between gap-2">
            <div>
              <CardTitle>Category Profitability Comparison</CardTitle>
              <CardDescription>
                Net Reconciled Sales vs. Estimated Contribution across product categories (click any bar to audit orders)
              </CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent className="h-[300px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={categoryData} margin={{ top: 10, right: 20, left: 10, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" vertical={false} />
              <XAxis
                dataKey="category"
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
                formatter={(val, name) => [
                  formatINR(Number(val)),
                  name === "net_sales" ? "Net Sales" : "Estimated Contribution",
                ]}
              />
              <Legend
                formatter={(v) => (v === "net_sales" ? "Net Sales" : "Estimated Contribution")}
                wrapperStyle={{ fontSize: "12px" }}
              />
              <Bar
                dataKey="net_sales"
                fill="#3b82f6"
                radius={[4, 4, 0, 0]}
                className="cursor-pointer"
                onClick={(entry) => {
                  const cat = (entry as unknown as { category?: string })?.category;
                  if (cat) onDrilldown("category", cat, `Category Audit: ${cat}`);
                }}
              />
              <Bar
                dataKey="estimated_contribution"
                fill="#10b981"
                radius={[4, 4, 0, 0]}
                className="cursor-pointer"
                onClick={(entry) => {
                  const cat = (entry as unknown as { category?: string })?.category;
                  if (cat) onDrilldown("category", cat, `Category Audit: ${cat}`);
                }}
              />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>
    </div>
  );
}
