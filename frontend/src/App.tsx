import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom"
import { AuthProvider, useAuth } from "@/hooks/useAuth"
import Layout from "@/components/layout/Layout"
import LoginPage from "@/pages/LoginPage"
import RegisterPage from "@/pages/RegisterPage"
import DashboardPage from "@/pages/DashboardPage"
import ScannerPage from "@/pages/ScannerPage"
import ScanDetailPage from "@/pages/ScanDetailPage"
import AttackSurfacePage from "@/pages/AttackSurfacePage"
import AssetsPage from "@/pages/AssetsPage"
import FindingsPage from "@/pages/FindingsPage"
import CompliancePage from "@/pages/CompliancePage"
import TrendsPage from "@/pages/TrendsPage"
import ReportsPage from "@/pages/ReportsPage"
import AdminPage from "@/pages/AdminPage"
import SettingsPage from "@/pages/SettingsPage"

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth()
  if (isLoading) return <div className="flex items-center justify-center min-h-screen bg-canvas"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-sev-ok"></div></div>
  if (!isAuthenticated) return <Navigate to="/login" replace />
  return <>{children}</>
}

function AdminRoute({ children }: { children: React.ReactNode }) {
  const { user, isLoading } = useAuth()
  if (isLoading) return <div className="flex items-center justify-center min-h-screen bg-canvas"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-sev-ok"></div></div>
  if (!user || user.role !== "admin") return <Navigate to="/dashboard" replace />
  return <>{children}</>
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/" element={<ProtectedRoute><Layout /></ProtectedRoute>}>
            <Route index element={<Navigate to="/dashboard" replace />} />
            <Route path="dashboard" element={<DashboardPage />} />
            <Route path="scanner" element={<ScannerPage />} />
            <Route path="scans/:scanId" element={<ScanDetailPage />} />
            <Route path="attack-surface" element={<AttackSurfacePage />} />
            <Route path="assets" element={<AssetsPage />} />
            <Route path="findings" element={<FindingsPage />} />
            <Route path="compliance" element={<CompliancePage />} />
            <Route path="trends" element={<TrendsPage />} />
            <Route path="reports" element={<ReportsPage />} />
            <Route path="admin" element={<AdminRoute><AdminPage /></AdminRoute>} />
            <Route path="settings" element={<SettingsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}