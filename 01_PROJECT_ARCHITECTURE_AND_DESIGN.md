# Project Architecture and Design Guidelines

## 1. Overview and Scope
This system is a platform where citizens can securely book reservations for various social and sports activities. Capacity management of facilities, session tracking, and user security are prioritized.

## 2. Tech Stack
* **Backend:** Python (Flask or Django). Clean and modular code is critical for reporting.
* **Frontend:** HTML5, CSS3, JavaScript. Custom design with Tailwind CSS.
* **Database:** SQLite for development, PostgreSQL for production.
* **Localization (i18n):** The system MUST support two languages: English (Default) and Turkish. A language toggle must be present in the UI.

## 3. UI/UX Design Vision (Premium & Exclusive)
* The design must not look like a standard, cheap government template; it should have a "Premium" feel.
* **Color Palette:** A dark background (dark mode based) with **emerald green** and **matte gold** as accent colors. 
* UI Components: Modern cards, smooth hover effects, glassmorphism details, and clean typography. All UI texts must be in English by default.

## 4. System Flow and Modules
* **Categories:** 1. Theater
  2. Cinema
  3. Sports (Sub-branches: Swimming, Fitness, Volleyball, Football)
* **Dashboard:** The main screen showing reservations and statistics, dynamically changing based on user roles (Admin/User).