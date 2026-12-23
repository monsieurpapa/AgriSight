import React, { Suspense, lazy } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { setupGlobalErrorHandlers } from './lib/errorLogger';
import { initWebVitals } from './lib/performanceMonitor';
import { AuthProvider, useAuth } from './contexts/AuthContext';
import { WebSocketProvider } from './contexts/WebSocketContext';
import { ErrorProvider } from './contexts/ErrorContext';
import { ErrorNotificationStack } from './components/error/ErrorNotification';
import ErrorBoundary from './components/error/ErrorBoundary';
import ErrorPage from './components/error/ErrorPage';
import Layout from './components/layout/Layout';
const Dashboard = lazy(() => import('./pages/Dashboard'));
const Login = lazy(() => import('./pages/Login'));
const Landing = lazy(() => import('./pages/Landing'));
const PublicDemo = lazy(() => import('./pages/PublicDemo'));
const MapView = lazy(() => import('./pages/MapView'));
const Regions = lazy(() => import('./pages/Regions'));
const SatelliteData = lazy(() => import('./pages/SatelliteData'));
const VegetationIndices = lazy(() => import('./pages/VegetationIndices'));
const Analytics = lazy(() => import('./pages/Analytics'));
const StressEvents = lazy(() => import('./pages/StressEvents'));
const Alerts = lazy(() => import('./pages/Alerts'));
const Reports = lazy(() => import('./pages/Reports'));
const ReportGenerator = lazy(() => import('./pages/ReportGenerator'));
const ReportFeedback = lazy(() => import('./pages/ReportFeedback'));
const Exports = lazy(() => import('./pages/Exports'));
const Organizations = lazy(() => import('./pages/Organizations'));
const Users = lazy(() => import('./pages/Users'));
const ApiKeys = lazy(() => import('./pages/ApiKeys'));
const AdminSettings = lazy(() => import('./pages/AdminSettings'));
const AdminPerformance = lazy(() => import('./pages/AdminPerformance'));
const Profile = lazy(() => import('./pages/Profile'));
const Settings = lazy(() => import('./pages/Settings'));
const Register = lazy(() => import('./pages/Register'));
const ForgotPassword = lazy(() => import('./pages/ForgotPassword'));
const ResetPassword = lazy(() => import('./pages/ResetPassword'));
const VerifyEmail = lazy(() => import('./pages/VerifyEmail'));
const Privacy = lazy(() => import('./pages/Privacy'));
const Terms = lazy(() => import('./pages/Terms'));
const Support = lazy(() => import('./pages/Support'));
import './App.css';

// Create a query client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

// Protected Route component
const ProtectedRoute = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-green-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 dark:text-gray-400">Loading...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/landing" replace />;
  }

  return children;
};

// Permission Route component (RBAC guard)
const PermissionRoute = ({ children, permission, permissions }) => {
  const { isAuthenticated, isLoading, hasPermission, getDefaultPath } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-green-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 dark:text-gray-400">Loading...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/landing" replace state={{ from: location }} />;
  }

  const required = permissions || (permission ? [permission] : []);
  const isAllowed = required.length === 0 || required.some((perm) => hasPermission(perm));

  if (!isAllowed) {
    const fallback = getDefaultPath();
    if (fallback && fallback !== location.pathname) {
      return <Navigate to={fallback} replace state={{ from: location }} />;
    }
    return <Navigate to="/error/403" replace state={{ from: location }} />;
  }

  return children;
};

// Public Route component (redirects to dashboard if authenticated)
const PublicRoute = ({ children }) => {
  const { isAuthenticated, isLoading, getDefaultPath } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 dark:bg-gray-900 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-green-600 mx-auto"></div>
          <p className="mt-4 text-gray-600 dark:text-gray-400">Loading...</p>
        </div>
      </div>
    );
  }

  if (isAuthenticated) {
    return <Navigate to={getDefaultPath()} replace />;
  }

  return children;
};

// Placeholder components for other pages
// Route-level fallback
const Fallback = () => (
  <div className="min-h-[200px] flex items-center justify-center">
    <div className="text-center">
      <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-green-600 mx-auto"></div>
      <p className="mt-3 text-gray-600 dark:text-gray-400">Loading...</p>
    </div>
  </div>
);

