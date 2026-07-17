const express = require("express");
const app = express();
const cors = require("cors");

app.use(cors());
app.use(express.json());

// LOGIN
app.post("/auth/login", (req, res) => {
  res.json({ token: "mock-token-123", user_id: 1 });
});

// SIGNUP
app.post("/auth/signup", (req, res) => {
  res.json({ message: "Signup successful" });
});

// START DATASET
app.post("/dataset/start", (req, res) => {
  res.json({ dataset_id: 150 });
});

// IMPORT DATA
app.post("/import-data", (req, res) => {
  res.json({ message: "File uploaded" });
});

// GENERATE TIMETABLE
app.post("/generate-timetable", (req, res) => {
  res.json({ message: "Timetable generated!" });
});

// VIEW TIMETABLE
app.get("/timetable/:level", (req, res) => {
  res.json([
    {
      course_name: "Math 1",
      group_name: "Group A",
      room_name: "Room 101",
      doctor_name: "Dr. Adam",
      day_of_week: "Sunday",
      start_time: "09:00",
      end_time: "10:00",
    },
  ]);
});

app.listen(5000, () => console.log("Mock backend running on 5000"));
