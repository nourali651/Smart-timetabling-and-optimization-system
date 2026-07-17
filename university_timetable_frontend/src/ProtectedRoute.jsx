import { Navigate, useLocation } from "react-router-dom";

export default function ProtectedRoute({ token, children }) {
  const location = useLocation();

  // 🔒 Not logged in → always go to login
  if (!token) {
    return <Navigate to="/login" replace />;
  }

  /**
   * Upload completion flag
   * This MUST be set to "true" only when all uploads are finished
   */
  const uploadCompleted =
    sessionStorage.getItem("upload_completed") === "true";

  /**
   * 🚫 Block timetable access until uploads are finished
   */
  if (
    location.pathname.startsWith("/timetable") &&
    !uploadCompleted
  ) {
    return <Navigate to="/upload" replace />;
  }

  return children;
}
