import { useState } from "react";
import { useNavigate } from "react-router-dom";
import API_BASE_URL from "../api/api";

export default function SignupPage({ setToken }) {
  const navigate = useNavigate();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSignup = async () => {
    setMessage("");

    if (!username) {
      setMessage("Username is required");
      return;
    }

    if (!password) {
      setMessage("Password is required");
      return;
    }

    if (password.length < 6) {
      setMessage("Password must be at least 6 characters");
      return;
    }

    setLoading(true);

    try {
      // 1️⃣ SIGNUP
      const res = await fetch(`${API_BASE_URL}/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });

      const data = await res.json();

      if (!res.ok) {
        setMessage(data.detail || "Signup failed");
        return;
      }

      // 2️⃣ AUTO LOGIN
      const loginRes = await fetch(`${API_BASE_URL}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });

      const loginData = await loginRes.json();

      if (!loginRes.ok) {
        setMessage("Account created. Please login.");
        navigate("/login");
        return;
      }

      // 3️⃣ STORE TOKEN
      sessionStorage.setItem("token", loginData.access_token);
      setToken(loginData.access_token);

      // 4️⃣ REDIRECT
      navigate("/upload");

    } catch (err) {
      console.error("❌ SIGNUP ERROR:", err);
      setMessage("Unable to connect to server");
    } finally {
      setLoading(false);
    }
  };

  return (
  <div className="min-h-screen bg-slate-100 flex items-center justify-center p-6">
    <div className="w-full max-w-6xl bg-white rounded-3xl shadow-2xl overflow-hidden grid grid-cols-1 lg:grid-cols-5">

      {/* Left Side */}
      <div className="hidden lg:flex lg:col-span-2 flex-col justify-center bg-gradient-to-br from-blue-700 to-indigo-800 text-white p-14">

        <div className="w-16 h-16 rounded-2xl bg-white/20 flex items-center justify-center text-3xl mb-8 backdrop-blur-sm">
          🎓
        </div>

        <p className="uppercase tracking-[5px] text-blue-200 text-sm font-semibold">
          INTELLIGENT
        </p>

        <h1 className="mt-4 text-4xl font-bold leading-tight">
          University Timetabling
          <br />
          <span className="text-blue-100">& Optimization System</span>
        </h1>

        <div className="w-20 h-1 bg-blue-300 rounded-full my-8"></div>

        <p className="text-lg leading-8 text-blue-100">
          Create an administrator account to manage datasets,
          generate timetables, and optimize university schedules.
        </p>

        <div className="mt-12 space-y-6">

          <div>
            <h3 className="font-semibold text-xl">
              📅 Timetable Generation
            </h3>
            <p className="text-blue-100">
              Generate conflict-free university timetables.
            </p>
          </div>

          <div>
            <h3 className="font-semibold text-xl">
              ⚙️ Optimization
            </h3>
            <p className="text-blue-100">
              Improve schedules using optimization techniques.
            </p>
          </div>

          <div>
            <h3 className="font-semibold text-xl">
              🔒 Secure Administration
            </h3>
            <p className="text-blue-100">
              Manage your university data securely.
            </p>
          </div>

        </div>

      </div>

      {/* Right Side */}

      <div className="flex lg:col-span-3 items-center justify-center p-12">

        <div className="w-full max-w-md">

          <div className="mx-auto mb-8 flex h-20 w-20 items-center justify-center rounded-full bg-blue-50 shadow-md border border-blue-100">
            🏛️
          </div>

          <h2 className="text-4xl font-bold mb-2">
            Create Admin Account
          </h2>

          <p className="text-gray-500 mb-8">
            Register a new administrator account to access the university management dashboard.
          </p>

          <label className="block mb-1 text-sm font-semibold text-gray-700">
            Email / Username
          </label>

          <input
            type="text"
            placeholder="Enter your email or username"
            className="
              w-full
              rounded-2xl
              border
              border-gray-300
              px-5
              py-4
              mb-6
              outline-none
              transition
              focus:border-blue-500
              focus:ring-4
              focus:ring-blue-100
            "
            value={username}
            onChange={(e) => {
              setUsername(e.target.value);
              setMessage("");
            }}
          />

          <label className="block mb-1 text-sm font-semibold text-gray-700">
            Password
          </label>

          <input
            type="password"
            placeholder="Create a password"
            className="
              w-full
              rounded-2xl
              border
              border-gray-300
              px-5
              py-4
              mb-6
              outline-none
              transition
              focus:border-blue-500
              focus:ring-4
              focus:ring-blue-100
            "
            value={password}
            onChange={(e) => {
              setPassword(e.target.value);
              setMessage("");
            }}
          />

          <button
            onClick={handleSignup}
            disabled={loading}
            className={`w-full rounded-xl p-4 text-white font-semibold transition ${
              loading
                ? "bg-gray-400"
                : "bg-blue-600 hover:bg-blue-700"
            }`}
          >
            {loading ? "Creating account..." : "Create Account"}
          </button>

          {message && (
            <p className="mt-5 text-center font-medium text-blue-600">
              {message}
            </p>
          )}

          <p
            className="mt-8 text-center text-blue-600 cursor-pointer hover:underline"
            onClick={() => navigate("/login")}
          >
            Already have an account? Login
          </p>

        </div>

      </div>

    </div>
  </div>
);
}