import React, { useEffect, useState } from "react";

export default function StudentPage() {
  const [timetable, setTimetable] = useState([]);
  const [selected, setSelected] = useState({});
  const [myTable, setMyTable] = useState([]);

  const [optimizedTable, setOptimizedTable] = useState([]);
  
  const [loadingSave, setLoadingSave] = useState(false);
  const [loadingView, setLoadingView] = useState(false);
  const [loadingOptimize, setLoadingOptimize] = useState(false);

  const [preference, setPreference] = useState("");
  const [optimizationInfo, setOptimizationInfo] = useState(null);

  // 🧠 Prevent Conflict
  const isConflict = (day, start_time) => {
    for (let course in selected) {
      const lec = selected[course]?.lectureData;
      const sec = selected[course]?.sectionData;

      if (
        (lec && lec.day === day && lec.start_time === start_time) ||
        (sec && sec.day === day && sec.start_time === start_time)
      ) {
        return true;
      }
    }
    return false;
  };

  useEffect(() => {
    const fetchTimetable = async () => {
      try {
        const res = await fetch("http://127.0.0.1:8000/api/student/timetable", {
          headers: {
            Authorization: `Bearer ${sessionStorage.getItem("token")}`,
          },
        });

        const data = await res.json();
        setTimetable(data);
      } catch (err) {
        console.error(err);
      }
    };

    fetchTimetable();
  }, []);

  const handleViewMyTimetable = async () => {
    try {
      setLoadingView(true);

      const res = await fetch("http://127.0.0.1:8000/api/student/my-timetable", {
        headers: {
          Authorization: `Bearer ${sessionStorage.getItem("token")}`,
        },
      });

      const data = await res.json();
      setMyTable(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingView(false);
    }
  };

  const handleOptimize = async () => {
    try {
      setLoadingOptimize(true);

      const res = await fetch("http://127.0.0.1:8000/api/student/optimize", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${sessionStorage.getItem("token")}`,
        },
        body: JSON.stringify({
          preference,
        }),
      });

      const data = await res.json();

      console.log("OPTIMIZATION RESPONSE:", data);

      if (    
        data.best_timetable &&
        Array.isArray(data.best_timetable.timetable)
      ) {
        const optimizedTable =
        data.best_timetable.timetable.map((item) => ({
          ...item,
          day_of_week: item.day,
       }));



      setOptimizedTable(optimizedTable);
      setOptimizationInfo({
        score: data.best_timetable.score,
        days: data.best_timetable.days,
        gaps: data.best_timetable.gaps,
        late_lectures:
        data.best_timetable.late_lectures,
       });
      } 


    } catch (err) {
      console.error(err);
    } finally {
      setLoadingOptimize(false);
    }
  };

  // 🟢 GRID SETUP
  const days = ["saturday", "sunday", "monday", "tuesday", "wednesday", "thursday"];

  const timeSlots = [
    "08:45:00",
    "10:15:00",
    "11:45:00",
    "13:15:00",
    "14:45:00",
    "16:15:00",
    "18:45:00",
  ];

  const grid = {};
  days.forEach((d) => (grid[d] = {}));

  const optimizedGrid = {};
  days.forEach((d) => (optimizedGrid[d] = {}));

  optimizedTable.forEach((item) => {
    if (!optimizedGrid[item.day_of_week]) return;

    optimizedGrid[item.day_of_week][item.start_time] = item;
    });


  myTable.forEach((item) => {
    if (!grid[item.day_of_week]) return;
    grid[item.day_of_week][item.start_time] = item;
  });

  return (
    <div className="p-6">
      <h1 className="text-2xl font-bold mb-4">Registration</h1>

      {timetable.map((course, index) => (
        <div key={index} className="mb-6 border p-4 rounded">
          <h2 className="text-xl font-semibold">{course.course_name}</h2>

          {/* Lectures */}
          <div className="mt-2">
            <h3 className="font-semibold">Lectures:</h3>

            {course.lectures.map((lec, i) => {
              const value = `${lec.day}-${lec.start_time}`;
              const conflict = isConflict(lec.day, lec.start_time);

              return (
                <label key={i} style={{ display: "block", opacity: conflict ? 0.4 : 1 }}>
                  <input
                    type="radio"
                    disabled={conflict}
                    name={`lecture-${course.course_code}`}
                    checked={
                      selected[course.course_code]?.lectureData?.group_id === lec.group_id
                    }
                    onChange={() => {
                      setSelected((prev) => ({
                        ...prev,
                        [course.course_code]: {
                          lecture: value,
                          lectureData: lec,
                          section: prev[course.course_code]?.section || null,
                          sectionData: prev[course.course_code]?.sectionData || null,
                        },
                      }));
                    }}
                  />
                  <span className="font-semibold text-blue-600"> Group {lec.group}</span>
                  {" → "}
                  {lec.day} {lec.start_time} → {lec.end_time}
                </label>
              );
            })}
          </div>

          {/* Sections */}
          <div className="mt-2">
            <h3 className="font-semibold">Sections:</h3>

            {course.sections.map((sec, i) => {
              const value = `${sec.day}-${sec.start_time}`;
              const conflict = isConflict(sec.day, sec.start_time);

              return (
                <label key={i} style={{ display: "block", opacity: conflict ? 0.4 : 1 }}>
                  <input
                    type="radio"
                    disabled={conflict}
                    name={`section-${course.course_code}`}
                    checked={
                      selected[course.course_code]?.sectionData?.subgroup_id === sec.subgroup_id
                    }
                    onChange={() => {
                      setSelected((prev) => ({
                        ...prev,
                        [course.course_code]: {
                          section: value,
                          sectionData: sec,
                          lecture: prev[course.course_code]?.lecture || null,
                          lectureData: prev[course.course_code]?.lectureData || null,
                        },
                      }));
                    }}
                  />
                  <span className="font-semibold text-green-600"> Subgroup {sec.subgroup}</span>
                  {" → "}
                  {sec.day} {sec.start_time} → {sec.end_time}
                </label>
              );
            })}
          </div>
        </div>
      ))}

      {/* Save Buttons */}
      <div className="mb-6">
        <button
          className="bg-blue-600 text-white px-4 py-2 rounded"
          onClick={async () => {
            try {
              setLoadingSave(true);

              const formatted = Object.keys(selected).map((courseCode) => ({
                course_code: courseCode,
                lecture: selected[courseCode]?.lectureData,
                section: selected[courseCode]?.sectionData,
              }));

              await fetch("http://127.0.0.1:8000/api/student/register", {
                method: "POST",
                headers: {
                  "Content-Type": "application/json",
                  Authorization: `Bearer ${sessionStorage.getItem("token")}`,
                },
                body: JSON.stringify(formatted),
              });
            } catch (err) {
              console.error(err);
            } finally {
              setLoadingSave(false);
            }
          }}
        >
          {loadingSave ? "Saving..." : "Save Registration"}
        </button>

        <button
          className="ml-2 bg-green-600 text-white px-4 py-2 rounded"
          onClick={handleViewMyTimetable}
        >
          {loadingView ? "Loading..." : "View My Timetable"}
        </button>
      </div>

      {/* Optimization controls */}
      {myTable.length > 0 && (
        <div className="mb-6 border-t pt-4">
          <select
            value={preference}
            onChange={(e) => setPreference(e.target.value)}
            className="border p-2 rounded mr-2"
          >
            <option value="">Select Preference</option>
            <option value="minimize_days">Minimize Days</option>
            <option value="minimize_gaps">Minimize Gaps</option>
            <option value="prefer_morning">Prefer Morning</option>
          </select>

          <button
            disabled={!preference}
            onClick={handleOptimize}
            className="bg-purple-600 text-white px-4 py-2 rounded disabled:bg-gray-400"
          >
            {loadingOptimize ? "Optimizing..." : "Optimize Timetable"}
          </button>

          {/* {optimizationInfo && (
            <div className="mt-4 border p-4 rounded bg-purple-50 max-w-sm">
              <p><strong>Score:</strong> {optimizationInfo.score}</p>
              <p><strong>Days:</strong> {optimizationInfo.days}</p>
              <p><strong>Gaps:</strong> {optimizationInfo.gaps}</p>
              <p><strong>Late Lectures:</strong> {optimizationInfo.late_lectures}</p>
            </div>
          )} */}
        </div>
      )}

      {/* GRID TABLE */}
      {myTable.length > 0 && (
        <div className="mt-6">
          <h2 className="text-xl font-bold mb-4">My Timetable</h2>

          <div className="grid grid-cols-7 gap-2 text-center">
            {/* Header row */}
            <div className="bg-gray-300 p-2 font-bold">Time</div>
            {days.map((day) => (
              <div key={day} className="bg-gray-200 p-2 font-bold capitalize">
                {day}
              </div>
            ))}

            {/* Time slot rows */}
            {timeSlots.map((time) => (
              <React.Fragment key={time}>
                <div className="bg-gray-100 p-2 font-semibold flex items-center justify-center text-sm">
                  {time}
                </div>

                {days.map((day) => {
                  const item = grid[day][time];

                  return (
                    <div key={day + time} className="border p-2 min-h-20">
                      {item && (
                        <div
                          className={`rounded p-1 text-sm h-full flex flex-col justify-between ${
                            item.type === "lecture" ? "bg-blue-200" : "bg-green-200"
                          }`}
                        >
                          <p className="font-bold">{item.course_name}</p>

                          {item.group && (
                            <p className="text-xs text-blue-700 font-semibold">
                              Group {item.group}
                            </p>
                          )}

                          {item.subgroup && (
                            <p className="text-xs text-green-700 font-semibold">
                              Subgroup {item.subgroup}
                            </p>
                          )}

                          <p className="text-xs mt-1 text-gray-600">{item.room}</p>
                        </div>
                      )}
                    </div>
                  );
                })}
              </React.Fragment>
            ))}
          </div>
        </div>
      )}

            {optimizedTable.length > 0 && (
        <div className="mt-10">
          <h2 className="text-xl font-bold mb-4 text-purple-700">
            Optimized Timetable
          </h2>

          <div className="grid grid-cols-7 gap-2 text-center">
            <div className="bg-gray-300 p-2 font-bold">Time</div>

            {days.map((day) => (
              <div
                key={day}
                className="bg-gray-200 p-2 font-bold capitalize"
              >
                {day}
              </div>
            ))}

            {timeSlots.map((time) => (
              <React.Fragment key={time}>
                <div className="bg-gray-100 p-2 font-semibold flex items-center justify-center text-sm">
                  {time}
                </div>

                {days.map((day) => {
                  const item = optimizedGrid[day][time];

                  return (
                    <div key={day + time} className="border p-2 min-h-20">
                      {item && (
                        <div
                          className={`rounded p-1 text-sm h-full flex flex-col justify-between ${
                            item.type === "lecture"
                              ? "bg-blue-200"
                              : "bg-green-200"
                          }`}
                        >
                          <p className="font-bold">
                            {item.course_name}
                          </p>

                          {item.group && (
                            <p className="text-xs text-blue-700 font-semibold">
                              Group {item.group}
                            </p>
                          )}

                          {item.subgroup && (
                            <p className="text-xs text-green-700 font-semibold">
                              Subgroup {item.subgroup}
                            </p>
                          )}

                          <p className="text-xs mt-1 text-gray-600">
                            {item.room}
                          </p>
                        </div>
                      )}
                    </div>
                  );
                })}
              </React.Fragment>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}