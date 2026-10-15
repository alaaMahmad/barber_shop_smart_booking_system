# Barber Shop Smart Booking System (Classic Cuts)

A full-stack, AI-powered smart booking and management system for **Classic Cuts Barber Shop**. Built with Python, Django Framework, MySQL, Bootstrap 5, JavaScript (AJAX), and Integrated GenAI (Google Gemini API).

---

## 🌟 Key Features

- **Authentication & Security:** Custom User Model using Bcrypt password hashing (`bcrypt.hashpw` / `bcrypt.checkpw`) and strict Regex validations for email and user names.
- **Smart Slot Blocking Engine:** Real-time generation of available 30-minute booking slots (restricted between 12:00 PM and 12:00 AM for Today and Tomorrow). Automatically locks overlapping slots for longer services.
- **Barber Exception Management:** Allows barbers to define custom time-offs and breaks (`BarberException`), automatically excluding these slots from customer availability.
- **Admin Management (CRUD):** Complete dashboard for store owners/managers to manage barbers, services, prices, durations, and view real-time revenue analytics.
- **Barber Portal:** Dedicated portal for barbers to manage assigned appointments (Approve/Reject) and schedule breaks.
- **AI Chatbot Assistant:** Integrated floating chatbot widget powered by Google Gemini API with smart database fallback to handle FAQs, service inquiries, working hours, and live open slots.

---

## 🛠️ Tech Stack

- **Backend:** Python 3.x, Django Framework
- **Database:** MySQL
- **Security:** Bcrypt, Django Custom Managers & Validators
- **Frontend:** HTML5, CSS3, Bootstrap 5, JavaScript (ES6), AJAX
- **AI Integration:** Google Gemini API (GenAI)
