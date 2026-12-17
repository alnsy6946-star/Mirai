import os
from functools import wraps
from flask import (
    Flask, render_template, render_template_string,
    request, redirect, url_for, session
)
from werkzeug.middleware.proxy_fix import ProxyFix

from database import (
    init_db, save_result, get_results, log_event,
    create_user, verify_user, log_visit,
    get_users, get_security_logs
)

app = Flask(__name__)

# Render sits behind a proxy: this makes request.remote_addr the real visitor IP
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

# Set SECRET_KEY in Render > Environment. If it is missing, a random key is
# used (sessions will reset on every restart, but nothing is exposed in GitHub).
app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(24).hex()

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    # Render sets the RENDER env var; Secure cookies only work over https
    SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER")),
)

init_db()

questions = [
    {
        "question": "You receive an email asking you to verify your bank account. What should you do?",
        "options": [
            "Click the link immediately",
            "Check the sender and visit the official website",
            "Reply with your password"
        ],
        "answer": 1
    },
    {
        "question": "Which of these is a warning sign of phishing?",
        "options": [
            "Urgent messages asking for personal information",
            "An expected email from a known contact",
            "A normal newsletter"
        ],
        "answer": 0
    },
    {
        "question": "What should you do if you receive a suspicious link?",
        "options": [
            "Open it to check",
            "Forward it to everyone",
            "Avoid clicking and report the message"
        ],
        "answer": 2
    }
]


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return func(*args, **kwargs)
    return wrapper


# Comma-separated list of admin emails, set in Render > Environment as ADMIN_EMAILS
ADMIN_EMAILS = {
    e.strip().lower()
    for e in os.environ.get("ADMIN_EMAILS", "").split(",")
    if e.strip()
}


def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("email", "").lower() not in ADMIN_EMAILS:
            return "Forbidden", 403
        return func(*args, **kwargs)
    return wrapper


@app.before_request
def track_visit():
    if request.endpoint and request.endpoint != "static":
        try:
            log_visit(
                session.get("user_id"),
                request.path,
                request.remote_addr or "",
                request.headers.get("User-Agent", "")
            )
        except Exception as error:
            app.logger.warning("Could not log visit: %s", error)


