"use client";

import React, { useRef, useState } from "react";
import { CheckCircle2, FileArchive, Loader2, RefreshCw, UploadCloud, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { PipelineRunResponse, runPipeline } from "@/lib/api";
import { formatNumber } from "@/lib/format";

interface UploadModalProps {
  open: boolean;
  onClose: () => void;
  onSuccess: (result: PipelineRunResponse) => void;
}

export function UploadModal({ open, onClose, onSuccess }: UploadModalProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setError(null);
    if (e.target.files) {
      setSelectedFiles(Array.from(e.target.files));
    }
  };

  const handleRun = async (useDefault: boolean) => {
    setRunning(true);
    setError(null);
    try {
      const res = await runPipeline(useDefault ? null : selectedFiles);
      onSuccess(res);
      setSelectedFiles([]);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Pipeline execution failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="w-full max-w-lg rounded-xl border border-border bg-card shadow-2xl">
        <div className="flex items-center justify-between border-b border-border px-6 py-4">
          <div className="flex items-center gap-2.5">
            <UploadCloud className="h-5 w-5 text-primary" />
            <div>
              <h2 className="text-base font-semibold text-foreground">
                Upload Dataset or Re-run Audit Pipeline
              </h2>
              <p className="text-xs text-muted-foreground">
                Executes POST /api/pipeline/run &amp; refreshes DuckDB tables
              </p>
            </div>
          </div>
          <Button variant="ghost" size="icon" onClick={onClose} disabled={running}>
            <X className="h-4 w-4" />
          </Button>
        </div>

        <div className="space-y-4 p-6">
          <div
            onClick={() => inputRef.current?.click()}
            className="cursor-pointer rounded-lg border-2 border-dashed border-border bg-background/50 p-6 text-center transition-colors hover:border-primary/60 hover:bg-accent/40"
          >
            <input
              ref={inputRef}
              type="file"
              multiple
              accept=".zip,.csv"
              onChange={handleFileChange}
              className="hidden"
            />
            <FileArchive className="mx-auto h-8 w-8 text-muted-foreground" />
            <p className="mt-2 text-xs font-medium text-foreground">
              Click to select a <code className="font-mono text-primary">.zip</code> bundle or all 7{" "}
              <code className="font-mono text-primary">.csv</code> files
            </p>
            <p className="mt-1 text-[11px] text-muted-foreground">
              Required: orders, order_items, customer_profiles, product_costs, discount_campaigns, refunds, delivery_records
            </p>
          </div>

          {selectedFiles.length > 0 && (
            <div className="rounded-lg border border-border bg-muted/40 p-3">
              <p className="text-xs font-medium text-foreground">
                Selected ({formatNumber(selectedFiles.length)} file{selectedFiles.length > 1 ? "s" : ""}):
              </p>
              <ul className="mt-1.5 max-h-28 space-y-1 overflow-y-auto font-mono text-[11px] text-muted-foreground">
                {selectedFiles.map((f) => (
                  <li key={f.name} className="flex items-center gap-1.5">
                    <CheckCircle2 className="h-3 w-3 text-emerald-500" />
                    <span>{f.name}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {error && (
            <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-400">
              {error}
            </div>
          )}

          <div className="flex flex-col-reverse gap-2 pt-2 sm:flex-row sm:justify-between">
            <Button
              variant="outline"
              onClick={() => handleRun(true)}
              disabled={running}
              className="w-full sm:w-auto"
            >
              {running ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <RefreshCw className="h-3.5 w-3.5" />
              )}
              Re-run Default Dataset
            </Button>

            <Button
              variant="default"
              onClick={() => handleRun(false)}
              disabled={running || selectedFiles.length === 0}
              className="w-full sm:w-auto"
            >
              {running ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <UploadCloud className="h-3.5 w-3.5" />
              )}
              Upload &amp; Reconcile
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}
