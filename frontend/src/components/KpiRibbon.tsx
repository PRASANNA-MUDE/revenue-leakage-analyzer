"use client";

import React from "react";
import {
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  Coins,
  IndianRupee,
  Percent,
  ShieldAlert,
  Tag,
} from "lucide-react";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { DrilldownDimension, KPIResponse } from "@/lib/api";
import { formatCompactMillionsINR, formatINR, formatNumber, formatPct } from "@/lib/format";

interface KpiRibbonProps {
  kpis: KPIResponse | null;
  loading: boolean;
  onDrilldown: (dimension: DrilldownDimension, value: string, label: string) => void;
  onOpenExceptions: () => void;
}

export function KpiRibbon({ kpis, loading, onDrilldown, onOpenExceptions }: KpiRibbonProps) {
  if (loading || !kpis) {
    return (
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {Array.from({ length: 6 }).map((_, idx) => (
          <Card key={idx} className="h-28 animate-pulse bg-card/60 p-4" />
        ))}
      </div>
    );
  }

  const cards = [
    {
      title: "Gross Sales",
      value: formatCompactMillionsINR(kpis.gross_sales),
      sub: `${formatNumber(kpis.total_orders)} orders · ${formatNumber(kpis.total_units_sold)} units`,
      fullTooltip: formatINR(kpis.gross_sales),
      icon: IndianRupee,
      badge: "GROSS BILLED",
      badgeVariant: "secondary" as const,
      accent: "hover:border-primary/50",
      onClick: () => onDrilldown("status", "Completed", "Completed Orders (Gross Sales Evidence)"),
    },
    {
      title: "Discounts & Promo Burn",
      value: formatCompactMillionsINR(kpis.total_discounts),
      sub: `Order + line-item promo burn`,
      fullTooltip: formatINR(kpis.total_discounts),
      icon: Tag,
      badge: "PROMO BURN",
      badgeVariant: "warning" as const,
      accent: "hover:border-amber-500/50",
      onClick: () => onDrilldown("campaign", "CAMP-04", "CAMP-04 Discount Burn Evidence"),
    },
    {
      title: "Refunds & RTO Leakage",
      value: formatCompactMillionsINR(kpis.leakage_total),
      sub: `Return rate: ${formatPct(kpis.return_rate_pct)} · Refunds ${formatCompactMillionsINR(kpis.total_refunds)}`,
      fullTooltip: formatINR(kpis.leakage_total),
      icon: AlertTriangle,
      badge: "LEAKAGE",
      badgeVariant: "destructive" as const,
      accent: "border-rose-500/30 hover:border-rose-500/60",
      onClick: () => onDrilldown("status", "RTO_Failed", "RTO & Failed Delivery Leakage Orders"),
    },
    {
      title: "Net Reconciled Sales",
      value: formatCompactMillionsINR(kpis.net_sales),
      sub: `After discounts, refunds & RTOs`,
      fullTooltip: formatINR(kpis.net_sales),
      icon: CheckCircle2,
      badge: "RECONCILED",
      badgeVariant: "default" as const,
      accent: "hover:border-primary/50",
      onClick: () => onDrilldown("status", "Completed", "Net Reconciled Completed Orders"),
    },
    {
      title: "Est. Contribution & Margin",
      value: formatCompactMillionsINR(kpis.estimated_contribution),
      sub: `COGS ${formatCompactMillionsINR(kpis.total_cogs)} · Log ${formatCompactMillionsINR(kpis.logistics_cost)}`,
      fullTooltip: formatINR(kpis.estimated_contribution),
      icon: Coins,
      badge: `${formatPct(kpis.contribution_margin_pct)} MARGIN`,
      badgeVariant: kpis.contribution_margin_pct >= 10 ? ("success" as const) : ("destructive" as const),
      accent: "hover:border-emerald-500/50",
      onClick: () => onDrilldown("status", "Partially_Refunded", "Partially Refunded Margin Evidence"),
    },
    {
      title: "Data Exceptions Caught",
      value: formatNumber(kpis.exception_count),
      sub: "Rejected, corrected & warning rows",
      fullTooltip: `${kpis.exception_count} audited exceptions`,
      icon: ShieldAlert,
      badge: "AUDIT LOG",
      badgeVariant: "warning" as const,
      accent: "hover:border-amber-500/50",
      onClick: onOpenExceptions,
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
      {cards.map((card) => {
        const Icon = card.icon;
        return (
          <button
            key={card.title}
            type="button"
            onClick={card.onClick}
            title={card.fullTooltip}
            className="group text-left focus:outline-none"
          >
            <Card
              className={`h-full p-4 transition-all duration-150 group-hover:-translate-y-0.5 group-hover:shadow-md ${card.accent}`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-[11px] font-medium text-muted-foreground">{card.title}</span>
                <Icon className="h-3.5 w-3.5 text-muted-foreground transition-colors group-hover:text-foreground" />
              </div>
              <div className="mt-2 flex items-baseline justify-between gap-2">
                <span className="font-mono text-xl font-bold tracking-tight text-foreground tabular-nums">
                  {card.value}
                </span>
                <ArrowUpRight className="h-3.5 w-3.5 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100" />
              </div>
              <div className="mt-2 flex items-center justify-between gap-1.5">
                <span className="truncate text-[11px] text-muted-foreground">{card.sub}</span>
              </div>
              <div className="mt-2.5">
                <Badge variant={card.badgeVariant} className="font-mono text-[10px]">
                  {card.badge === "LEAKAGE" && <Percent className="hidden" />}
                  {card.badge}
                </Badge>
              </div>
            </Card>
          </button>
        );
      })}
    </div>
  );
}
