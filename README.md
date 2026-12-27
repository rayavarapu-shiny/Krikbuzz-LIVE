# 🏏 Krikbuzz LIVE

### AI-Powered Live Cricket Match Centre

Krikbuzz LIVE is an AI-powered cricket match platform that provides live simulated scores, ball-by-ball commentary, match predictions, leaderboard, fan chat, and an AI-powered match assistant.

## 🚀 Live Demo

- **Frontend:** https://krikbuzz-live-zeta-navy.vercel.app/
- **Backend API:** https://krikbuzz-live-production-bde239d5.up.railway.app/
- **API Documentation:** https://krikbuzz-live-production-bde239d5.up.railway.app/docs

## ✨ Features

- 🏏 Live cricket scoreboard
- ⚡ Ball-by-ball commentary
- 🔐 User registration and login
- 🎯 Next-over run predictions
- 🏆 Prediction leaderboard
- 💬 Multi-user fan chat
- 🤖 Gemini AI Match Assistant
- 🔄 WebSocket-based live updates
- 🗄️ MySQL database integration
- ☁️ Cloud deployment

## 🛠️ Technology Stack

### Frontend
- React.js
- Vite
- JavaScript
- CSS

### Backend
- Python
- FastAPI
- SQLAlchemy
- WebSockets
- Google Gemini AI

### Database
- MySQL

### Deployment
- Vercel – Frontend
- Railway – Backend and Database

## 📂 Project Structure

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
│   │
│   ├── requirements.txt
│   └── test_api.py
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   │
│   ├── index.html
│   └── package.json
│
├── database/
├── docs/
├── .env.example
├── .gitignore
├── README.md
└── create_project.py
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/rayavarapu-shiny/Krikbuzz-LIVE.git
cd Krikbuzz-LIVE
```

### 2. Backend Setup

```bash
cd backend
pip install -r requirements.txt
```

Configure the backend environment variables before starting the server.

Start the FastAPI server:

```bash
uvicorn app.main:app --reload
```

Backend local URL:

```text
http://127.0.0.1:8000
```

### 3. Frontend Setup

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Frontend local URL:

```text
http://localhost:5173
```

## 🔑 Environment Variables

Configure these variables securely in the backend environment:

```env
DB_HOST=your_database_host
DB_PORT=your_database_port
DB_USER=your_database_user
DB_PASSWORD=your_database_password
DB_NAME=your_database_name

SECRET_KEY=your_secret_key

GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
```

Never publish actual API keys, database passwords, or secret credentials in GitHub.

## 🤖 AI Match Assistant

The AI Match Assistant uses Google Gemini AI to answer cricket-related questions based on the available match information.

It can provide:
- Current match situation
- Team scores
- Wickets and overs
- Target and runs required
- Recent ball commentary

The assistant avoids inventing unavailable player information or statistics.

## 🔄 Application Workflow

1. Users register or log in.
2. The live match simulator generates cricket updates.
3. The scoreboard displays team scores and match status.
4. Ball-by-ball commentary provides match updates.
5. Users submit next-over run predictions.
6. The leaderboard displays prediction activity.
7. Registered users communicate through Fan Chat.
8. The AI Match Assistant answers match-related questions.

## 🏆 Key Highlights

- Full-stack web application.
- User authentication.
- Cloud-hosted backend and frontend.
- Database-driven application.
- Multi-user chat functionality.
- AI-powered cricket assistance.
- Live updates using WebSockets.

## 🔮 Future Enhancements

- Integration with official real-time cricket data providers.
- Player names and individual statistics.
- Improved prediction scoring system.
- Advanced AI match predictions.
- Enhanced commentary and scoreboard synchronization.
- Mobile application support.

## ⚠️ Disclaimer

Krikbuzz LIVE currently uses a simulated cricket match engine.

Scores and commentary are generated for demonstration purposes and are not an official real-time cricket feed.

## 👩‍💻 Developer

**Rayavarapu Shiny**

GitHub: https://github.com/rayavarapu-shiny

---

⭐ Thank you for exploring Krikbuzz LIVE!
