import { Navigate, Route, Routes } from 'react-router-dom'
import { AdminRoute, ProtectedRoute, PublicOnlyRoute } from '@/components/common/RouteGuards'
import { AppLayout } from '@/components/layout/AppLayout'
import { ProjectLayout } from '@/components/layout/ProjectLayout'
import { AdminPage } from '@/pages/admin/AdminPage'
import { ApiDesignPage } from '@/pages/api-design/ApiDesignPage'
import { ArchitecturePage } from '@/pages/architecture/ArchitecturePage'
import { ForgotPasswordPage, LoginPage, RegisterPage, ResetPasswordPage } from '@/pages/auth/AuthPages'
import { BehaviorPage } from '@/pages/behavior/BehaviorPage'
import { ChatPage } from '@/pages/chat/ChatPage'
import { DashboardPage } from '@/pages/dashboard/DashboardPage'
import { DatabasePage } from '@/pages/database/DatabasePage'
import { DeliveryPlanPage } from '@/pages/delivery-plan/DeliveryPlanPage'
import { DocumentsPage } from '@/pages/documents/DocumentsPage'
import { LandingPage } from '@/pages/landing/LandingPage'
import { ProfilePage } from '@/pages/profile/ProfilePage'
import { ProjectCreatePage } from '@/pages/projects/ProjectCreatePage'
import { ProjectWorkspacePage } from '@/pages/projects/ProjectWorkspacePage'
import { ClarificationsPage } from '@/pages/requirements/ClarificationsPage'
import { RequirementsPage } from '@/pages/requirements/RequirementsPage'
import { ReviewPage } from '@/pages/requirements/ReviewPage'
import { TechStackPage } from '@/pages/requirements/TechStackPage'
import { SupportPage } from '@/pages/support/SupportPage'
import { TestCasesPage } from '@/pages/testing/TestCasesPage'
import { TraceabilityPage } from '@/pages/traceability/TraceabilityPage'
import { VersionsPage } from '@/pages/versions/VersionsPage'

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route element={<PublicOnlyRoute />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
      </Route>
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password" element={<ResetPasswordPage />} />
      <Route element={<ProtectedRoute />}>
        <Route path="/app" element={<AppLayout />}>
          <Route index element={<Navigate to="dashboard" replace />} />
          <Route path="dashboard" element={<DashboardPage />} />
          <Route path="projects/new" element={<ProjectCreatePage />} />
          <Route path="projects/:projectId" element={<ProjectLayout />}>
            <Route index element={<ProjectWorkspacePage />} />
            <Route path="chat" element={<ChatPage />} />
            <Route path="requirements" element={<RequirementsPage />} />
            <Route path="clarifications" element={<ClarificationsPage />} />
            <Route path="review" element={<ReviewPage />} />
            <Route path="delivery-plan" element={<DeliveryPlanPage />} />
            <Route path="tech-stack" element={<TechStackPage />} />
            <Route path="architecture" element={<ArchitecturePage />} />
            <Route path="database" element={<DatabasePage />} />
            <Route path="api-design" element={<ApiDesignPage />} />
            <Route path="behavior" element={<BehaviorPage />} />
            <Route path="traceability" element={<TraceabilityPage />} />
            <Route path="tests" element={<TestCasesPage />} />
            <Route path="documents" element={<DocumentsPage />} />
            <Route path="versions" element={<VersionsPage />} />
          </Route>
          <Route path="profile" element={<ProfilePage />} />
          <Route path="support" element={<SupportPage />} />
          <Route element={<AdminRoute />}>
            <Route path="admin" element={<AdminPage />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
