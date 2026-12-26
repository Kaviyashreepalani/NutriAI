import React, { Suspense, lazy } from 'react';
import { Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useAuth } from './lib/auth';
import { PublicLayout } from './components/layout/PublicLayout';
import { AuthLayout } from './components/layout/AuthLayout';
import { AppLayout } from './components/layout/AppLayout';
import { PageLoader, Spinner } from './components/ui/Feedback';
import { RouteEffects } from './components/layout/RouteEffects';
import { VitaminDPage as VitaminDInfoPage } from './pages/public/VitaminDPage';
import { Home } from './pages/public/Home';
import { AboutPage, AnaemiaPage, ContactPage, HowItWorks, LegalPage, NotFound } from './pages/public/InfoPages';
import { ForgotPasswordPage, LoginPage, RegisterPage } from './pages/auth/AuthPages';

// Lazy-load one named export of a page module (keeps each page in its own chunk).
const lazyNamed = <T, K extends keyof T>(loader: () => Promise<T>, name: K) =>
  lazy(() => loader().then((m) => ({ default: m[name] as unknown as React.ComponentType<any> })));

const Dashboard = lazyNamed(() => import('./pages/app/Dashboard'), 'Dashboard');
const ReportsPage = lazyNamed(() => import('./pages/app/Reports'), 'ReportsPage');
const ReportReviewPage = lazyNamed(() => import('./pages/app/Reports'), 'ReportReviewPage');
const PlanWizard = lazyNamed(() => import('./pages/app/PlanWizard'), 'PlanWizard');
const VitaminDPage = lazyNamed(() => import('./pages/app/VitaminD'), 'VitaminDPage');
const VitaminDResultPage = lazyNamed(() => import('./pages/app/VitaminD'), 'VitaminDResultPage');
const ProductsPage = lazyNamed(() => import('./pages/app/Products'), 'ProductsPage');
const ProductDetailPage = lazyNamed(() => import('./pages/app/Products'), 'ProductDetailPage');
const ComparePage = lazyNamed(() => import('./pages/app/Products'), 'ComparePage');
const ProgressPage = lazyNamed(() => import('./pages/app/Progress'), 'ProgressPage');
const AssistantPage = lazyNamed(() => import('./pages/app/Assistant'), 'AssistantPage');
const LearnPage = lazyNamed(() => import('./pages/app/Learn'), 'LearnPage');
const LearnArticlePage = lazyNamed(() => import('./pages/app/Learn'), 'LearnArticlePage');
const ShopPage = lazyNamed(() => import('./pages/app/Shop'), 'ShopPage');
const CartPage = lazyNamed(() => import('./pages/app/Shop'), 'CartPage');
const CheckoutPage = lazyNamed(() => import('./pages/app/Shop'), 'CheckoutPage');
const OrdersPage = lazyNamed(() => import('./pages/app/Shop'), 'OrdersPage');
const ProfilePage = lazyNamed(() => import('./pages/app/Account'), 'ProfilePage');
const SettingsPage = lazyNamed(() => import('./pages/app/Account'), 'SettingsPage');
const AdminPage = lazyNamed(() => import('./pages/app/Admin'), 'AdminPage');

/** Where to go after signing in: the page that asked for it, including its query string, or the dashboard. */
const returnPath = (state: { from?: Partial<Location> } | null): string =>
  state?.from?.pathname ? `${state.from.pathname}${state.from.search ?? ''}${state.from.hash ?? ''}` : '/app';

const RequireAuth: React.FC<{ children: React.ReactNode; staff?: boolean }> = ({ children, staff }) => {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <div className="p-10"><Spinner /></div>;
  if (!user) return <Navigate to="/login" state={{ from: location }} replace />;
  if (staff && user.role === 'user') return <Navigate to="/app" replace />;
  return <>{children}</>;
};

const GuestOnly: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth();
  const { state } = useLocation();
  if (loading) return <div className="p-10"><Spinner /></div>;
  return user ? <Navigate to={returnPath(state)} replace /> : <>{children}</>;
};

const S: React.FC<{ children: React.ReactNode }> = ({ children }) => <Suspense fallback={<PageLoader />}>{children}</Suspense>;

export const App: React.FC = () => (
  <>
  <RouteEffects />
  <Routes>
    <Route element={<PublicLayout />}>
      <Route path="/" element={<Home />} />
      <Route path="/how-it-works" element={<HowItWorks />} />
      <Route path="/anaemia" element={<AnaemiaPage />} />
      <Route path="/vitamin-d" element={<VitaminDInfoPage />} />
      <Route path="/about" element={<AboutPage />} />
      <Route path="/contact" element={<ContactPage />} />
      <Route path="/disclaimer" element={<LegalPage kind="disclaimer" />} />
      <Route path="/privacy" element={<LegalPage kind="privacy" />} />
      <Route path="/terms" element={<LegalPage kind="terms" />} />
      <Route path="*" element={<NotFound />} />
    </Route>
    <Route element={<GuestOnly><AuthLayout /></GuestOnly>}>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />
    </Route>
    <Route path="/app" element={<RequireAuth><AppLayout /></RequireAuth>}>
      <Route index element={<S><Dashboard /></S>} />
      <Route path="reports" element={<S><ReportsPage /></S>} />
      <Route path="reports/:id" element={<S><ReportReviewPage /></S>} />
      <Route path="plan/new" element={<S><PlanWizard /></S>} />
      <Route path="vitamin-d" element={<S><VitaminDPage /></S>} />
      <Route path="vitamin-d/:id" element={<S><VitaminDResultPage /></S>} />
      <Route path="products" element={<S><ProductsPage /></S>} />
      <Route path="products/compare" element={<S><ComparePage /></S>} />
      <Route path="products/:id" element={<S><ProductDetailPage /></S>} />
      <Route path="progress" element={<S><ProgressPage /></S>} />
      <Route path="assistant" element={<S><AssistantPage /></S>} />
      <Route path="learn" element={<S><LearnPage /></S>} />
      <Route path="learn/:slug" element={<S><LearnArticlePage /></S>} />
      <Route path="shop" element={<S><ShopPage /></S>} />
      <Route path="cart" element={<S><CartPage /></S>} />
      <Route path="checkout" element={<S><CheckoutPage /></S>} />
      <Route path="orders" element={<S><OrdersPage /></S>} />
      <Route path="profile" element={<S><ProfilePage /></S>} />
      <Route path="settings" element={<S><SettingsPage /></S>} />
      <Route path="admin" element={<RequireAuth staff><S><AdminPage /></S></RequireAuth>} />
      <Route path="*" element={<NotFound />} />
    </Route>
  </Routes>
  </>
);
