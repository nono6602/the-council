import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
import { AppShell } from "./components/AppShell";
import { PageLoader } from "./components/ui";
import { Link } from "react-router-dom";
import { ArrowRight, Compass } from "lucide-react";
import { useApp } from "./lib/app-context";

const HomePage = lazy(() => import("./pages/HomePage").then((module) => ({ default: module.HomePage })));
const ChamberPage = lazy(() =>
  import("./pages/ChamberPage").then((module) => ({ default: module.ChamberPage })),
);
const ReviewPage = lazy(() =>
  import("./pages/ReviewPage").then((module) => ({ default: module.ReviewPage })),
);
const ReportPage = lazy(() =>
  import("./pages/ReportPage").then((module) => ({ default: module.ReportPage })),
);
const HistoryPage = lazy(() =>
  import("./pages/HistoryPage").then((module) => ({ default: module.HistoryPage })),
);
const PreferencesPage = lazy(() =>
  import("./pages/PreferencesPage").then((module) => ({ default: module.PreferencesPage })),
);
const SettingsPage = lazy(() =>
  import("./pages/SettingsPage").then((module) => ({ default: module.SettingsPage })),
);
const ManualPage = lazy(() =>
  import("./pages/ManualPage").then((module) => ({ default: module.ManualPage })),
);

function NotFoundPage() {
  const { choose } = useApp();
  return (
    <div className="page-state">
      <Compass size={30} aria-hidden="true" />
      <p className="eyebrow">404 · OFF THE RECORD</p>
      <h2>{choose("这扇门不在议会里。", "This door is not part of the chamber.")}</h2>
      <p>
        {choose(
          "地址可能已经改变，或这份记录从未存在。",
          "The address may have changed, or this record never existed.",
        )}
      </p>
      <Link to="/" className="btn btn--primary btn--md">
        <span>{choose("回到首页", "Return home")}</span>
        <ArrowRight size={16} aria-hidden="true" />
      </Link>
    </div>
  );
}

export default function App() {
  return (
    <Suspense
      fallback={
        <PageLoader
          label="正在打开 THE COUNCIL…"
        />
      }
    >
      <Routes>
        <Route element={<AppShell />}>
          <Route index element={<HomePage />} />
          <Route path="chamber/:id" element={<ChamberPage />} />
          <Route path="review/:id" element={<ReviewPage />} />
          <Route path="report/:id" element={<ReportPage />} />
          <Route path="history" element={<HistoryPage />} />
          <Route path="preferences" element={<PreferencesPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="manual" element={<ManualPage />} />
          <Route path="*" element={<NotFoundPage />} />
        </Route>
      </Routes>
    </Suspense>
  );
}

