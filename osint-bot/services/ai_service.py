import os
import httpx
import anthropic
from config import ANTHROPIC_API_KEY
from services.github_service import get_repo_tree, get_file_content

PROXY_URL = os.getenv("PROXY_URL", None)


def _build_client():
    if not ANTHROPIC_API_KEY:
        return None
    if PROXY_URL:
        http_client = httpx.AsyncClient(proxy=PROXY_URL, timeout=90)
        return anthropic.AsyncAnthropic(api_key=ANTHROPIC_API_KEY, http_client=http_client)
    return anthropic.AsyncAnthropic(api_key=ANTHROPIC_API_KEY, timeout=90)


client = _build_client()

MODEL = "claude-sonnet-5"

CODE_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rb", ".php",
    ".cpp", ".c", ".h", ".cs", ".rs", ".kt", ".swift", ".sh", ".sql", ".vue",
}

SKIP_PATH_PARTS = (
    "node_modules/", "vendor/", "dist/", "build/", ".min.js",
    "venv/", "__pycache__/", "migrations/", ".lock",
)

MAX_REPOS = 3
MAX_FILES_PER_REPO = 5
MAX_FILE_CHARS = 6000
MAX_TOTAL_CHARS = 30000


def _is_code_file(path: str) -> bool:
    lower = path.lower()
    if any(part in lower for part in SKIP_PATH_PARTS):
        return False
    return any(lower.endswith(ext) for ext in CODE_EXTENSIONS)


def _select_repos(repos: list) -> list:
    """Берём оригинальные (не форк) репозитории, сортируем по звёздам."""
    originals = [r for r in repos if not r.get("fork")]
    return sorted(originals, key=lambda r: r.get("stargazers_count", 0), reverse=True)[:MAX_REPOS]


async def _collect_code_samples(username: str, repos: list) -> dict:
    """Тянет реальный код из отобранных репозиториев (с ограничением по объёму)."""
    selected = _select_repos(repos)
    samples = {}
    total_chars = 0

    for repo in selected:
        if total_chars >= MAX_TOTAL_CHARS:
            break

        repo_name = repo["name"]
        tree = await get_repo_tree(username, repo_name)
        if not tree:
            continue

        code_files = [
            f for f in tree
            if f.get("type") == "blob" and _is_code_file(f.get("path", ""))
        ]
        code_files = sorted(code_files, key=lambda f: f.get("size", 0))[:MAX_FILES_PER_REPO]

        files_content = {}
        for f in code_files:
            if total_chars >= MAX_TOTAL_CHARS:
                break
            content = await get_file_content(username, repo_name, f["path"])
            if not content:
                continue
            snippet = content[:MAX_FILE_CHARS]
            files_content[f["path"]] = snippet
            total_chars += len(snippet)

        if files_content:
            samples[repo_name] = {
                "description": repo.get("description") or "без описания",
                "language": repo.get("language") or "не указан",
                "stars": repo.get("stargazers_count", 0),
                "files": files_content,
            }

    return samples


def _build_prompt(username: str, samples: dict) -> str:
    parts = [
        f"Ты — опытный senior code reviewer. Тебе дали фрагменты публичного кода "
        f"разработчика GitHub ({username}). Команда рассматривает его как кандидата "
        f"и хочет объективную оценку по коду.\n\n"
        "Правила:\n"
        "- Опирайся ТОЛЬКО на присланный код, ничего не выдумывай.\n"
        "- Не делай выводов о личности, возрасте, национальности и т.п. — только о коде.\n"
        "- Если кода мало или он тривиальный — так и скажи, не завышай оценку.\n\n"
    ]

    for repo_name, data in samples.items():
        parts.append(f"### Репозиторий: {repo_name}")
        parts.append(f"Описание: {data['description']}")
        parts.append(f"Основной язык: {data['language']}, звёзд: {data['stars']}")
        for path, content in data["files"].items():
            parts.append(f"\n--- Файл: {path} ---\n{content}\n")
        parts.append("")

    parts.append(
        "Дай ответ СТРОГО в этом формате (без лишних вступлений):\n\n"
        "📊 ОБЩАЯ ОЦЕНКА: X/10\n\n"
        "🧩 Сложность и полезность проектов: (2-3 предложения)\n"
        "🏗 Структура и организация кода: (2-3 предложения)\n"
        "✨ Качество и читаемость: (2-3 предложения)\n"
        "🔒 Безопасность: (конкретные находки — hardcoded секреты, отсутствие валидации "
        "входных данных, SQL-инъекции и т.п.; если ничего подозрительного не увидел — так и напиши)\n"
        "💡 Вывод для команды: (1-2 предложения)\n\n"
        "Пиши по-русски, кратко, без воды, без markdown-заголовков (#), просто текст с эмодзи как в шаблоне."
    )

    return "\n".join(parts)


async def analyze_code_quality(username: str, repos: list) -> str:
    if client is None:
        return (
            "⚠️ ANTHROPIC_API_KEY не задан. Проверь файл .env в папке проекта — "
            "там должна быть строка вида ANTHROPIC_API_KEY=sk-ant-... "
            "(без пробелов и кавычек), и бот должен быть перезапущен после правки."
        )

    samples = await _collect_code_samples(username, repos)

    if not samples:
        return (
            "📭 Не удалось найти код для анализа: нет оригинальных публичных "
            "репозиториев с распознаваемыми файлами исходного кода."
        )

    prompt = _build_prompt(username, samples)

    try:
        message = await client.messages.create(
            model=MODEL,
            max_tokens=1200,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text
    except anthropic.RateLimitError:
        return "⚠️ AI-анализ временно недоступен: исчерпан лимит запросов Anthropic API. Попробуй позже."
    except anthropic.APIError as e:
        return f"⚠️ Ошибка AI-анализа: {e}"
