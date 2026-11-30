import { lazy, Suspense } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router";
import { AppShell } from "@/components/AppShell";
import { AuthProvider } from "@/context/AuthContext";
import { Spinner } from "@/components/Spinner";
import { CaseLayout } from "@/pages/CaseLayout";
import { CaseOntologyPage } from "@/pages/CaseOntologyPage";
import { CaseOverviewPage } from "@/pages/CaseOverviewPage";
import { CaseSearchPage } from "@/pages/CaseSearchPage";
import { CasesPage } from "@/pages/CasesPage";
import { LoginPage } from "@/pages/LoginPage";

// reagraph (three.js) loads only when the graph is opened.
const CaseGraphPage = lazy(() => import("@/pages/CaseGraphPage").then((m) => ({ default: m.CaseGraphPage })));

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 10_000 } } });

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route element={<AppShell />}>
              <Route path="/cases" element={<CasesPage />} />
              <Route path="/cases/:caseId" element={<CaseLayout />}>
                <Route index element={<CaseOverviewPage />} />
                <Route path="graph" element={<Suspense fallback={<Spinner label="Loading graph" />}><CaseGraphPage /></Suspense>} />
                <Route path="search" element={<CaseSearchPage />} />
                <Route path="ontology" element={<CaseOntologyPage />} />
              </Route>
            </Route>
            <Route path="*" element={<Navigate to="/cases" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
