import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { loginUser } from "../api/auth";

export default function LoginPage({ setToken }) {
  const navigate = useNavigate();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [isSuccess, setIsSuccess] = useState(false);
  const [loading, setLoading] = useState(false);
  const [portal, setPortal] = useState("student");

  const handleLogin = async () => {
    setMessage("");
    setIsSuccess(false);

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
      const data = await loginUser({ username, password });

      // 🔐 store token
      sessionStorage.setItem("token", data.access_token);
      setToken(data.access_token);

      // 🧠 store role
      sessionStorage.setItem("role", data.role);

      // ✅ REQUIRED RESET (DO NOT REMOVE)
      sessionStorage.removeItem("dataset_id");
      sessionStorage.removeItem("upload_completed");

      setMessage("Login successful!");
      setIsSuccess(true);

      // ✅ CHANGED: use redirect_to from backend instead of hardcoded paths
      navigate(data.redirect_to);

    } catch (err) {
      setMessage("Invalid username or password");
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
          Advanced scheduling and timetable optimization
          for students and administrators.
        </p>

        <div className="mt-12 space-y-6">

          <div>
            <h3 className="font-semibold text-xl">
              📅 Efficient Scheduling
            </h3>

            <p className="text-blue-100">
              Automatically generate optimized timetables.
            </p>
          </div>

          <div>
            <h3 className="font-semibold text-xl">
              🧠 Student Optimization
            </h3>

            <p className="text-blue-100">
              Reduce gaps and improve personal schedules.
            </p>
          </div>

          <div>
            <h3 className="font-semibold text-xl">
              🔒 Secure Login
            </h3>

            <p className="text-blue-100">
              Separate access for administrators and students.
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
            University Portal
          </h2>

          <p className="text-gray-500 mb-8">
            {portal === "student"
              ? "Sign in using your Student ID and password."
              : "Sign in using your administrator account."}
          </p>

          <div className="mt-10 mb-8">

            <p className="text-center font-semibold text-gray-700 mb-4">
              Choose your portal
            </p>

            <div className="grid grid-cols-2 rounded-xl overflow-hidden border border-gray-300">

              <button
              type="button"
              onClick={() => setPortal("student")}
              className={`py-4 font-semibold transition ${
                portal === "student"
                  ? "bg-blue-600 text-white"
                  : "bg-white text-gray-700 hover:bg-gray-100"
              }`}
              >
                👩‍🎓 Student
              </button>


                <button
                type="button"
                onClick={() => setPortal("admin")}
                className={`py-4 font-semibold transition ${
                  portal === "admin"
                    ? "bg-blue-600 text-white"
                    : "bg-white text-gray-700 hover:bg-gray-100"
                }`}
                >
                  🧑‍💼 Admin
                  </button>

                </div>
                </div>


                <label className="block mb-1 text-sm font-semibold text-gray-700">
                  {portal === "student" ? "Student ID" : "Email / Username"}
                </label>

          <input
            type="text"
            placeholder={
              portal === "student"
                ? "Enter your Student ID"
                : "Enter your Email or Username"
            }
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
           placeholder="Enter your password"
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
            onClick={handleLogin}
            disabled={loading}
            className={`w-full rounded-xl p-4 text-white font-semibold transition ${
              loading
                ? "bg-gray-400"
                : "bg-blue-600 hover:bg-blue-700"
            }`}
          >
            {loading ? "Logging in..." : "Login"}
          </button>

      {message && (
        <p
          className={`mt-5 text-center font-medium ${
            isSuccess ? "text-green-600" : "text-red-600"
          }`}
        >
          {message}
        </p>
      )}

      {portal === "admin" && (
        <p
          className="mt-8 text-center text-blue-600 cursor-pointer hover:underline"
          onClick={() => navigate("/signup")}
        >
          Don't have an account? Sign up
        </p>
      )}

        </div>

      </div>

    </div>
  </div>
);
}
