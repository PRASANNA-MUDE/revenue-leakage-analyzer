"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Download, Loader2, Search, ShieldAlert } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ExceptionsPageResponse, fetchExceptions, getExportUrl } from "@/lib/api";
import { formatNumber } from "@/lib/format";

interface ExceptionsTabProps {
  refreshTrigger: number;
}

const SEVERITIES = ["ALL", "REJECTED", "CORRECTED", "WARNING"] as const;
const RULE_CODES = [
  "ALL",
  "ERR_DUPLICATE_EXACT",
  "ERR_DUPLICATE_KEY",
  "ERR_ORPHAN_FK",
  "ERR_INVALID_VALUE",
  "ERR_REFUND_OVERFLOW",
  "ERR_STATUS_CONFLICT",
] as const;

export function ExceptionsTab({ refreshTrigger }: ExceptionsTabProps) {
  const [severity, setSeverity] = useState<string>("ALL");
  const [ruleCode, setRuleCode] = useState<string>("ALL");
  const [search, setSearch] = useState<string>("");
  const [debouncedSearch, setDebouncedSearch] = useState<string>("");
  const [page, setPage] = useState<number>(1);
  const [data, setData] = useState<ExceptionsPageResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 220);
    return () => clearTimeout(t);
  }, [search]);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchExceptions({
        severity,
        rule_code: ruleCode,
        q: debouncedSearch,
        page,
        page_size: 25,
      });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load exception report");
    } finally {
      setLoading(false);
    }
  }, [severity, ruleCode, debouncedSearch, page, refreshTrigger]);

  useEffect(() => {
    void load();
  }, [load]);

  const totalCount = data
    ? Object.values(data.counts_by_severity).reduce((acc, v) => acc + v, 0)
    : 0;

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2.5">
            <ShieldAlert className="h-5 w-5 text-amber-400" />
            <div>
              <CardTitle>Data-Quality Exception Report (Audit Log)</CardTitle>
              <CardDescription>
                Every quarantined, superseded, capped, or status-reconciled record logged during ingestion
              </CardDescription>
            </div>
          </div>

          <a
            href={getExportUrl("exceptions")}
            download="exceptions.csv"
            className="inline-flex h-8 items-center gap-1.5 rounded-md border border-border bg-background px-3 text-xs font-medium text-foreground shadow-sm transition-colors hover:bg-accent"
          >
            <Download className="h-3.5 w-3.5 text-muted-foreground" />
            Download Exception Report CSV
          </a>
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Severity Filter Badges */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-1.5">
            {SEVERITIES.map((sev) => {
              const count =
                sev === "ALL" ? totalCount : data?.counts_by_severity?.[sev] ?? 0;
              return (
                <button
                  key={sev}
                  type="button"
                  onClick={() => {
                    setSeverity(sev);
                    setPage(1);
                  }}
                  className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-medium transition-colors ${
                    severity === sev
                      ? "border-primary bg-primary/15 text-primary"
                      : "border-border bg-background text-muted-foreground hover:text-foreground"
                  }`}
                >
                  <span>{sev}</span>
                  <span className="font-mono text-[11px] opacity-80">({formatNumber(count)})</span>
                </button>
              );
            })}
          </div>

          <div className="relative w-full sm:w-64">
            <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-muted-foreground" />
            <Input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search record_id, file, description..."
              className="h-8 pl-8 text-xs"
            />
          </div>
        </div>

        {/* Rule Code Filter Pills */}
        <div className="flex flex-wrap gap-1.5">
          {RULE_CODES.map((rc) => {
            const count = rc === "ALL" ? totalCount : data?.counts_by_rule?.[rc] ?? 0;
            return (
              <button
                key={rc}
                type="button"
                onClick={() => {
                  setRuleCode(rc);
                  setPage(1);
                }}
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] transition-colors ${
                  ruleCode === rc
                    ? "border-primary bg-primary/15 text-primary"
                    : "border-border bg-background text-muted-foreground hover:text-foreground"
                }`}
              >
                <span>{rc}</span>
                <span className="opacity-75">{count}</span>
              </button>
            );
          })}
        </div>

        {error && (
          <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-400">
            {error}
          </div>
        )}

        <div className="rounded-lg border border-border">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Exception ID</TableHead>
                <TableHead>Source File</TableHead>
                <TableHead>Record ID</TableHead>
                <TableHead>Rule Code</TableHead>
                <TableHead>Severity</TableHead>
                <TableHead>Field</TableHead>
                <TableHead>Original → Resolved</TableHead>
                <TableHead>Description</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {loading && (
                <TableRow>
                  <TableCell colSpan={8} className="py-10 text-center text-muted-foreground">
                    <span className="inline-flex items-center gap-2">
                      <Loader2 className="h-4 w-4 animate-spin text-primary" />
                      Loading exceptions...
                    </span>
                  </TableCell>
                </TableRow>
              )}

              {!loading &&
                data?.items.map((item) => (
                  <TableRow key={item.exception_id}>
                    <TableCell className="font-mono font-semibold text-foreground whitespace-nowrap">
                      {item.exception_id}
                    </TableCell>
                    <TableCell className="font-mono text-muted-foreground whitespace-nowrap">
                      {item.source_file}
                    </TableCell>
                    <TableCell className="font-mono font-medium text-foreground whitespace-nowrap">
                      {item.record_id}
                    </TableCell>
                    <TableCell className="font-mono text-[11px] text-primary whitespace-nowrap">
                      {item.rule_code}
                    </TableCell>
                    <TableCell>
                      <Badge
                        variant={
                          item.severity === "REJECTED"
                            ? "destructive"
                            : item.severity === "WARNING"
                              ? "warning"
                              : "default"
                        }
                        className="font-mono text-[10px]"
                      >
                        {item.severity}
                      </Badge>
                    </TableCell>
                    <TableCell className="font-mono text-[11px] text-muted-foreground">
                      {item.field_name}
                    </TableCell>
                    <TableCell className="font-mono text-[11px]">
                      <span className="text-rose-400">{item.original_value}</span>
                      <span className="mx-1.5 text-muted-foreground">→</span>
                      <span className="text-emerald-400">{item.resolved_value}</span>
                    </TableCell>
                    <TableCell className="max-w-xs text-muted-foreground">
                      {item.description}
                    </TableCell>
                  </TableRow>
                ))}

              {!loading && data?.items.length === 0 && (
                <TableRow>
                  <TableCell colSpan={8} className="py-10 text-center text-muted-foreground">
                    No exceptions match the current filter criteria.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </div>

        {/* Pagination */}
        {data && (
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            <span>
              Showing page <strong className="text-foreground">{data.page}</strong> of{" "}
              <strong className="text-foreground">{data.total_pages}</strong> ({formatNumber(data.total)}{" "}
              matching records)
            </span>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={page <= 1 || loading}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                Prev
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={page >= data.total_pages || loading}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
                <ChevronRight className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}
