import { Link } from "react-router-dom";
import { useEffect, useState } from "react";

export default function Sidebar({ uploadCompleted }) {
  const token = sessionStorage.getItem("token");
  const role = sessionStorage.getItem("role");

  // Internal reactive state
  const [localUploadCompleted, setLocalUploadCompleted] = useState(
    sessionStorage.getItem("upload_completed") === "true"
  );

  useEffect(() => {
    const syncUploadStatus = () => {
      setLocalUploadCompleted(
        sessionStorage.getItem("upload_completed") === "true"
      );
    };

    // Run once on mount
    syncUploadStatus();

    // Listen for upload completion
    window.addEventListener("uploadCompleted", syncUploadStatus);

    return () => {
      window.removeEventListener("uploadCompleted", syncUploadStatus);
    };
  }, []);

  const canAccessTimetable =
    token && (uploadCompleted || localUploadCompleted);

  return (
    <div className="w-64 fixed left-0 top-0 h-screen bg-gray-800 text-white p-5">
      <h1 className="text-xl font-bold mb-6">Timetable System</h1>

      <nav className="flex flex-col space-y-4">
  {role === "admin" && (
    <>
      {/* Admin Upload */}
      <Link
        to="/upload"
        className="px-3 py-2 rounded hover:bg-gray-700 cursor-pointer transition"
      >
        Admin Upload
      </Link>

      {/* Timetable Generation */}
      {canAccessTimetable ? (
        <Link
          to="/timetable"
          className="px-3 py-2 rounded bg-gray-800 hover:bg-green-700 cursor-pointer transition"
        >
          Timetable Generation
        </Link>
      ) : (
        <span
          className="px-3 py-2 rounded bg-gray-600 text-gray-300 cursor-not-allowed opacity-60 border-l-4 border-gray-500"
          title="Finish uploading all CSV files first"
        >
          Timetable Generation
        </span>
      )}
    </>
  )}
</nav>
    </div>
  );
}
