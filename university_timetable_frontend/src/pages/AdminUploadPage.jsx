import { useState } from "react";
import API_BASE_URL from "../api/api";

export default function AdminUploadPage() {
  const templates = [
    { file: "levels.csv", label: "Levels", order: 1 },
    { file: "groups.csv", label: "Groups", order: 2 },
    { file: "subgroups.csv", label: "Subgroups", order: 3 },
    { file: "staff.csv", label: "Staff", order: 4 },
    { file: "doctors.csv", label: "Doctors", order: 5 },
    { file: "assistant_lecturers.csv", label: "Assistant Lecturers", order: 6 },
    { file: "rooms.csv", label: "Rooms", order: 7 },
    { file: "periods.csv", label: "Periods", order: 8 },
    { file: "staff_availability.csv", label: "Staff Availability", order: 9 },
  ];

  const [datasetId, setDatasetId] = useState(
    sessionStorage.getItem("dataset_id") || null
  );
  const [uploads, setUploads] = useState({});
  const [status, setStatus] = useState({});

  const canUpload = (template) => {
    if (!datasetId) return false;
    if (template.order === 1) return true;

    const previous = templates.find(
      (t) => t.order === template.order - 1
    );

    return previous
      ? status[previous.file] === "✔ Uploaded"
      : false;
  };

  /* ===========================
     ✅ filename validation
  =========================== */
  const handleFileChange = (fileName, file) => {
    if (file && file.name !== fileName) {
      alert(`Wrong file selected.\nExpected file: ${fileName}`);
      return;
    }
    setUploads((prev) => ({ ...prev, [fileName]: file }));
  };

  const startNewDataset = async () => {
    const token = sessionStorage.getItem("token");

    const res = await fetch(`${API_BASE_URL}/datasets/create`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
      },
    });

    const data = await res.json();

    if (data.dataset_id) {
      sessionStorage.setItem("dataset_id", data.dataset_id);
      sessionStorage.removeItem("upload_completed");

      setDatasetId(data.dataset_id);
      setUploads({});
      setStatus({});
      alert("New dataset started successfully");
    } else {
      alert("Failed to start new dataset");
    }
  };

  /* ===========================
     ✅ show backend error message (columns, etc.)
  =========================== */
  const uploadSingle = async (fileName) => {
    if (!datasetId) {
      alert("Please start a dataset first.");
      return;
    }

    const file = uploads[fileName];
    const token = sessionStorage.getItem("token");

    if (!file) {
      alert("Please select a file first");
      return;
    }

    const formData = new FormData();
    formData.append("files", file);

    const res = await fetch(
      `${API_BASE_URL}/import/import/upload?dataset_id=${datasetId}`,
      {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
        },
        body: formData,
      }
    );

    if (!res.ok) {
      let errorMsg = "Invalid CSV file.";

      try {
        const data = await res.json();
        if (data?.detail) {
          errorMsg = data.detail;
        }
      } catch {}

      alert(
        `Upload failed for ${fileName}\n\n${errorMsg}\n\n` +
          "Please make sure:\n" +
          "- Column names are EXACT\n" +
          "- No extra columns\n" +
          "- No missing columns"
      );

      setStatus((prev) => ({
        ...prev,
        [fileName]: "❌ Failed",
      }));
      return;
    }

    setStatus((prev) => {
      const updated = {
        ...prev,
        [fileName]: "✔ Uploaded",
      };

      const allUploaded = templates.every(
        (t) => updated[t.file] === "✔ Uploaded"
      );

      if (allUploaded) {
        sessionStorage.setItem("upload_completed", "true");

        window.dispatchEvent(new Event("uploadCompleted"));
      }

      return updated;
    });
  };

  return (
    <div className="p-8 max-w-6xl mx-auto">
      <h1 className="text-3xl font-bold mb-6">Admin Upload Page</h1>

      {/* ===========================
         📌 INSTRUCTIONS – RESTORED AS REQUESTED
      =========================== */}
      <div className="mb-6 border-l-4 border-blue-500 bg-blue-50 p-4 rounded">
        <h2 className="text-lg font-semibold mb-2 text-blue-800">
          📌 Instructions – Please Read Carefully
        </h2>

        <ul className="list-disc pl-6 text-sm text-blue-900 space-y-2">
          <li>
            You must start a <strong>new dataset</strong> before downloading or
            uploading any CSV files.
          </li>
          <li>
            Each dataset represents one semester or one scheduling scenario.
          </li>
          <li>
            CSV files must be uploaded in the <strong>exact order</strong> shown
            on the page.
          </li>
          <li>
            Uploading files out of order is <strong>not allowed</strong>.
          </li>
          <li>
            Some CSV templates include an <strong>example row</strong> to
            demonstrate correct formatting.
          </li>
          <li className="text-red-700 font-semibold">
            ⚠ The example row MUST be deleted before uploading the file.
          </li>
        </ul>

        <div className="mt-4 p-3 bg-yellow-100 border-l-4 border-yellow-500 rounded">
          <p className="text-sm font-semibold text-yellow-800 mb-1">
            ⚠ Important Notes
          </p>
          <ul className="list-disc pl-5 text-sm text-yellow-900 space-y-1">
            <li>Do <strong>NOT</strong> change the CSV file name.</li>
            <li>Do <strong>NOT</strong> rename, remove, or add any columns.</li>
            <li>The column names must remain exactly as provided.</li>
          </ul>
        </div>

        <div className="mt-4">
          <p className="text-sm font-semibold mb-2 text-blue-800">
            Example Row (for guidance only – delete before upload):
          </p>
          <img
            src={`${import.meta.env.BASE_URL}csv_example.png`}
            alt="CSV example row"
            className="border rounded shadow max-w-full max-h-60 object-contain"
          />
        </div>
      </div>

      {!datasetId && (
        <p className="mb-4 text-red-600 font-semibold">
          ⚠ You must start a new dataset before downloading or uploading any CSV
          files.
        </p>
      )}

      <button
        onClick={startNewDataset}
        disabled={!!datasetId}
        className={`px-4 py-2 rounded mb-8 text-white ${
          datasetId
            ? "bg-gray-400 cursor-not-allowed"
            : "bg-purple-600 hover:bg-purple-700"
        }`}
      >
        Start New Dataset
      </button>

      {datasetId && (
        <>
          <h2 className="text-xl font-semibold mb-6">
            Upload CSV Files
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {templates.map((template) => (
              <div
                key={template.file}
                className="border p-5 rounded-lg bg-white shadow"
              >
                <p className="text-sm text-gray-500 mb-1">
                  Step {template.order}
                </p>

                <h3 className="text-lg font-semibold mb-3">
                  {template.label}
                </h3>

                <a
                  href={`/templates/${template.file}`}
                  download
                  className="inline-block mb-4 bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700"
                >
                  ⬇ Download {template.file}
                </a>

                <input
                  type="file"
                  accept=".csv"
                  disabled={!canUpload(template)}
                  className={`block w-full border p-2 rounded mb-3 ${
                    canUpload(template)
                      ? ""
                      : "bg-gray-100 cursor-not-allowed"
                  }`}
                  onChange={(e) =>
                    handleFileChange(template.file, e.target.files[0])
                  }
                />

                <button
                  onClick={() => uploadSingle(template.file)}
                  disabled={
                    !canUpload(template) ||
                    status[template.file] === "✔ Uploaded"
                  }
                  className={`w-full px-4 py-2 rounded text-white ${
                    canUpload(template) &&
                    status[template.file] !== "✔ Uploaded"
                      ? "bg-green-600 hover:bg-green-700"
                      : "bg-gray-400 cursor-not-allowed"
                  }`}
                >
                  Upload
                </button>

                {status[template.file] && (
                  <p className="mt-2 font-semibold">
                    {status[template.file]}
                  </p>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