AUTH_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>MIRAI Account</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{background:#101827;color:white;font-family:Arial;text-align:center;padding:35px 15px}
.box{max-width:400px;margin:auto;background:#1e293b;padding:25px;border-radius:15px}
input{width:90%;padding:13px;margin:10px 0;border-radius:8px;border:0}
button{background:#0284c7;color:white;padding:13px 25px;border:0;border-radius:8px}
a{color:#38bdf8}
</style>
</head>
<body>
<div class="box">
<h1>MIRAI</h1>
<h2>{{ heading }}</h2>
<form method="POST">
<input type="email" name="email" placeholder="Email" required>
<input type="password" name="password" placeholder="Password" required>
<button type="submit">{{ heading }}</button>
</form>
<p>{{ message }}</p>
<a href="{{ other_url }}">{{ other_text }}</a>
</div>
</body>
</html>
"""


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if len(password) < 8:
            message = "Password must be at least 8 characters."
        elif create_user(email, password):
            return redirect(url_for("login"))
        else:
            message = "This email is already registered."

    else:
        message = "Create your MIRAI test account."

    return render_template_string(
        AUTH_HTML,
        heading="Create Account",
        message=message,
        other_url=url_for("login"),
        other_text="Already have an account? Login"
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    message = "Login to your account."

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = verify_user(email, password)

        if user:
            session["user_id"] = user["id"]
            session["email"] = user["email"]
            return redirect(url_for("home"))

        log_event("login_failed", email[:100])
        message = "Incorrect email or password."

    return render_template_string(
        AUTH_HTML,
        heading="Login",
        message=message,
        other_url=url_for("register"),
        other_text="Create a new account"
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


HTML = """
<!DOCTYPE html>
<html>
<head>
<title>RemoteLab - Security Quiz</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font-family:Arial;background:#101827;color:white;text-align:center;padding:30px 15px}
.container{max-width:650px;margin:auto;background:#1e293b;padding:25px;border-radius:15px}
h1{color:#38bdf8}
.question{text-align:left;margin:25px 0;padding:15px;background:#273449;border-radius:10px}
label{display:block;padding:12px;margin:8px 0;background:#334155;border-radius:8px}
button,.link{display:inline-block;background:#0284c7;color:white;border:0;padding:13px 25px;border-radius:8px;text-decoration:none;margin:8px}
</style>
</head>
<body>
<div class="container">
<h1>RemoteLab</h1>
<p>Welcome {{ email }}</p>
<a class="link" href="/logout">Logout</a>

{% if score is none %}
<h2>Phishing Awareness Quiz</h2>
<form method="POST">
{% for q in questions %}
<div class="question">
<h3>{{ loop.index }}. {{ q.question }}</h3>
{% for option in q.options %}
<label>
<input type="radio" name="q{{ loop.index0 }}" value="{{ loop.index0 }}" required>
{{ option }}
</label>
{% endfor %}
</div>
{% endfor %}
<button type="submit">Submit Answers</button>
</form>
{% else %}
<h2>Your Score: {{ score }}/{{ total }}</h2>
<p>{{ message }}</p>
<a class="link" href="/">Try Again</a>
{% endif %}

<a class="link" href="/dashboard">View Dashboard</a>
<a class="link" href="/mirai">MIRAI Studio</a>
</div>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
@login_required
def home():
    score = None
    message = ""

    if request.method == "POST":
        score = 0

        for i, question in enumerate(questions):
            answer = request.form.get(f"q{i}")
            try:
                if answer is not None and int(answer) == question["answer"]:
                    score += 1
            except ValueError:
                pass

        # results are now linked to the logged-in user
        save_result(score, len(questions), session["user_id"])
        message = (
            "Excellent work!"
            if score == len(questions)
            else "Good effort! Keep learning."
        )

    return render_template_string(
        HTML,
        questions=questions,
        score=score,
        total=len(questions),
        message=message,
        email=session.get("email")
    )


DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>RemoteLab Dashboard</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font-family:Arial;background:#101827;color:white;padding:30px 15px;text-align:center}
.container{max-width:850px;margin:auto}
.card{background:#1e293b;padding:22px;border-radius:12px;margin:12px}
.number{color:#38bdf8;font-size:30px}
table{width:100%;background:#1e293b;border-collapse:collapse}
td,th{padding:13px;border-bottom:1px solid #334155}
a{color:#38bdf8}
</style>
</head>
<body>
<div class="container">
<h1>RemoteLab Dashboard</h1>
<div class="card">Total Attempts: <span class="number">{{ total }}</span></div>
<div class="card">Average Score: <span class="number">{{ average }}%</span></div>
<div class="card">Best Score: <span class="number">{{ best }}/{{ max_score }}</span></div>
<h2>Recent Results</h2>
<table>
<tr><th>ID</th><th>Score</th><th>Date</th></tr>
{% for result in results %}
<tr>
<td>{{ result["id"] }}</td>
<td>{{ result["score"] }}/{{ result["total"] }}</td>
<td>{{ result["created_at"] }}</td>
</tr>
{% else %}
<tr><td colspan="3">No results yet.</td></tr>
{% endfor %}
</table>
<p><a href="/">Back to Quiz</a></p>
</div>
</body>
</html>
"""


@app.route("/dashboard")
@login_required
def dashboard():
    # only this user's results
    results = get_results(session["user_id"])
    total = len(results)

    if total:
        average = round(
            sum(
                (row["score"] / row["total"]) * 100
                for row in results if row["total"] > 0
            ) / total, 1
        )
        best = max(row["score"] for row in results)
    else:
        average = 0
        best = 0

    return render_template_string(
        DASHBOARD_HTML,
        results=results,
        total=total,
        average=average,
        best=best,
        max_score=len(questions)
    )


ADMIN_HTML = """
<!DOCTYPE html>
<html>
<head>
<title>MIRAI Admin</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{font-family:Arial;background:#101827;color:white;padding:30px 15px;text-align:center}
.container{max-width:900px;margin:auto}
.card{background:#1e293b;padding:22px;border-radius:12px;margin:12px}
.number{color:#38bdf8;font-size:30px}
table{width:100%;background:#1e293b;border-collapse:collapse;font-size:14px}
td,th{padding:11px;border-bottom:1px solid #334155;word-break:break-all}
a{color:#38bdf8}
</style>
</head>
<body>
<div class="container">
<h1>Admin</h1>
<div class="card">Registered Users: <span class="number">{{ users|length }}</span></div>
<h2>Users</h2>
<table>
<tr><th>ID</th><th>Email</th><th>Registered</th><th>Attempts</th></tr>
{% for u in users %}
<tr>
<td>{{ u["id"] }}</td>
<td>{{ u["email"] }}</td>
<td>{{ u["created_at"] }}</td>
<td>{{ u["attempts"] }}</td>
</tr>
{% else %}
<tr><td colspan="4">No users yet.</td></tr>
{% endfor %}
</table>
<h2>Recent Security Events</h2>
<table>
<tr><th>Event</th><th>Details</th><th>Time</th></tr>
{% for e in logs %}
<tr>
<td>{{ e["event"] }}</td>
<td>{{ e["details"] }}</td>
<td>{{ e["created_at"] }}</td>
</tr>
{% else %}
<tr><td colspan="3">No events yet.</td></tr>
{% endfor %}
</table>
<p><a href="/">Back to Quiz</a></p>
</div>
</body>
</html>
"""


@app.route("/admin")
@admin_required
def admin():
    return render_template_string(
        ADMIN_HTML,
        users=get_users(),
        logs=get_security_logs(30)
    )


@app.route("/mirai")
@login_required
def mirai():
    return render_template("mirai.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000,
            debug=False)
