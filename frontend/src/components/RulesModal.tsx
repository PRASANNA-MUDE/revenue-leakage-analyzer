"use client";

import React, { useEffect, useState } from "react";
import { BookOpen, Calculator, ShieldCheck, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { fetchRules, RulesResponse } from "@/lib/api";

interface RulesModalProps {
  open: boolean;
  onClose: () => void;
}

export function RulesModal({ open, onClose }: RulesModalProps) {
  const [rules, setRules] = useState<RulesResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open || rules) return;
    fetchRules()
      .then(setRules)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load rules"));
  }, [open, rules]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="flex max-h-[88vh] w-full max-w-4xl flex-col overflow-hidden rounded-xl border border-border bg-card shadow-2xl">
        <div className="flex items-center justify-between border-b border-border px-6 py-4">
          <div className="flex items-center gap-2.5">
            <BookOpen className="h-5 w-5 text-primary" />
            <div>
              <h2 className="text-base font-semibold text-foreground">
                Methodology, Validation Rules &amp; Accounting Formulas
              </h2>
              <p className="text-xs text-muted-foreground">
                Auditable reconciliation rules served live from GET /api/rules · Currency: {rules?.currency ?? "INR (₹)"}
              </p>
            </div>
          </div>
          <Button variant="ghost" size="icon" onClick={onClose} aria-label="Close modal">
            <X className="h-4 w-4" />
          </Button>
        </div>

        <div className="overflow-y-auto p-6 space-y-6">
          {error && (
            <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-400">
              {error}
            </div>
          )}

          {!rules && !error && (
            <div className="py-10 text-center text-xs text-muted-foreground">
              Loading audit methodology...
            </div>
          )}

          {rules && (
            <>
              <section className="space-y-3">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-primary" />
                  <h3 className="text-sm font-semibold text-foreground">
                    Section 3: Data Quality Validation &amp; Quarantine Rules
                  </h3>
                </div>
                <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                  {rules.validation_rules.map((r) => (
                    <div
                      key={r.rule_code}
                      className="rounded-lg border border-border bg-background/60 p-3.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-xs font-semibold text-foreground">
                          {r.rule_code}
                        </span>
                        <Badge
                          variant={
                            r.severity === "REJECTED"
                              ? "destructive"
                              : r.severity.includes("WARNING")
                                ? "warning"
                                : "default"
                          }
                          className="font-mono text-[10px]"
                        >
                          {r.severity}
                        </Badge>
                      </div>
                      <p className="mt-1 text-xs font-medium text-foreground">{r.title}</p>
                      <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                        {r.description}
                      </p>
                    </div>
                  ))}
                </div>
              </section>

              <section className="space-y-3">
                <div className="flex items-center gap-2">
                  <Calculator className="h-4 w-4 text-emerald-400" />
                  <h3 className="text-sm font-semibold text-foreground">
                    Section 4: Line-Item Financial Reconciliation Formulas
                  </h3>
                </div>
                <div className="overflow-hidden rounded-lg border border-border">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-border bg-muted/50 text-[11px] uppercase text-muted-foreground">
                      <tr>
                        <th className="px-3 py-2">#</th>
                        <th className="px-3 py-2">Metric</th>
                        <th className="px-3 py-2">Formula</th>
                        <th className="px-3 py-2">Audit Notes</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-border/70">
                      {rules.accounting_formulas.map((f) => (
                        <tr key={f.step} className="hover:bg-muted/30">
                          <td className="px-3 py-2 font-mono text-muted-foreground">{f.step}</td>
                          <td className="px-3 py-2 font-medium text-foreground whitespace-nowrap">
                            {f.metric}
                          </td>
                          <td className="px-3 py-2 font-mono text-[11px] text-primary">
                            {f.formula}
                          </td>
                          <td className="px-3 py-2 text-muted-foreground">{f.notes}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </section>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
