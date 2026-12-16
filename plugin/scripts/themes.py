"""Render a validated internal topic locally, independent of model wording."""
STATES = {"idle": "○", "active": "●", "waiting": "◐", "blocked": "!", "done": "✓"}
CATEGORIES = {"🎬": "▷", "🧩": "◇", "🔎": "◎", "📝": "¶", "📅": "□",
              "🎨": "✦", "⚙️": "⌘", "💬": "◦"}
THEMES = ("focus", "minimal", "compact", "plain")


def render(topic: str, task_state: str, theme: str) -> str:
    category, body = topic.split(" ", 1)
    subject, goal = body.split("｜")
    marker = STATES[task_state]
    if theme == "compact":
        return f"{marker} {body}"
    body = f"{subject} · {goal}"
    if theme == "plain":
        return body
    if theme == "minimal":
        marker = CATEGORIES[category]
    elif theme != "focus":
        raise ValueError("未知主题")
    return f"{marker} {body}"


def examples() -> dict:
    return {theme: {state: render("🧩 登录模块｜验证码修复", state, theme)
                    for state in STATES} for theme in THEMES}
