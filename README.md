# 🏏 Krikbuzz LIVE

AI-powered Live Cricket Match Centre.

## Features

- Live cricket scoreboard
- Ball-by-ball commentary
- User login and signup
- Over-run predictions
- Prediction leaderboard
- Fan chat
- AI Match Assistant
- WebSocket live updates

## Technology Stack

### Frontend
- React.js
- Vite
- CSS

### Backend
- Python
- FastAPI
- SQLAlchemy
- WebSockets
- Gemini AI

### Database
- MySQL

## Project Structure

```text
Krikbuzz-Live/
│
├── backend/
│   ├── app/
│   │   ├── models/
│   │   ├── routes/
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   ├── main.py
│   │   └── simulator.py
│   ├── .env
│   ├── requirements.txt
│   └── test_api.py
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── .env
│   ├── index.html
│   └── package.json
│
└── README.md