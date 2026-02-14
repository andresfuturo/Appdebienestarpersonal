from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Dict, List
from urllib.parse import parse_qs, urlparse

DATA_PATH = Path("data.json")
STATIC_CSS = Path("static/styles.css")


@dataclass
class Habit:
    id: int
    title: str
    target: int
    unit: str


@dataclass
class HabitLog:
    habit_id: int
    status: str


def load_data() -> Dict:
    if not DATA_PATH.exists():
        return {"habits": [], "logs": {}, "coach_tone": "amable"}
    return json.loads(DATA_PATH.read_text())


def save_data(data: Dict) -> None:
    DATA_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False))


def today_key() -> str:
    return date.today().isoformat()


def adherence_score(logs: List[Dict]) -> float:
    if not logs:
        return 0.0
    score_map = {"done": 1.0, "partial": 0.5, "missed": 0.0}
    return round(sum(score_map.get(item["status"], 0) for item in logs) / len(logs) * 100, 2)


def coach_message(tone: str, habit_title: str, status: str) -> str:
    base = {
        "done": f"Gran trabajo con {habit_title}. Mantén el ritmo mañana.",
        "partial": f"Buen intento con {habit_title}. Un pequeño paso extra mañana hará diferencia.",
        "missed": f"No pasa nada por no completar {habit_title} hoy. Reinicia con una meta mini mañana.",
    }[status]
    if tone == "directo":
        return base.replace("No pasa nada por ", "").replace("mañana.", "mañana, sin excusas.")
    if tone == "motivador":
        return base + " ¡Tú puedes!"
    return base


def render_home() -> bytes:
    data = load_data()
    habits = [Habit(**h) for h in data["habits"]]
    logs = data["logs"].get(today_key(), [])
    logs_by_habit = {log["habit_id"]: log for log in logs}
    tone = data.get("coach_tone", "amable")
    score = adherence_score(logs)

    habit_rows = ""
    if not habits:
        habit_rows = "<p class='empty'>Aún no tienes hábitos. Crea el primero arriba 👆</p>"
    else:
        for habit in habits:
            status = logs_by_habit.get(habit.id, {}).get("status", "sin registrar")
            status_class = {
                "done": "status-done",
                "partial": "status-partial",
                "missed": "status-missed",
            }.get(status, "status-empty")
            habit_rows += f"""
            <article class='habit-item'>
              <div>
                <h3>{habit.title}</h3>
                <small>Meta: {habit.target} {habit.unit}</small>
                <p class='status {status_class}'>Estado: {status}</p>
              </div>
              <form method='post' action='/log' class='buttons'>
                <input type='hidden' name='habit_id' value='{habit.id}' />
                <button class='btn btn-done' name='status' value='done'>✅ Hecho</button>
                <button class='btn btn-partial' name='status' value='partial'>⚡ Parcial</button>
                <button class='btn btn-missed' name='status' value='missed'>🔄 No pude</button>
              </form>
              <a class='msg-link' href='/message/{habit.id}'>Ver mensaje IA</a>
            </article>
            """

    options = "".join(
        f"<option value='{t}' {'selected' if t == tone else ''}>{t}</option>"
        for t in ["amable", "directo", "motivador"]
    )

    html = f"""
<!doctype html>
<html lang='es'>
<head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'>
<title>Coach de Hábitos con IA</title><link rel='stylesheet' href='/static/styles.css'></head>
<body>
<main class='container'>
<header class='hero'>
  <h1>Coach de Hábitos con IA</h1>
  <p class='subtitle'>Acompañamiento simple y amable para tus 1-3 hábitos clave.</p>
</header>
<section class='card'>
<h2>Configuración rápida</h2>
<form method='post' action='/tone' class='inline-form'>
<label for='tone'>Tono del coach</label>
<select id='tone' name='tone'>{options}</select>
<button class='btn btn-primary' type='submit'>Guardar</button></form>
<p class='score'>Adherencia de hoy: <strong>{score}%</strong></p></section>
<section class='card'><h2>Agregar hábito</h2>
<form method='post' action='/habit' class='grid-form'>
<input name='title' placeholder='Ej: Caminar' required>
<input name='target' type='number' min='1' placeholder='Meta' required>
<input name='unit' placeholder='min, litros, horas' required>
<button class='btn btn-primary' type='submit'>Crear hábito</button></form></section>
<section class='card'><h2>Check-in diario</h2>{habit_rows}</section>
</main>
</body></html>
"""
    return html.encode("utf-8")


class HabitCoachHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/":
            body = render_home()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if parsed.path == "/static/styles.css":
            css = STATIC_CSS.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/css")
            self.send_header("Content-Length", str(len(css)))
            self.end_headers()
            self.wfile.write(css)
            return
        if parsed.path.startswith("/message/"):
            habit_id = int(parsed.path.split("/")[-1])
            data = load_data()
            habits = {h["id"]: h for h in data["habits"]}
            logs = data["logs"].get(today_key(), [])
            status = next((l["status"] for l in logs if l["habit_id"] == habit_id), "missed")
            title = habits.get(habit_id, {"title": "tu hábito"})["title"]
            message = coach_message(data.get("coach_tone", "amable"), title, status)
            response = json.dumps({"message": message}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)
            return

        self.send_error(404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        params = parse_qs(self.rfile.read(length).decode("utf-8"))
        data = load_data()

        if self.path == "/habit":
            habits = data["habits"]
            new_id = max((h["id"] for h in habits), default=0) + 1
            habit = Habit(
                id=new_id,
                title=params["title"][0],
                target=int(params["target"][0]),
                unit=params["unit"][0],
            )
            habits.append(asdict(habit))
            save_data(data)
        elif self.path == "/log":
            habit_id = int(params["habit_id"][0])
            status = params["status"][0]
            key = today_key()
            data["logs"].setdefault(key, [])
            data["logs"][key] = [log for log in data["logs"][key] if log["habit_id"] != habit_id]
            data["logs"][key].append(asdict(HabitLog(habit_id=habit_id, status=status)))
            save_data(data)
        elif self.path == "/tone":
            data["coach_tone"] = params["tone"][0]
            save_data(data)

        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()


def run_server(port: int = 8000):
    server = HTTPServer(("0.0.0.0", port), HabitCoachHandler)
    print(f"Servidor iniciado en http://localhost:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run_server()
