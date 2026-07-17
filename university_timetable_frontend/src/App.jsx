import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
  useLocation,
} from "react-router-dom";
import { useState, useEffect } from "react";

import Sidebar from "./components/Sidebar";
import AdminUploadPage from "./pages/AdminUploadPage";
import ViewTimetablePage from "./pages/ViewTimetablePage";
import LoginPage from "./pages/LoginPage";
import SignupPage from "./pages/SignupPage";
import ProtectedRoute from "./ProtectedRoute";
import StudentPage from "./pages/StudentPage";
import API_BASE_URL from "./api/api";

/* =======================
   Layout Wrapper
======================= */
function Layout({ token, uploadCompleted, children }) {
  const location = useLocation();
  const hideSidebar = ["/login", "/signup"].includes(location.pathname);

  return (
    <div className="flex">
      {token && !hideSidebar && (
        <Sidebar uploadCompleted={uploadCompleted} />
      )}
      <div className={token && !hideSidebar ? "ml-64 w-full" : "w-full"}>
        {children}
      </div>
    </div>
  );
}

/* =======================
   Main App
======================= */
export default function App() {
  // ✅ قراءة التوكن مباشرة
  const [token, setToken] = useState(
    sessionStorage.getItem("token")
  );

  const [uploadCompleted, setUploadCompleted] = useState(
    sessionStorage.getItem("upload_completed") === "true"
  );

  // متابعة حالة الرفع
  useEffect(() => {
    const onUploadCompleted = () => {
      setUploadCompleted(
        sessionStorage.getItem("upload_completed") === "true"
      );
    };

    window.addEventListener("uploadCompleted", onUploadCompleted);

    return () => {
      window.removeEventListener("uploadCompleted", onUploadCompleted);
    };
  }, []);

  return (
    <Router>
      <Layout token={token} uploadCompleted={uploadCompleted}>
        <Routes>

          {/* ✅ FIXED ROOT */}
          <Route
            path="/"
            element={
              token ? (
                <Navigate to="/upload" replace />
              ) : (
                <Navigate to="/login" replace />
              )
            }
          />

          {/* Auth pages */}
          <Route
            path="/login"
            element={<LoginPage setToken={setToken} />}
          />

          <Route
            path="/signup"
            element={<SignupPage setToken={setToken} />}
          />

          {/* Admin pages */}
          <Route
            path="/upload"
            element={
              <ProtectedRoute token={token}>
                <AdminUploadPage />
              </ProtectedRoute>
            }
          />

          <Route
            path="/timetable"
            element={
              <ProtectedRoute token={token}>
                <ViewTimetablePage />
              </ProtectedRoute>
            }
          />

          {/* Student page */}
          <Route
            path="/student"
            element={
              <ProtectedRoute token={token}>
                <StudentPage />
              </ProtectedRoute>
            }
          />

          {/* Fallback */}
          <Route path="*" element={<Navigate to="/login" replace />} />

        </Routes>
      </Layout>
    </Router>
  );
}