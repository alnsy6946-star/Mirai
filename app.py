
from flask import Flask, render_template, render_template_string, request
from flask import request, redirect, url_for

from database import init_db, save_result, get_results, init_security_logs, log_event
app = Flask(__name__)

init_db()
init_security_logs()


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

HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>RemoteLab - Security Quiz</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #101827;
            color: white;
            text-align: center;
            padding: 30px 15px;
        }
        .container {
            max-width: 650px;
            margin: auto;
            background: #1e293b;
            padding: 25px;
            border-radius: 15px;
        }
        h1 { color: #38bdf8; }
        .question {
            text-align: left;
            margin: 25px 0;
            padding: 15px;
            background: #273449;
            border-radius: 10px;
        }
        label {
            display: block;
            padding: 12px;
            margin: 8px 0;
            background: #334155;
            border-radius: 8px;
            cursor: pointer;
        }
        button, .link {
            display: inline-block;
            background: #0284c7;
            color: white;
            border: none;
            padding: 13px 25px;
            border-radius: 8px;
            cursor: pointer;
            font-size: 16px;
            text-decoration: none;
            margin: 8px;
        }
        .result {
            margin-top: 20px;
            font-size: 22px;
            color: #38bdf8;
        }
    </style>
</head>
<body>
<div class="container">

    <h1>RemoteLab</h1>
    <p>Cybersecurity Awareness Lab</p>

    {% if score is none %}

        <h2>Phishing Awareness Quiz</h2>

        <form method="POST">

            {% for q in questions %}
                {% set question_index = loop.index0 %}

                <div class="question">
                    <h3>{{ loop.index }}. {{ q.question }}</h3>

                    {% for option in q.options %}
                        <label>
                            <input
                                type="radio"
                                name="q{{ question_index }}"
                                value="{{ loop.index0 }}"
                                required
                            >
                            {{ option }}
                        </label>
                    {% endfor %}
                </div>

            {% endfor %}

            <button type="submit">Submit Answers</button>

        </form>

    {% else %}

        <div class="result">
            <h2>Your Score: {{ score }}/{{ total }}</h2>
            <p>{{ message }}</p>
        </div>

        <a class="link" href="/">Try Again</a>

    {% endif %}

    <hr>
    <a class="link" href="/dashboard">View Dashboard</a>

</div>
</body>
</html>
"""

DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>RemoteLab Dashboard</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #101827;
            color: white;
            padding: 30px 15px;
            text-align: center;
        }
        .container {
            max-width: 850px;
            margin: auto;
        }
        h1 { color: #38bdf8; }
        .cards {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
            gap: 15px;
            margin: 25px 0;
        }
        .card {
            background: #1e293b;
            padding: 22px;
            border-radius: 12px;
        }
        .number {
            color: #38bdf8;
            font-size: 30px;
            font-weight: bold;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            background: #1e293b;
            border-radius: 10px;
            overflow: hidden;
        }
        th, td {
            padding: 13px;
            border-bottom: 1px solid #334155;
        }
        th { color: #38bdf8; }
        a {
            display: inline-block;
            margin: 20px;
            padding: 12px 22px;
            background: #0284c7;
            color: white;
            text-decoration: none;
            border-radius: 8px;
        }
    </style>
</head>
<body>
<div class="container">

    <h1>RemoteLab Dashboard</h1>
    <p>Quiz Performance Overview</p>

    <div class="cards">

        <div class="card">
            <p>Total Attempts</p>
            <div class="number">{{ total }}</div>
        </div>

        <div class="card">
            <p>Average Score</p>
            <div class="number">{{ average }}%</div>
        </div>

        <div class="card">
            <p>Best Score</p>
            <div class="number">{{ best }}/3</div>
        </div>

    </div>

    <h2>Recent Results</h2>

    <table>
        <tr>
            <th>ID</th>
            <th>Score</th>
            <th>Date</th>
        </tr>

        {% for result in results %}
        <tr>
            <td>{{ result["id"] }}</td>
            <td>{{ result["score"] }}/{{ result["total"] }}</td>
            <td>{{ result["created_at"] }}</td>
        </tr>
        {% else %}
        <tr>
            <td colspan="3">No results yet.</td>
        </tr>
        {% endfor %}

    </table>

    <a href="/">Back to Quiz</a>

</div>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def home():

    score = None
    message = ""

    if request.method == "POST":

        score = 0

        for i, question in enumerate(questions):

            answer = request.form.get(f"q{i}")

            try:
                if answer is not None:
                    if int(answer) == question["answer"]:
                        score += 1
            except ValueError:
                pass

        save_result(score, len(questions))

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
        message=message
    )


@app.route("/dashboard")
def dashboard():

    results = get_results()

    total = len(results)

    if total > 0:
        average = round(
            sum(
                (row["score"] / row["total"]) * 100
                for row in results
                if row["total"] > 0
            ) / total,
            1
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
        best=best
    )



@app.route("/simulation", methods=["GET", "POST"])
def simulation():
    if request.method == "POST":
        return app.response_class(
            "<h2>تم إرسال الاختبار بنجاح</h2><p>يمكنك إغلاق الصفحة.</p>",
            mimetype="text/html"
        )
    return app.response_class(
        open("templates/simulation.html", encoding="utf-8").read(),
        mimetype="text/html"
    )
@app.route("/mirai")
def mirai():
    return render_template("mirai.html")


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
