"use client";

import React, { useState } from "react";
import {
  AlertCircle,
  Eye,
  KeyRound,
  Loader2,
  Lock,
  Moon,
  ShieldCheck,
  Sun,
  UserCheck,
} from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { loginRequest } from "@/lib/api";
import { AuthSession, saveSession } from "@/lib/auth";

interface LoginScreenProps {
  darkMode: boolean;
  onToggleTheme: () => void;
  onAuthenticated: (session: AuthSession) => void;
}

export function LoginScreen({
  darkMode,
  onToggleTheme,
  onAuthenticated,
}: LoginScreenProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const performLogin = async (targetEmail: string, targetPassword: string) => {
    setError(null);
    setLoading(true);
    try {
      const res = await loginRequest(targetEmail, targetPassword);
      const session = saveSession(res);
      onAuthenticated(session);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void performLogin(email, password);
  };

  const handleDemoLogin = (demoEmail: string, demoPass: string) => {
    setEmail(demoEmail);
    setPassword(demoPass);
    void performLogin(demoEmail, demoPass);
  };

  return (
    <div className="relative flex min-h-screen flex-col justify-center bg-background px-4 py-12 text-foreground">
      <div className="absolute right-4 top-4 sm:right-6 sm:top-6">
        <Button
          variant="ghost"
          size="icon"
          onClick={onToggleTheme}
          aria-label="Toggle dark/light theme"
          className="h-9 w-9 border border-border"
        >
          {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </Button>
      </div>

      <div className="mx-auto w-full max-w-md space-y-6">
        <div className="flex flex-col items-center text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-primary/30 bg-primary/10 text-primary shadow-sm">
            <ShieldCheck className="h-6 w-6" />
          </div>
          <div className="mt-4 flex items-center gap-2">
            <h1 className="text-xl font-semibold tracking-tight text-foreground">RevAudit</h1>
            <Badge variant="default" className="font-mono text-[10px]">
              AUDIT CONSOLE
            </Badge>
          </div>
          <p className="mt-1 text-xs text-muted-foreground">
            E-Commerce Revenue Leakage &amp; Customer Profitability Analyzer
          </p>
        </div>

        <Card className="border-border shadow-xl">
          <CardHeader className="pb-4">
            <CardTitle className="flex items-center gap-2 text-base">
              <Lock className="h-4 w-4 text-primary" />
              Sign in to Audit Workspace
            </CardTitle>
            <CardDescription>
              Role-based access control for financial reconciliation &amp; exception inspection
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-5">
            <form onSubmit={handleSubmit} className="space-y-3.5">
              <div className="space-y-1.5">
                <label htmlFor="email" className="text-xs font-medium text-foreground">
                  Work Email
                </label>
                <Input
                  id="email"
                  type="email"
                  autoComplete="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="auditor@revaudit.io"
                  className="font-mono text-xs"
                />
              </div>

              <div className="space-y-1.5">
                <label htmlFor="password" className="text-xs font-medium text-foreground">
                  Password
                </label>
                <Input
                  id="password"
                  type="password"
                  autoComplete="current-password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="font-mono text-xs"
                />
              </div>

              {error && (
                <div className="flex items-center gap-2 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-400">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              <Button type="submit" className="w-full" disabled={loading}>
                {loading ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <KeyRound className="h-4 w-4" />
                )}
                Sign In
              </Button>
            </form>

            <div className="relative">
              <div className="absolute inset-0 flex items-center">
                <span className="w-full border-t border-border" />
              </div>
              <div className="relative flex justify-center text-[10px] uppercase tracking-wider">
                <span className="bg-card px-2.5 text-muted-foreground">
                  Instant Evaluator Demo Accounts
                </span>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-2.5">
              <Button
                type="button"
                variant="outline"
                disabled={loading}
                onClick={() => handleDemoLogin("auditor@revaudit.io", "audit123")}
                className="h-auto justify-between px-3.5 py-2.5 text-left"
              >
                <div className="flex items-center gap-2.5">
                  <UserCheck className="h-4 w-4 text-primary" />
                  <div>
                    <div className="text-xs font-semibold text-foreground">
                      Demo: Lead Finance Auditor
                    </div>
                    <div className="font-mono text-[10px] text-muted-foreground">
                      auditor@revaudit.io · Full ETL &amp; Upload Access
                    </div>
                  </div>
                </div>
                <Badge variant="default" className="font-mono text-[10px]">
                  ADMIN
                </Badge>
              </Button>

              <Button
                type="button"
                variant="outline"
                disabled={loading}
                onClick={() => handleDemoLogin("exec@revaudit.io", "view123")}
                className="h-auto justify-between px-3.5 py-2.5 text-left"
              >
                <div className="flex items-center gap-2.5">
                  <Eye className="h-4 w-4 text-amber-400" />
                  <div>
                    <div className="text-xs font-semibold text-foreground">
                      Demo: Executive Viewer
                    </div>
                    <div className="font-mono text-[10px] text-muted-foreground">
                      exec@revaudit.io · Read-Only Audit Review
                    </div>
                  </div>
                </div>
                <Badge variant="warning" className="font-mono text-[10px]">
                  READ-ONLY
                </Badge>
              </Button>
            </div>
          </CardContent>
        </Card>

        <p className="text-center font-mono text-[11px] text-muted-foreground">
          DuckDB Reconciliation Engine · INR (₹) · Strict RBAC Session
        </p>
      </div>
    </div>
  );
}
