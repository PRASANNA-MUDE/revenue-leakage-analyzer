"use client";

import React, { useMemo, useState } from "react";
import { ArrowUpDown, Flame, Search } from "lucide-react";
import {
  CartesianGrid,
  Cell,
  ReferenceArea,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { DrilldownDimension, ProductAnalyticsItem } from "@/lib/api";
import { formatCompactINR, formatINR, formatNumber, formatPct } from "@/lib/format";

interface ProductsTabProps {
  products: ProductAnalyticsItem[];
  onDrilldown: (dimension: DrilldownDimension, value: string, label: string) => void;
}

type SortKey =
  | "net_sales"
  | "estimated_contribution"
  | "contribution_margin_pct"
  | "return_rate_pct"
  | "units_sold";

const CATEGORIES = ["ALL", "Electronics", "Apparel", "Home & Kitchen", "Beauty", "Accessories"];

export function ProductsTab({ products, onDrilldown }: ProductsTabProps) {
  const [search, setSearch] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("ALL");
  const [trapsOnly, setTrapsOnly] = useState(false);
  const [sortKey, setSortKey] = useState<SortKey>("net_sales");
  const [sortAsc, setSortAsc] = useState(false);

  const { medianNetSales, maxNetSales, minMargin } = useMemo(() => {
    if (products.length === 0) {
      return { medianNetSales: 0, maxNetSales: 100000, minMargin: -50 };
    }
    const sorted = [...products].map((p) => p.net_sales).sort((a, b) => a - b);
    const mid = Math.floor(sorted.length / 2);
    const med =
      sorted.length % 2 === 1 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
    const maxS = Math.max(...sorted);
    const minM = Math.min(...products.map((p) => p.contribution_margin_pct), -10);
    return { medianNetSales: med, maxNetSales: maxS * 1.08, minMargin: Math.floor(minM - 5) };
  }, [products]);

  const filteredProducts = useMemo(() => {
    const q = search.trim().toLowerCase();
    return products
      .filter((p) => {
        if (selectedCategory !== "ALL" && p.category !== selectedCategory) return false;
        if (trapsOnly && !p.is_leakage_trap) return false;
        if (
          q &&
          !p.product_id.toLowerCase().includes(q) &&
          !p.product_name.toLowerCase().includes(q) &&
          !p.category.toLowerCase().includes(q)
        ) {
          return false;
        }
        return true;
      })
      .sort((a, b) => {
        const diff = a[sortKey] - b[sortKey];
        return sortAsc ? diff : -diff;
      });
  }, [products, search, selectedCategory, trapsOnly, sortKey, sortAsc]);

  const toggleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortAsc(!sortAsc);
    } else {
      setSortKey(key);
      setSortAsc(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* Quadrant Scatter Plot */}
      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <CardTitle>High-Sales / Low-Contribution Matrix (60 SKUs)</CardTitle>
              <CardDescription>
                X-axis = Net Sales · Y-axis = Contribution Margin % · Dashed thresholds at Median Net Sales (
                {formatCompactINR(medianNetSales)}) &amp; 10% Margin
              </CardDescription>
            </div>
            <div className="flex items-center gap-3 text-[11px]">
              <span className="flex items-center gap-1.5 text-rose-400">
                <span className="h-2.5 w-2.5 rounded-full bg-rose-500" />
                Leakage Trap Quadrant
              </span>
              <span className="flex items-center gap-1.5 text-emerald-400">
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
                Healthy / Low-Risk SKUs
              </span>
            </div>
          </div>
        </CardHeader>
        <CardContent className="h-[340px]">
          <ResponsiveContainer width="100%" height="100%">
            <ScatterChart margin={{ top: 14, right: 24, bottom: 16, left: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
              <XAxis
                type="number"
                dataKey="net_sales"
                name="Net Sales"
                domain={[0, maxNetSales]}
                tickFormatter={(v) => formatCompactINR(Number(v))}
                tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }}
              />
              <YAxis
                type="number"
                dataKey="contribution_margin_pct"
                name="Margin %"
                domain={[minMargin, 70]}
                tickFormatter={(v) => `${v}%`}
                tick={{ fill: "hsl(var(--muted-foreground))", fontSize: 11 }}
                width={52}
              />
              <ZAxis type="number" dataKey="units_sold" range={[50, 260]} />
              <ReferenceArea
                x1={medianNetSales}
                x2={maxNetSales}
                y1={minMargin}
                y2={10}
                fill="#f43f5e"
                fillOpacity={0.08}
              />
              <ReferenceLine
                x={medianNetSales}
                stroke="#94a3b8"
                strokeDasharray="4 4"
                label={{
                  value: "Median Net Sales",
                  position: "top",
                  fill: "hsl(var(--muted-foreground))",
                  fontSize: 10,
                }}
              />
              <ReferenceLine
                y={10}
                stroke="#f59e0b"
                strokeDasharray="4 4"
                label={{
                  value: "10% Margin Threshold",
                  position: "insideTopLeft",
                  fill: "#f59e0b",
                  fontSize: 10,
                }}
              />
              <Tooltip
                cursor={{ strokeDasharray: "3 3" }}
                contentStyle={{
                  backgroundColor: "hsl(var(--card))",
                  borderColor: "hsl(var(--border))",
                  borderRadius: "8px",
                  fontSize: "12px",
                }}
                content={({ active, payload }) => {
                  if (!active || !payload?.length) return null;
                  const p = payload[0].payload as ProductAnalyticsItem;
                  return (
                    <div className="rounded-lg border border-border bg-card p-3 text-xs shadow-lg">
                      <div className="flex items-center gap-2 font-semibold text-foreground">
                        <span className="font-mono">{p.product_id}</span>
                        <span>{p.product_name}</span>
                      </div>
                      <div className="mt-1 space-y-0.5 font-mono text-[11px] text-muted-foreground">
                        <div>Net Sales: {formatINR(p.net_sales)}</div>
                        <div>
                          Est. Contrib: {formatINR(p.estimated_contribution)} ({formatPct(p.contribution_margin_pct)})
                        </div>
                        <div>Return Rate: {formatPct(p.return_rate_pct)} · Units: {p.units_sold}</div>
                      </div>
                    </div>
                  );
                }}
              />
              <Scatter
                data={products}
                className="cursor-pointer"
                onClick={(entry) => {
                  const p = entry as unknown as ProductAnalyticsItem;
                  if (p?.product_id) {
                    onDrilldown("product", p.product_id, `${p.product_id} — ${p.product_name}`);
                  }
                }}
              >
                {products.map((p) => (
                  <Cell
                    key={p.product_id}
                    fill={p.is_leakage_trap ? "#f43f5e" : p.contribution_margin_pct < 20 ? "#f59e0b" : "#10b981"}
                  />
                ))}
              </Scatter>
            </ScatterChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      {/* Ranked Product Table */}
      <Card>
        <CardHeader>
          <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <CardTitle>Ranked SKU Profitability Ledger</CardTitle>
              <CardDescription>
                Showing {formatNumber(filteredProducts.length)} of {formatNumber(products.length)} SKUs · Click any row to inspect order evidence
              </CardDescription>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <div className="relative w-56">
                <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-muted-foreground" />
                <Input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search SKU or name..."
                  className="h-8 pl-8 text-xs"
                />
              </div>
              <div className="flex flex-wrap gap-1">
                {CATEGORIES.map((cat) => (
                  <button
                    key={cat}
                    type="button"
                    onClick={() => setSelectedCategory(cat)}
                    className={`rounded-md border px-2.5 py-1 text-[11px] font-medium transition-colors ${
                      selectedCategory === cat
                        ? "border-primary bg-primary/15 text-primary"
                        : "border-border bg-background text-muted-foreground hover:text-foreground"
                    }`}
                  >
                    {cat}
                  </button>
                ))}
                <button
                  type="button"
                  onClick={() => setTrapsOnly(!trapsOnly)}
                  className={`inline-flex items-center gap-1 rounded-md border px-2.5 py-1 text-[11px] font-medium transition-colors ${
                    trapsOnly
                      ? "border-rose-500/50 bg-rose-500/15 text-rose-400"
                      : "border-border bg-background text-muted-foreground hover:text-foreground"
                  }`}
                >
                  <Flame className="h-3 w-3" />
                  Traps Only
                </button>
              </div>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <div className="rounded-lg border border-border">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>SKU</TableHead>
                  <TableHead>Product Name</TableHead>
                  <TableHead>Category</TableHead>
                  <TableHead className="text-right">
                    <button
                      type="button"
                      onClick={() => toggleSort("units_sold")}
                      className="inline-flex items-center gap-1 hover:text-foreground"
                    >
                      Units <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </TableHead>
                  <TableHead className="text-right">Gross Sales</TableHead>
                  <TableHead className="text-right">Discounts</TableHead>
                  <TableHead className="text-right">Refunds</TableHead>
                  <TableHead className="text-right">
                    <button
                      type="button"
                      onClick={() => toggleSort("net_sales")}
                      className="inline-flex items-center gap-1 hover:text-foreground"
                    >
                      Net Sales <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </TableHead>
                  <TableHead className="text-right">
                    <button
                      type="button"
                      onClick={() => toggleSort("return_rate_pct")}
                      className="inline-flex items-center gap-1 hover:text-foreground"
                    >
                      Return % <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </TableHead>
                  <TableHead className="text-right">
                    <button
                      type="button"
                      onClick={() => toggleSort("estimated_contribution")}
                      className="inline-flex items-center gap-1 hover:text-foreground"
                    >
                      Est. Contrib. <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </TableHead>
                  <TableHead className="text-right">
                    <button
                      type="button"
                      onClick={() => toggleSort("contribution_margin_pct")}
                      className="inline-flex items-center gap-1 hover:text-foreground"
                    >
                      Margin % <ArrowUpDown className="h-3 w-3" />
                    </button>
                  </TableHead>
                  <TableHead>Status</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {filteredProducts.map((p) => (
                  <TableRow
                    key={p.product_id}
                    onClick={() =>
                      onDrilldown("product", p.product_id, `${p.product_id} — ${p.product_name}`)
                    }
                    className={`cursor-pointer ${p.is_leakage_trap ? "bg-rose-500/5 hover:bg-rose-500/10" : ""}`}
                  >
                    <TableCell className="font-mono font-semibold text-foreground whitespace-nowrap">
                      {p.product_id}
                    </TableCell>
                    <TableCell className="font-medium text-foreground whitespace-nowrap">
                      {p.product_name}
                    </TableCell>
                    <TableCell className="text-muted-foreground whitespace-nowrap">
                      {p.category}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums">
                      {formatNumber(p.units_sold)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums">
                      {formatINR(p.gross_sales, 0)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums text-amber-500">
                      -{formatINR(p.total_discounts, 0)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums text-rose-400">
                      -{formatINR(p.total_refunds, 0)}
                    </TableCell>
                    <TableCell className="text-right font-mono font-medium tabular-nums">
                      {formatINR(p.net_sales, 0)}
                    </TableCell>
                    <TableCell className="text-right font-mono tabular-nums">
                      <span className={p.return_rate_pct > 30 ? "text-rose-400 font-semibold" : ""}>
                        {formatPct(p.return_rate_pct)}
                      </span>
                    </TableCell>
                    <TableCell
                      className={`text-right font-mono font-semibold tabular-nums whitespace-nowrap ${
                        p.estimated_contribution < 0 ? "text-rose-400" : "text-emerald-400"
                      }`}
                    >
                      {formatINR(p.estimated_contribution, 0)}
                    </TableCell>
                    <TableCell
                      className={`text-right font-mono font-semibold tabular-nums ${
                        p.contribution_margin_pct < 10 ? "text-rose-400" : "text-emerald-400"
                      }`}
                    >
                      {formatPct(p.contribution_margin_pct)}
                    </TableCell>
                    <TableCell>
                      {p.is_leakage_trap ? (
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
    </div>
  );
}