function App() {
  // Initialize error logging and handlers
  React.useEffect(() => {
    setupGlobalErrorHandlers();
    initWebVitals(); // Initialize performance monitoring
  }, []);

  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <WebSocketProvider>
            <ErrorProvider>
              <Router>
                <ErrorNotificationStack />
                <div className="App">
                  <Routes>
                    {/* Public routes */}
                    <Route path="/landing" element={<Suspense fallback={<Fallback />}><Landing /></Suspense>} />
                    <Route path="/demo" element={<Suspense fallback={<Fallback />}><PublicDemo /></Suspense>} />
                    <Route path="/login" element={
                      <PublicRoute>
                        <Suspense fallback={<Fallback />}>
                          <Login />
                        </Suspense>
                      </PublicRoute>
                    } />
                    <Route path="/register" element={
                      <PublicRoute>
                        <Suspense fallback={<Fallback />}>
                          <Register />
                        </Suspense>
                      </PublicRoute>
                    } />
                    <Route path="/forgot-password" element={
                      <PublicRoute>
                        <Suspense fallback={<Fallback />}>
                          <ForgotPassword />
                        </Suspense>
                      </PublicRoute>
                    } />
                    <Route path="/verify-email/:key" element={
                      <Suspense fallback={<Fallback />}>
                        <VerifyEmail />
                      </Suspense>
                    } />
                    <Route path="/reset-password" element={
                      <PublicRoute>
                        <Suspense fallback={<Fallback />}>
                          <ResetPassword />
                        </Suspense>
                      </PublicRoute>
                    } />
                    <Route path="/privacy" element={
                      <Suspense fallback={<Fallback />}>
                        <Privacy />
                      </Suspense>
                    } />
                    <Route path="/terms" element={
                      <Suspense fallback={<Fallback />}>
                        <Terms />
                      </Suspense>
                    } />
                    <Route path="/support" element={
                      <Suspense fallback={<Fallback />}>
                        <Support />
                      </Suspense>
                    } />

                    {/* Protected routes */}
                    <Route element={
                      <ProtectedRoute>
                        <Layout />
                      </ProtectedRoute>
                    }>
                      <Route path="/" element={
                        <PermissionRoute permission="view_data">
                          <Suspense fallback={<Fallback />}>
                            <Dashboard />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/map" element={
                        <PermissionRoute permission="view_data">
                          <Suspense fallback={<Fallback />}>
                            <MapView />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/regions" element={
                        <PermissionRoute permission="manage_regions">
                          <Suspense fallback={<Fallback />}>
                            <Regions />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/satellite" element={
                        <PermissionRoute permission="view_data">
                          <Suspense fallback={<Fallback />}>
                            <SatelliteData />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/vegetation" element={
                        <PermissionRoute permission="view_analytics">
                          <Suspense fallback={<Fallback />}>
                            <VegetationIndices />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/analytics" element={
                        <PermissionRoute permission="view_analytics">
                          <Suspense fallback={<Fallback />}>
                            <Analytics />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/stress-events" element={
                        <PermissionRoute permission="view_stress_events">
                          <Suspense fallback={<Fallback />}>
                            <StressEvents />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/alerts" element={
                        <PermissionRoute permission="view_data">
                          <Suspense fallback={<Fallback />}>
                            <Alerts />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/reports" element={
                        <PermissionRoute permission="generate_reports">
                          <Suspense fallback={<Fallback />}>
                            <Reports />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/exports" element={
                        <PermissionRoute permission="export_data">
                          <Suspense fallback={<Fallback />}>
                            <Exports />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/organizations" element={
                        <PermissionRoute permission="manage_organizations">
                          <Suspense fallback={<Fallback />}>
                            <Organizations />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/admin/users" element={
                        <PermissionRoute permission="admin_access">
                          <Suspense fallback={<Fallback />}>
                            <Users />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/admin/api-keys" element={
                        <PermissionRoute permission="admin_access">
                          <Suspense fallback={<Fallback />}>
                            <ApiKeys />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/admin/settings" element={
                        <PermissionRoute permission="admin_access">
                          <Suspense fallback={<Fallback />}>
                            <AdminSettings />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/admin/performance" element={
                        <PermissionRoute permission="admin_access">
                          <Suspense fallback={<Fallback />}>
                            <AdminPerformance />
                          </Suspense>
                        </PermissionRoute>
                      } />
                      <Route path="/profile" element={
                        <Suspense fallback={<Fallback />}>
                          <Profile />
                        </Suspense>
                      } />
                      <Route path="/settings" element={
                        <Suspense fallback={<Fallback />}>
                          <Settings />
                        </Suspense>
                      } />
                      <Route path="/conflict-reports" element={
                        <PermissionRoute permission="generate_reports">
                          <Suspense fallback={<Fallback />}>
                            <ReportGenerator />
                          </Suspense>
                        </PermissionRoute>
                      } />
                    </Route>

                    {/* Unauthenticated feedback route */}
                    <Route path="/conflict-reports/feedback/:feedbackToken" element={
                      <Suspense fallback={<Fallback />}>
                        <ReportFeedback />
                      </Suspense>
                    } />

                    {/* Error routes */}
                    <Route path="/error/400" element={<ErrorPage status={400} />} />
                    <Route path="/error/401" element={<ErrorPage status={401} />} />
                    <Route path="/error/403" element={<ErrorPage status={403} />} />
                    <Route path="/error/404" element={<ErrorPage status={404} />} />
                    <Route path="/error/500" element={<ErrorPage status={500} />} />
                    <Route path="/error/network" element={<ErrorPage status="NETWORK_ERROR" />} />

                    {/* Catch all route */}
                    {/* Unknown URLs get a real 404 instead of a silent jump to /landing */}
                    <Route path="*" element={<ErrorPage status={404} />} />
                  </Routes>
                </div>
              </Router>
            </ErrorProvider>
          </WebSocketProvider>
        </AuthProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}

export default App;
