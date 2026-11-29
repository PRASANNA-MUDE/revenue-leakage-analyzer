"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  BarChart3,
  CheckCircle2,
  Grid,
  Loader2,
  Megaphone,
  ShieldAlert,
  X,
} from "lucide-react";
import { TopCommandBar } from "@/components/TopCommandBar";
import { KpiRibbon } from "@/components/KpiRibbon";
import { OverviewTab } from "@/components/OverviewTab";
import { ProductsTab } from "@/components/ProductsTab";
import { CampaignsCohortsTab } from "@/components/CampaignsCohortsTab";
import { ExceptionsTab } from "@/components/ExceptionsTab";
import { DrilldownDrawer, DrilldownTarget } from "@/components/DrilldownDrawer";
import { RulesModal } from "@/components/RulesModal";
import { UploadModal } from "@/components/UploadModal";
import { LoginScreen } from "@/components/LoginScreen";
import {
  CampaignAnalyticsItem,
  CohortAnalyticsItem,
  DrilldownDimension,
  fetchCampaigns,
  fetchCohorts,
  fetchHealth,
  fetchKpis,
  fetchProducts,
  KPIResponse,
  PipelineRunResponse,
  ProductAnalyticsItem,
} from "@/lib/api";
import { AuthSession, clearSession, getStoredSession } from "@/lib/auth";
import { formatNumber } from "@/lib/format";

type TabId = "overview" | "products" | "campaigns" | "exceptions";

