import API_BASE_URL from "./api";

// helper to get token
function getAuthHeaders() {
  const token = localStorage.getItem("token");

  return {
    "Content-Type": "application/json",
    Authorization: `Bearer ${token}`,
  };
}

// =============================
// Generate timetable
// =============================
export async function generateTimetable() {
  const response = await fetch(`${API_BASE_URL}/generate`, {
    method: "POST",
    headers: getAuthHeaders(),
  });

  if (!response.ok) {
    throw new Error("Failed to generate timetable");
  }

  return response.json();
}

// =============================
// Optimize timetable
// =============================
export async function optimizeTimetable(mode) {
  const response = await fetch(
    `${API_BASE_URL}/optimize?mode=${mode}`,
    {
      method: "POST",
      headers: getAuthHeaders(),
    }
  );

  if (!response.ok) {
    throw new Error("Optimization failed");
  }

  return response.json();
}

// =============================
// Download generated timetable
// (always version 1)
// =============================
export async function downloadGeneratedTimetable() {
  const response = await fetch(`${API_BASE_URL}/export/generated`, {
    headers: getAuthHeaders(),
  });

  if (!response.ok) {
    throw new Error("Download failed");
  }

  return response.blob();
}

// =============================
// Download optimized timetable
// (latest version)
// =============================
export async function downloadOptimizedTimetable() {
  const response = await fetch(`${API_BASE_URL}/export/optimized`, {
    headers: getAuthHeaders(),
  });

  if (!response.ok) {
    throw new Error("Download failed");
  }

  return response.blob();
}