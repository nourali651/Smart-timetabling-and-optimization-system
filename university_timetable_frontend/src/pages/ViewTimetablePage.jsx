import { useState } from "react";

const API_BASE = "http://127.0.0.1:8000/api";

export default function ViewTimetablePage() {
  const [levels, setLevels] = useState([]);
  const [selectedLevel, setSelectedLevel] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [csvRows, setCsvRows] = useState([]);

  // optimization states
  const [optimizationMode, setOptimizationMode] = useState("balanced");
  const [optimizationResult, setOptimizationResult] = useState(null);

  /* ================= FETCH CSV & EXTRACT LEVELS ================= */
  const fetchCSVAndLevels = async () => {
    const token = sessionStorage.getItem("token");
    if (!token) return;

    try {
      const response = await fetch(
        `${API_BASE}/timetable/export`,
        {
          headers: {
            Authorization: "Bearer " + token,
          },
        }
      );

      if (!response.ok) return;

      const text = await response.text();
      const lines = text.split("\n").filter(Boolean);
      const headers = lines[0].split(",");

      const rows = lines.slice(1).map((line) => {
        const values = line.split(",");
        const obj = {};
        headers.forEach((h, i) => (obj[h.trim()] = values[i]?.trim()));
        return obj;
      });

      setCsvRows(rows);

      const uniqueLevels = [
        ...new Set(rows.map((r) => r.level).filter(Boolean)),
      ].sort();

      setLevels(uniqueLevels);
    } catch {
      setMessage("Failed to load timetable data.");
    }
  };

  /* ================= GENERATE TIMETABLE ================= */
  const handleGenerate = async () => {
    const token = sessionStorage.getItem("token");
    if (!token) {
      alert("Please login first.");
      return;
    }

    setLoading(true);
    setMessage("");
    setLevels([]);
    setCsvRows([]);

    try {
      const response = await fetch(
        `${API_BASE}/timetable/generate`,
        {
          method: "POST",
          headers: {
            Authorization: "Bearer " + token,
          },
        }
      );

      if (response.ok) {
        setMessage("Timetable generated successfully.");
        await fetchCSVAndLevels();
      } else {
        setMessage("Generation failed.");
      }
    } catch {
      setMessage("Error contacting backend.");
    }

    setLoading(false);
  };

  /* ================= OPTIMIZE TIMETABLE ================= */
  const handleOptimize = async () => {
    const token = sessionStorage.getItem("token");

    const response = await fetch(
      `${API_BASE}/timetable/optimize?mode=${optimizationMode}`,
      {
        method: "POST",
        headers: {
          Authorization: "Bearer " + token,
        },
      }
    );

    if (!response.ok) {
      setMessage("Optimization failed.");
      return;
    }

    const data = await response.json();
    setOptimizationResult(data);
  };

  /* ================= DOWNLOAD GENERATED TIMETABLE ================= */
  const downloadGeneratedTimetable = async () => {
    const token = sessionStorage.getItem("token");

    const response = await fetch(
      `${API_BASE}/timetable/export/generated`,
      {
        headers: {
          Authorization: "Bearer " + token,
        },
      }
    );

    if (!response.ok) {
      alert("Generated timetable not found.");
      return;
    }

    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);

    const a = document.createElement("a");
    a.href = url;
    a.download = "generated_timetable_v1.csv";
    a.click();

    window.URL.revokeObjectURL(url);
  };

  /* ================= DOWNLOAD OPTIMIZED TIMETABLE ================= */
  const downloadOptimizedTimetable = async () => {
    const token = sessionStorage.getItem("token");

    const response = await fetch(
      `${API_BASE}/timetable/export/optimized`,
      {
        headers: {
          Authorization: "Bearer " + token,
        },
      }
    );

    if (!response.ok) {
      alert("No optimized timetable found.");
      return;
    }

    const blob = await response.blob();
    const url = window.URL.createObjectURL(blob);

    const a = document.createElement("a");
    a.href = url;
    a.download = "optimized_timetable.csv";
    a.click();

    window.URL.revokeObjectURL(url);
  };

  /* ================= DOWNLOAD CSV ================= */
  const downloadCSV = (rows, filename) => {
    if (!rows.length) return;

    const headers = Object.keys(rows[0]);
    const csvContent = [
      headers.join(","),
      ...rows.map((r) => headers.map((h) => r[h]).join(",")),
    ].join("\n");

    const blob = new Blob([csvContent], { type: "text/csv" });
    const url = window.URL.createObjectURL(blob);

    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    window.URL.revokeObjectURL(url);
  };

  return (
    <div className="p-8 max-w-6xl mx-auto">

      <h1 className="text-3xl font-bold mb-2 text-gray-800">
        Timetable Generation
      </h1>

      <p className="text-gray-600 mb-8">
        Generate the timetable and download it as CSV files.
      </p>

      {/* ================= ACTION BUTTONS ================= */}
      <div className="flex gap-4 mb-6">

        <button
          onClick={handleGenerate}
          disabled={loading}
          className="bg-indigo-600 text-white px-6 py-3 rounded-lg hover:bg-indigo-700 disabled:bg-gray-400"
        >
          {loading ? "Generating..." : "Generate Timetable"}
        </button>

        {/* ALWAYS visible */}
        <button
          onClick={downloadGeneratedTimetable}
          className="bg-gray-700 text-white px-6 py-3 rounded-lg hover:bg-gray-800"
        >
          Download Generated Timetable
        </button>

        {/* Only if rows exist */}
        {csvRows.length > 0 && (
          <button
            onClick={() => downloadCSV(csvRows, "timetable_full.csv")}
            className="bg-emerald-600 text-white px-6 py-3 rounded-lg hover:bg-emerald-700"
          >
            Download Full CSV
          </button>
        )}

      </div>

      {/* ================= MESSAGE ================= */}
      {message && (
        <div className="mb-6 p-4 rounded-lg bg-green-100 text-green-800">
          {message}
        </div>
      )}

      {/* ================= LEVEL CSV ================= */}
      {levels.length > 0 && (
        <div className="mb-6 flex items-center gap-4">

          <label className="font-semibold text-gray-700">
            Select Level:
          </label>

          <select
            className="border px-3 py-2 rounded"
            value={selectedLevel}
            onChange={(e) => setSelectedLevel(e.target.value)}
          >
            <option value="">Choose level</option>
            {levels.map((lvl) => (
              <option key={lvl} value={lvl}>
                Level {lvl}
              </option>
            ))}
          </select>

          {selectedLevel && (
            <button
              onClick={() =>
                downloadCSV(
                  csvRows.filter((r) => r.level === selectedLevel),
                  `timetable_level_${selectedLevel}.csv`
                )
              }
              className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
            >
              Download Level {selectedLevel} CSV
            </button>
          )}

        </div>
      )}

      {/* ================= TIMETABLE OPTIMIZATION ================= */}

      <div className="mt-12 border-t pt-8">

        <h2 className="text-2xl font-bold mb-6 text-gray-800">
          Timetable Optimization
        </h2>

        <div className="flex items-center gap-4 mb-6">

          <select
            value={optimizationMode}
            onChange={(e) => setOptimizationMode(e.target.value)}
            className="border px-4 py-2 rounded"
          >
            <option value="balanced">Overall balanced</option>
            <option value="reduce_gaps">Reduce student gaps</option>
            <option value="balance_staff">Balance weekly workload</option>
          </select>

          <button
            onClick={handleOptimize}
            className="bg-purple-600 text-white px-6 py-2 rounded hover:bg-purple-700"
          >
            Optimize Timetable
          </button>

          <button
            onClick={downloadOptimizedTimetable}
            className="bg-green-600 text-white px-6 py-2 rounded hover:bg-green-700"
          >
            Download Optimized Timetable
          </button>

        </div>

        {optimizationResult && (
          <div className="bg-gray-100 p-4 rounded-lg">
            <p>
              Student gaps improvement:{" "}
              <b>{optimizationResult.student_gap_improvement_percent}%</b>
            </p>

            <p>
              Staff balance improvement:{" "}
              <b>{optimizationResult.staff_balance_improvement_percent}%</b>
            </p>

          </div>
        )}
      </div>

    </div>
  );
}

function TimetableTable({ schedule }) {
  return null;
}