export default function DashboardPage() {
  const [darkMode, setDarkMode] = useState(true);
  const [hydrated, setHydrated] = useState(false);
  const [session, setSession] = useState<AuthSession | null>(null);

  const [activeTab, setActiveTab] = useState<TabId>("overview");
  const [backendOnline, setBackendOnline] = useState(true);

  const [kpis, setKpis] = useState<KPIResponse | null>(null);
  const [products, setProducts] = useState<ProductAnalyticsItem[]>([]);
  const [campaigns, setCampaigns] = useState<CampaignAnalyticsItem[]>([]);
  const [cohorts, setCohorts] = useState<CohortAnalyticsItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [drilldown, setDrilldown] = useState<DrilldownTarget | null>(null);
  const [rulesOpen, setRulesOpen] = useState(false);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [refreshCounter, setRefreshCounter] = useState(0);
  const [toast, setToast] = useState<string | null>(null);
  const [lastRunLabel, setLastRunLabel] = useState<string | undefined>(undefined);

  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) {
      root.classList.add("dark");
    } else {
      root.classList.remove("dark");
    }
  }, [darkMode]);

  useEffect(() => {
    setSession(getStoredSession());
    setHydrated(true);
  }, []);

  const loadDashboardData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      await fetchHealth();
      setBackendOnline(true);
      const [kpiRes, prodRes, campRes, cohRes] = await Promise.all([
        fetchKpis(),
        fetchProducts(),
        fetchCampaigns(),
        fetchCohorts(),
      ]);
      setKpis(kpiRes);
      setProducts(prodRes);
      setCampaigns(campRes);
      setCohorts(cohRes);
    } catch (err) {
      setBackendOnline(false);
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to FastAPI backend at http://localhost:8000"
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (hydrated && session) {
      void loadDashboardData();
    }
  }, [hydrated, session, loadDashboardData]);

  const handleDrilldown = (
    dimension: DrilldownDimension,
    value: string,
    label: string
  ) => {
    setDrilldown({ dimension, value, label });
  };

  const handlePipelineSuccess = async (res: PipelineRunResponse) => {
    setRefreshCounter((c) => c + 1);
    setLastRunLabel(
      `Last audit: ${formatNumber(res.orders_reconciled)} orders reconciled · ${formatNumber(
        res.exception_count
      )} exceptions caught in ${res.duration_ms.toFixed(0)} ms`
    );
    setToast(
      `Reconciliation complete: ${formatNumber(res.orders_reconciled)} orders & ${formatNumber(
        res.exception_count
      )} exceptions updated.`
    );
    await loadDashboardData();
    setTimeout(() => setToast(null), 6000);
  };

  const handleSignOut = () => {
    clearSession();
    setSession(null);
    setDrilldown(null);
    setRulesOpen(false);
    setUploadOpen(false);
    setToast(null);
  };

  if (!hydrated) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-muted-foreground">
        <Loader2 className="h-5 w-5 animate-spin text-primary" />
      </div>
    );
  }

  if (!session) {
    return (
      <LoginScreen
        darkMode={darkMode}
        onToggleTheme={() => setDarkMode((d) => !d)}
        onAuthenticated={(newSession) => setSession(newSession)}
      />
    );
  }

  const tabs: { id: TabId; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: "overview", label: "Executive Overview & Revenue Bridge", icon: BarChart3 },
    { id: "products", label: "Products & Leakage Trap Matrix", icon: Grid },
    { id: "campaigns", label: "Campaigns & Customer Cohorts", icon: Megaphone },
    { id: "exceptions", label: "Data-Quality Exception Report", icon: ShieldAlert },
  ];

  return (
    <div className="min-h-screen bg-background text-foreground">
      <TopCommandBar
        user={session.user}
        backendOnline={backendOnline}
        darkMode={darkMode}
        onToggleTheme={() => setDarkMode((d) => !d)}
        onOpenRules={() => setRulesOpen(true)}
        onOpenUpload={() => {
          if (session.user.role !== "Executive Viewer") {
            setUploadOpen(true);
          }
        }}
        onSignOut={handleSignOut}
        lastRunLabel={lastRunLabel}
      />

      <main className="mx-auto max-w-[1480px] space-y-6 px-4 py-6 sm:px-6">
        {toast && (
          <div className="flex items-center justify-between rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-xs text-emerald-400">
            <span className="flex items-center gap-2 font-medium">
              <CheckCircle2 className="h-4 w-4" />
              {toast}
            </span>
            <button type="button" onClick={() => setToast(null)} aria-label="Dismiss notification">
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        {error && (
          <div className="rounded-lg border border-rose-500/40 bg-rose-500/10 p-4 text-xs text-rose-400">
            <p className="font-semibold">Backend Connection Error</p>
            <p className="mt-1">{error}</p>
            <p className="mt-1 text-muted-foreground">
              Ensure the FastAPI server is running on{" "}
              <code className="font-mono">http://localhost:8000</code> (`uvicorn app.main:app --reload`).
            </p>
          </div>
        )}

        <KpiRibbon
          kpis={kpis}
          loading={loading}
          onDrilldown={handleDrilldown}
          onOpenExceptions={() => setActiveTab("exceptions")}
        />

        {/* Navigation Tabs */}
        <div className="flex flex-wrap gap-1.5 border-b border-border pb-3">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 text-xs font-medium transition-all ${
                  active
                    ? "border-primary bg-primary/15 text-primary shadow-sm"
                    : "border-transparent bg-card text-muted-foreground hover:border-border hover:text-foreground"
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{tab.label}</span>
                {tab.id === "exceptions" && kpis && (
                  <span className="rounded-full bg-amber-500/20 px-1.5 py-0.5 font-mono text-[10px] text-amber-400">
                    {formatNumber(kpis.exception_count)}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {/* Active Tab View */}
        {activeTab === "overview" && (
          <OverviewTab
            kpis={kpis}
            products={products}
            campaigns={campaigns}
            onDrilldown={handleDrilldown}
          />
        )}
        {activeTab === "products" && (
          <ProductsTab products={products} onDrilldown={handleDrilldown} />
        )}
        {activeTab === "campaigns" && (
          <CampaignsCohortsTab
            campaigns={campaigns}
            cohorts={cohorts}
            onDrilldown={handleDrilldown}
          />
        )}
        {activeTab === "exceptions" && <ExceptionsTab refreshTrigger={refreshCounter} />}
      </main>

      <DrilldownDrawer target={drilldown} onClose={() => setDrilldown(null)} />
      <RulesModal open={rulesOpen} onClose={() => setRulesOpen(false)} />
      <UploadModal
        open={uploadOpen}
        onClose={() => setUploadOpen(false)}
        onSuccess={handlePipelineSuccess}
      />
    </div>
  );
}
