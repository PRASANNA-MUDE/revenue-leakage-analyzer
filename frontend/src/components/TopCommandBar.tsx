"use client";

import React from "react";
import {
  Activity,
  BookOpen,
  Download,
  Lock,
  LogOut,
  Moon,
  ShieldCheck,
  Sun,
  UploadCloud,
  User,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { AuthUser, getExportUrl } from "@/lib/api";

interface TopCommandBarProps {
  user: AuthUser;
  backendOnline: boolean;
  darkMode: boolean;
  onToggleTheme: () => void;
  onOpenRules: () => void;
  onOpenUpload: () => void;
  onSignOut: () => void;
  lastRunLabel?: string;
}

export function TopCommandBar({
  user,
  backendOnline,
  darkMode,
  onToggleTheme,
  onOpenRules,
  onOpenUpload,
  onSignOut,
  lastRunLabel,
}: TopCommandBarProps) {
  const isReadOnly = user.role === "Executive Viewer";

  return (
    <header className="sticky top-0 z-30 border-b border-border bg-background/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-[1480px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-primary/30 bg-primary/10 text-primary">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-sm font-semibold tracking-tight text-foreground sm:text-base">
                RevAudit
              </h1>
              <span className="hidden text-xs text-muted-foreground sm:inline">
                — E-Commerce Revenue Leakage &amp; Profitability Analyzer
              </span>
              <Badge
                variant={backendOnline ? "success" : "destructive"}
                className="font-mono text-[10px]"
              >
                <Activity className="h-3 w-3" />
                {backendOnline ? "LIVE · DUCKDB RECONCILED" : "BACKEND OFFLINE"}
              </Badge>
            </div>
            <p className="text-[11px] text-muted-foreground">
              {lastRunLabel || "Line-item financial audit console · Currency: INR (₹)"}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button variant="outline" size="sm" onClick={onOpenRules}>
            <BookOpen className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Methodology &amp; Rules</span>
            <span className="sm:hidden">Rules</span>
          </Button>

          <span
            title={isReadOnly ? "Read-Only Role" : "Upload CSVs or re-run audit pipeline"}
            className="inline-flex"
          >
            <Button
              variant="default"
              size="sm"
              onClick={onOpenUpload}
              disabled={isReadOnly}
              title={isReadOnly ? "Read-Only Role" : undefined}
            >
              {isReadOnly ? (
                <Lock className="h-3.5 w-3.5" />
              ) : (
                <UploadCloud className="h-3.5 w-3.5" />
              )}
              <span>Upload / Re-run Audit</span>
            </Button>
          </span>

          <a
            href={getExportUrl("reconciled_orders")}
            download="reconciled_orders.csv"
            className="inline-flex h-8 items-center gap-1.5 rounded-md border border-border bg-card px-2.5 text-xs font-medium text-foreground shadow-sm transition-colors hover:bg-accent"
          >
            <Download className="h-3.5 w-3.5 text-muted-foreground" />
            <span className="hidden md:inline">Reconciled Orders CSV</span>
            <span className="md:hidden">Orders CSV</span>
          </a>

          <a
            href={getExportUrl("exceptions")}
            download="exceptions.csv"
            className="inline-flex h-8 items-center gap-1.5 rounded-md border border-border bg-card px-2.5 text-xs font-medium text-foreground shadow-sm transition-colors hover:bg-accent"
          >
            <Download className="h-3.5 w-3.5 text-muted-foreground" />
            <span className="hidden md:inline">Exception Report CSV</span>
            <span className="md:hidden">Exceptions CSV</span>
          </a>

          {/* User Identity & RBAC Badge + Sign Out */}
          <div className="flex items-center gap-2 rounded-md border border-border bg-card/80 px-2.5 py-1">
            <User className="h-3.5 w-3.5 text-muted-foreground" />
            <span className="hidden text-xs font-medium text-foreground lg:inline">
              {user.name}
            </span>
            <Badge
              variant={isReadOnly ? "warning" : "default"}
              className="font-mono text-[10px]"
            >
              {user.role}
            </Badge>
            <Button
              variant="ghost"
              size="sm"
              onClick={onSignOut}
              className="h-6 px-2 text-[11px] text-muted-foreground hover:text-foreground"
              title="Sign out"
            >
              <LogOut className="h-3 w-3" />
              <span className="hidden sm:inline">Sign Out</span>
            </Button>
          </div>

          <Button
            variant="ghost"
            size="icon"
            onClick={onToggleTheme}
            aria-label="Toggle dark/light theme"
            className="h-8 w-8 border border-border"
          >
            {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </Button>
        </div>
      </div>
    </header>
  );
}
