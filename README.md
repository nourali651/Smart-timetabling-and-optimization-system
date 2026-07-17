# Intelligent University Timetabling and Optimization System

An intelligent full-stack web application that automates university timetable generation while satisfying academic constraints and optimizing schedule quality using Artificial Intelligence techniques.

Developed as a Graduation Project at the Faculty of Artificial Intelligence, Delta University for Science and Technology.

---

# Application Preview

## Login Portal

<p align="center">
  <img src="screenshots/login-page.jpg" width="900">
</p>

Secure authentication portal for both administrators and students.

---

## Dataset Management

<p align="center">
  <img src="screenshots/admin-upload.jpg" width="900">
</p>

Administrators can create datasets and upload university data through structured CSV templates before timetable generation.

---

## Timetable Generation & Optimization

<p align="center">
  <img src="screenshots/timetable-generation.jpg" width="900">
</p>

Generate conflict-free university timetables, optimize them using the Simulated Annealing algorithm, compare optimization metrics, and export the final timetable.

---

## Optimized Student Timetable

<p align="center">
  <img src="screenshots/optimized-timetable.jpg" width="900">
</p>

Student timetable optimized according to user preferences such as minimizing gaps, reducing campus days, or preferring morning classes.

---

# Overview

University timetable generation is a complex NP-hard optimization problem involving students, instructors, classrooms, and time slots while satisfying numerous academic constraints.

This project provides an end-to-end solution that:

- Generates conflict-free university timetables
- Optimizes generated schedules using Simulated Annealing
- Supports dataset isolation for multiple semesters
- Allows administrators to manage academic data through CSV uploads
- Generates personalized student timetables based on user preferences

---

# Features

## Administrator Module

- Secure JWT Authentication
- Dataset Management
- CSV Data Upload
- Automatic Data Validation
- Conflict-Free Timetable Generation
- Timetable Optimization
- CSV Timetable Export

---

## Student Module

Students can:

- Register and log in securely
- View available course combinations
- Generate personalized timetables
- Optimize their timetable according to preferences:
  - Minimize Study Days
  - Minimize Gaps Between Classes
  - Prefer Morning Lectures

---

# Optimization Techniques

## Phase 1 — Timetable Generation

A Greedy Allocation algorithm generates an initial feasible timetable while satisfying all hard constraints.

Hard constraints include:

- No instructor conflicts
- No classroom conflicts
- No student group conflicts
- Room type compatibility
- Staff availability

---

## Phase 2 — Timetable Optimization

The generated timetable is further optimized using the **Simulated Annealing** metaheuristic.

Available optimization modes:

- Reduce Student Gaps
- Balance Faculty Weekly Workload
- Balanced Optimization

The optimizer explores neighboring timetable states through move and swap operations while preserving schedule validity.

---

## Student Timetable Optimization

Student timetable optimization uses a Recursive Backtracking algorithm to explore all valid lecture and laboratory combinations.

The system recommends the best timetable according to the student's selected preference.

---

# System Architecture

The project follows a client-server architecture.

```text
React Frontend
       │
   REST API
       │
FastAPI Backend
       │
SQLAlchemy ORM
       │
PostgreSQL Database
```

---

# Tech Stack

## Frontend

- React
- Vite
- Tailwind CSS
- React Router

## Backend

- FastAPI
- SQLAlchemy
- PostgreSQL
- JWT Authentication

## Algorithms

- Greedy Scheduling
- Simulated Annealing
- Recursive Backtracking

---

# Project Structure

```text
smart-timetabling-and-optimization-system/
│
├── university_timetable_backend/
│   ├── app/
│   │   ├── core/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── schemas/
│   │   └── services/
│   ├── scripts/
│   ├── requirements.txt
│   └── .env.example
│
├── university_timetable_frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── assets/
│   │   ├── components/
│   │   └── pages/
│   ├── public/
│   ├── templates/
│   ├── package.json
│   └── vite.config.js
│
├── screenshots/
├── .gitignore
├── LICENSE
└── README.md
```

---

# Installation

## Backend

```bash
cd university_timetable_backend

python -m venv venv

source venv/bin/activate      # macOS/Linux

pip install -r requirements.txt

uvicorn app.main:app --reload
```

---

## Frontend

```bash
cd university_timetable_frontend

npm install

npm run dev
```

---

# Workflow

1. Register or log in.
2. Create a new dataset.
3. Upload CSV files in the required order.
4. Generate a conflict-free timetable.
5. Optimize the generated timetable.
6. Export the timetable as a CSV file.
7. Students generate and optimize personalized timetables.

---

# Dataset Upload Order

Upload CSV files in the following order:

1. Levels
2. Groups
3. Subgroups
4. Staff
5. Doctors
6. Assistant Lecturers
7. Rooms
8. Periods
9. Staff Availability

---

# Key Features

- Multi-dataset architecture
- Dataset isolation
- Conflict-free scheduling
- AI-based timetable optimization
- Personalized student timetable generation
- CSV import/export
- Secure JWT authentication
- Modern responsive web interface

