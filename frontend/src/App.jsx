import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from "react";
import "./App.css";

const API_URL = "https://krikbuzz-live-production-bde239d5.up.railway.app";
const MATCH_ID = "demo";

function App() {
  const [user, setUser] = useState(() =>
    JSON.parse(localStorage.getItem("krikbuzz_user") || "null")
  );

  const [token, setToken] = useState(
    localStorage.getItem("krikbuzz_token") || ""
  );

  const [balls, setBalls] = useState([]);
  const [matches, setMatches] = useState([]);
  const [leaderboard, setLeaderboard] = useState([]);
  const [messages, setMessages] = useState([]);

  const [authMode, setAuthMode] = useState("login");
  const [showAuth, setShowAuth] = useState(false);

  const [authForm, setAuthForm] = useState({
    name: "",
    email: "",
    password: "",
  });

  const [prediction, setPrediction] = useState("0-5");
  const [chatText, setChatText] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const lastSeq = useRef(0);

  const apiRequest = useCallback(async (path, options = {}) => {
    const headers = {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    };

    const response = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: {
        ...headers,
        ...options.headers,
      },
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(data.detail || "Something went wrong.");
    }

    return data;
  }, [token]);

  const loadMatches = useCallback(async () => {
    try {
      const data = await apiRequest("/api/matches");
      setMatches(data.matches || []);
    } catch (err) {
      setError(err.message);
    }
  }, [apiRequest]);

  const loadBalls = useCallback(async () => {
    try {
      const data = await apiRequest(
        `/api/matches/${MATCH_ID}/balls?since=0`
      );

      const newBalls = data.balls || [];

      setBalls(newBalls);

      lastSeq.current = newBalls.length
        ? Math.max(...newBalls.map((ball) => Number(ball.seq)))
        : 0;
    } catch (err) {
      setError(err.message);
    }
  }, [apiRequest]);

  const loadLeaderboard = useCallback(async () => {
    try {
      const data = await apiRequest(
        `/api/matches/${MATCH_ID}/leaderboard`
      );

      setLeaderboard(data.leaderboard || []);
    } catch {
      setLeaderboard([]);
    }
  }, [apiRequest]);

  const loadMessages = useCallback(async () => {
    try {
      const data = await apiRequest(
        `/api/matches/${MATCH_ID}/chat`
      );

      setMessages(data.messages || []);
    } catch {
      setMessages([]);
    }
  }, [apiRequest]);

  useEffect(() => {
    const initialLoad = setTimeout(() => {
      loadMatches();
      loadBalls();
    }, 0);

    const interval = setInterval(() => {
      loadBalls();
      loadMatches();
    }, 5000);

    return () => {
      clearTimeout(initialLoad);
      clearInterval(interval);
    };
  }, [loadBalls, loadMatches]);

  useEffect(() => {
    if (!token) return;

    const initialLoad = setTimeout(() => {
      loadLeaderboard();
      loadMessages();
    }, 0);

    const interval = setInterval(() => {
      loadLeaderboard();
      loadMessages();
    }, 5000);

    return () => {
      clearTimeout(initialLoad);
      clearInterval(interval);
    };
  }, [loadLeaderboard, loadMessages, token]);

  // WEBSOCKET
  useEffect(() => {
    let socket;
    let reconnectTimer;
    let stopped = false;

    function connect() {
      if (stopped) return;

      const wsUrl = API_URL.replace(/^http/, "ws");

      socket = new WebSocket(
        `${wsUrl}/ws?matchId=${MATCH_ID}&since=${lastSeq.current}`
      );

      socket.onmessage = (event) => {
        const data = JSON.parse(event.data);

        if (data.type === "match_reset") {
          setBalls([]);
          lastSeq.current = 0;

          setTimeout(() => {
            loadBalls();
            loadMatches();
          }, 0);

          return;
        }

        if (data.type === "ball") {
          if (Number(data.seq) <= lastSeq.current) return;

          lastSeq.current = Number(data.seq);

          setBalls((previous) => {
            if (previous.some(
              (ball) => ball.seq === data.seq
            )) {
              return previous;
            }

            return [...previous, data];
          });
        }

        if (data.type === "commentary") {
          setBalls((previous) =>
            previous.map((ball) =>
              Number(ball.seq) === Number(data.seq)
                ? {
                    ...ball,
                    commentary: data.commentary,
                  }
                : ball
            )
          );
        }

        if (data.type === "chat") {
          setMessages((previous) => {
            if (previous.some(
              (message) => message.id === data.id
            )) {
              return previous;
            }

            return [
              ...previous,
              {
                id: data.id,
                user_id: data.user_id,
                name: data.name,
                text: data.text,
                created_at: data.created_at,
              },
            ];
          });
        }
      };

      socket.onclose = () => {
        if (!stopped) {
          reconnectTimer = setTimeout(connect, 3000);
        }
      };

      socket.onerror = () => {
        socket.close();
      };
    }

    connect();

    return () => {
      stopped = true;
      clearTimeout(reconnectTimer);
      socket?.close();
    };
  }, [loadBalls, loadMatches]);

  // SCORE CALCULATION
  const innings1 = balls.filter(
    (ball) => Number(ball.innings) === 1
  );

  const innings2 = balls.filter(
    (ball) => Number(ball.innings) === 2
  );

  function calculateScore(inningsBalls) {
    const runs = inningsBalls.reduce(
      (total, ball) => total + Number(ball.total_runs || 0),
      0
    );

    const wickets = inningsBalls.filter(
      (ball) => ball.is_wicket
    ).length;

    const legalBalls = inningsBalls.filter(
      (ball) => ball.is_legal
    ).length;

    return {
      runs,
      wickets,
      legalBalls,
      overs: `${Math.floor(legalBalls / 6)}.${legalBalls % 6}`,
      runRate:
        legalBalls > 0
          ? (runs / (legalBalls / 6)).toFixed(2)
          : "0.00",
    };
  }

  const score1 = calculateScore(innings1);
  const score2 = calculateScore(innings2);

  const currentInnings = innings2.length > 0 ? 2 : 1;

  const currentScore =
    currentInnings === 1 ? score1 : score2;

  const currentTeam =
    currentInnings === 1 ? "India" : "Australia";

  const target =
    currentInnings === 2 ? score1.runs + 1 : null;

  const recentBalls = balls
    .filter(
      (ball) => Number(ball.innings) === currentInnings
    )
    .slice(-12)
    .reverse();

  // LOGIN / SIGNUP
  async function handleAuth(event) {
    event.preventDefault();

    setLoading(true);
    setError("");

    try {
      const endpoint =
        authMode === "login"
          ? "/api/auth/login"
          : "/api/auth/signup";

      const body =
        authMode === "login"
          ? {
              email: authForm.email,
              password: authForm.password,
            }
          : authForm;

      const data = await apiRequest(endpoint, {
        method: "POST",
        body: JSON.stringify(body),
      });

      localStorage.setItem("krikbuzz_token", data.token);

      localStorage.setItem(
        "krikbuzz_user",
        JSON.stringify(data.user)
      );

      setToken(data.token);
      setUser(data.user);
      setShowAuth(false);

      setAuthForm({
        name: "",
        email: "",
        password: "",
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  function logout() {
    localStorage.removeItem("krikbuzz_token");
    localStorage.removeItem("krikbuzz_user");

    setToken("");
    setUser(null);
    setLeaderboard([]);
    setMessages([]);
  }

  // PREDICTIONS
  async function submitPrediction(event) {
    event.preventDefault();

    if (!token) {
      setShowAuth(true);
      return;
    }

    try {
      const nextOver =
        Math.floor(currentScore.legalBalls / 6) +
        (currentScore.legalBalls % 6 > 0 ? 1 : 0);

      await apiRequest(
        `/api/matches/${MATCH_ID}/predictions`,
        {
          method: "POST",
          body: JSON.stringify({
            innings: currentInnings,
            over: nextOver,
            bucket: prediction,
          }),
        }
      );

      alert("Prediction submitted successfully!");

      loadLeaderboard();
    } catch (err) {
      alert(err.message);
    }
  }

  // FAN CHAT
  async function sendMessage(event) {
    event.preventDefault();

    if (!token) {
      setShowAuth(true);
      return;
    }

    if (!chatText.trim()) return;

    try {
      await apiRequest(`/api/matches/${MATCH_ID}/chat`, {
        method: "POST",
        body: JSON.stringify({
          text: chatText.trim(),
        }),
      });

      setChatText("");
      loadMessages();
    } catch (err) {
      alert(err.message);
    }
  }

  // AI ASSISTANT
  async function askAI(event) {
    event.preventDefault();

    if (!token) {
      setShowAuth(true);
      return;
    }

    if (!question.trim()) return;

    setLoading(true);
    setAnswer("");

    try {
      const data = await apiRequest(
        `/api/matches/${MATCH_ID}/ask`,
        {
          method: "POST",
          body: JSON.stringify({
            question: question.trim(),
          }),
        }
      );

      setAnswer(data.answer);
    } catch (err) {
      setAnswer(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app">
      <header className="navbar">
        <div className="logo">
          🏏 Krikbuzz <span>LIVE</span>
        </div>

        <nav>
          <a href="#live">Live Match</a>
          <a href="#predictions">Predictions</a>
          <a href="#leaderboard">Leaderboard</a>
          <a href="#chat">Fan Chat</a>
        </nav>

        <div className="auth-buttons">
          {user ? (
            <>
              <span>{user.name}</span>
              <button onClick={logout}>Logout</button>
            </>
          ) : (
            <button onClick={() => setShowAuth(true)}>
              Login / Signup
            </button>
          )}
        </div>
      </header>

      <main className="container">
        <section className="hero">
          <p className="live-label">
            ● LIVE MATCH CENTRE
          </p>

          <h1>Every Ball. Every Moment.</h1>

          <p>
            Follow the match, predict the next over and chat
            with cricket fans.
          </p>
        </section>

        {/* SCOREBOARD */}
        <section className="match-section" id="live">
          <div className="section-heading">
            <h2>Live Scoreboard</h2>
            <span className="live-badge">LIVE</span>
          </div>

          <div className="scoreboard">
            <div className="team-score">
              <h3>🇮🇳 India</h3>

              <h1>
                {score1.runs}/{score1.wickets}
              </h1>

              <p>Overs: {score1.overs}</p>
              <p>Run rate: {score1.runRate}</p>
            </div>

            <div className="vs">VS</div>

            <div className="team-score">
              <h3>🇦🇺 Australia</h3>

              <h1>
                {score2.runs}/{score2.wickets}
              </h1>

              <p>
                {score2.legalBalls > 0
                  ? `Overs: ${score2.overs}`
                  : "Yet to bat"}
              </p>

              {score2.legalBalls > 0 && (
                <p>Run rate: {score2.runRate}</p>
              )}
            </div>
          </div>

          <div className="match-info">
            <p>Current Batting: {currentTeam}</p>

            <p>Current Innings: {currentInnings}</p>

            <p>
              Score: {currentScore.runs}/{currentScore.wickets}
            </p>

            <p>Overs: {currentScore.overs}</p>

            {target !== null && (
              <p>Target: {target}</p>
            )}

            <p>
              Match Status:{" "}
              {matches.find(
                (match) => match.id === MATCH_ID
              )?.status || "Loading"}
            </p>
          </div>

          <p className="demo-note">
            Demo match: scores are generated by a cricket
            simulator, not a real-time official feed.
          </p>
        </section>

        {/* COMMENTARY */}
        <section className="panel">
          <h2>🏏 Ball-by-Ball Commentary</h2>

          <div className="ball-feed">
            {recentBalls.length === 0 ? (
              <p>Waiting for the first delivery...</p>
            ) : (
              recentBalls.map((ball) => (
                <div
                  className="ball-item"
                  key={ball.seq}
                >
                  <span className="ball-number">
                    {ball.innings === 1 ? "IND" : "AUS"}{" "}
                    {Number(ball.over) + 1}.{ball.ball}
                  </span>

                  <strong>
                    {ball.is_wicket
                      ? "WICKET"
                      : `${ball.total_runs} RUN`}
                  </strong>

                  <p>{ball.commentary}</p>
                </div>
              ))
            )}
          </div>
        </section>

        <div className="content-grid">
          {/* PREDICTIONS */}
          <section className="panel" id="predictions">
            <h2>🎯 Predict Next Over</h2>

            <p>
              Predict the total runs scored in the next over.
            </p>

            <form onSubmit={submitPrediction}>
              <select
                value={prediction}
                onChange={(event) =>
                  setPrediction(event.target.value)
                }
              >
                <option value="0-5">0 - 5 Runs</option>
                <option value="6-10">6 - 10 Runs</option>
                <option value="11+">11+ Runs</option>
              </select>

              <button type="submit">
                Submit Prediction
              </button>
            </form>
          </section>

          {/* LEADERBOARD */}
          <section className="panel" id="leaderboard">
            <h2>🏆 Leaderboard</h2>

            {leaderboard.length === 0 ? (
              <p>No predictions yet.</p>
            ) : (
              leaderboard.map((item, index) => (
                <div
                  className="leaderboard-item"
                  key={item.user_id || index}
                >
                  <span>
                    #{item.rank || index + 1}
                  </span>

                  <strong>
                    {item.name || `User ${item.user_id}`}
                  </strong>

                  <span>
                    {item.points || 0} pts
                  </span>
                </div>
              ))
            )}
          </section>

          {/* FAN CHAT */}
          <section className="panel" id="chat">
            <h2>💬 Fan Chat</h2>

            <div className="chat-messages">
              {messages.map((message) => (
                <div
                  className="chat-message"
                  key={message.id}
                >
                  <strong>{message.name}</strong>
                  <p>{message.text}</p>
                </div>
              ))}
            </div>

            <form onSubmit={sendMessage}>
              <input
                type="text"
                aria-label="Chat message"
                value={chatText}
                onChange={(event) =>
                  setChatText(event.target.value)
                }
                placeholder="Share your thoughts..."
                maxLength={500}
              />

              <button type="submit">Send</button>
            </form>
          </section>

          {/* AI ASSISTANT */}
          <section className="panel">
            <h2>🤖 Ask the Match AI</h2>

            <form onSubmit={askAI}>
              <input
                type="text"
                aria-label="Ask the match"
                value={question}
                onChange={(event) =>
                  setQuestion(event.target.value)
                }
                placeholder="Ask anything about this match..."
                maxLength={500}
              />

              <button type="submit" disabled={loading}>
                {loading ? "Thinking..." : "Ask AI"}
              </button>
            </form>

            {answer && (
              <div className="ai-answer">
                <strong>AI Answer</strong>
                <p>{answer}</p>
              </div>
            )}
          </section>
        </div>
      </main>

      {/* LOGIN / SIGNUP MODAL */}
      {showAuth && (
        <div className="modal-overlay">
          <div className="auth-modal">
            <button
              className="close-button"
              onClick={() => setShowAuth(false)}
            >
              ✕
            </button>

            <h2>
              {authMode === "login"
                ? "Welcome Back"
                : "Create Account"}
            </h2>

            <form onSubmit={handleAuth}>
              {authMode === "signup" && (
                <input
                  type="text"
                  placeholder="Full Name"
                  value={authForm.name}
                  onChange={(event) =>
                    setAuthForm({
                      ...authForm,
                      name: event.target.value,
                    })
                  }
                  required
                />
              )}

              <input
                type="email"
                placeholder="Email Address"
                value={authForm.email}
                onChange={(event) =>
                  setAuthForm({
                    ...authForm,
                    email: event.target.value,
                  })
                }
                required
              />

              <input
                type="password"
                placeholder="Password"
                value={authForm.password}
                onChange={(event) =>
                  setAuthForm({
                    ...authForm,
                    password: event.target.value,
                  })
                }
                minLength={8}
                required
              />

              <button type="submit" disabled={loading}>
                {loading
                  ? "Please wait..."
                  : authMode === "login"
                    ? "Login"
                    : "Create Account"}
              </button>
            </form>

            {error && (
              <p className="error-message">{error}</p>
            )}

            <p>
              {authMode === "login"
                ? "Don't have an account?"
                : "Already have an account?"}

              <button
                className="switch-auth"
                onClick={() => {
                  setAuthMode(
                    authMode === "login" ? "signup" : "login"
                  );
                  setError("");
                }}
              >
                {authMode === "login" ? "Signup" : "Login"}
              </button>
            </p>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
