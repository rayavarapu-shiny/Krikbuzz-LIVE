from pathlib import Path

folders = [
    "backend/app/routes",
    "backend/app/models",
    "backend/app/schemas",
    "backend/app/services",
    "backend/app/ai",
    "backend/app/simulator",
    "backend/app/websocket",
    "backend/tests",
    "frontend/src/components",
    "frontend/src/pages",
    "frontend/src/services",
    "frontend/src/hooks",
    "frontend/public",
    "database",
    "docs"
]

files = [
    "backend/app/main.py",
    "backend/app/database.py",
    "backend/app/routes/auth.py",
    "backend/app/routes/matches.py",
    "backend/app/routes/predictions.py",
    "backend/app/routes/chat.py",
    "backend/app/models/user.py",
    "backend/app/models/match.py",
    "backend/app/models/ball.py",
    "backend/app/models/prediction.py",
    "backend/app/models/chat.py",
    "backend/app/schemas/auth.py",
    "backend/app/services/auth_service.py",
    "backend/app/services/match_service.py",
    "backend/app/ai/commentary.py",
    "backend/app/ai/ask_match.py",
    "backend/app/ai/moderation.py",
    "backend/app/simulator/ball_simulator.py",
    "backend/app/websocket/manager.py",
    "backend/tests/test_api.py",
    "backend/requirements.txt",
    "frontend/src/App.jsx",
    "frontend/src/main.jsx",
    "frontend/src/components/Scoreboard.jsx",
    "frontend/src/components/Commentary.jsx",
    "frontend/src/components/Predictions.jsx",
    "frontend/src/components/Leaderboard.jsx",
    "frontend/src/components/Chat.jsx",
    "frontend/src/components/AskMatch.jsx",
    "frontend/src/pages/Login.jsx",
    "frontend/src/pages/Signup.jsx",
    "frontend/src/services/api.js",
    "database/schema.sql",
    "docs/ARCHITECTURE.md",
    "README.md",
    ".env.example",
    ".gitignore"
]

for folder in folders:
    Path(folder).mkdir(parents=True, exist_ok=True)

for file in files:
    path = Path(file)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=True)

print("Krikbuzz Live project structure created successfully!")