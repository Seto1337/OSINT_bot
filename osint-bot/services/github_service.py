import base64
import aiohttp
from config import GITHUB_API_URL, GITHUB_TOKEN


def _headers():
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers


async def get_user(username: str) -> dict | None:
    async with aiohttp.ClientSession() as session:
        async with session.get(f"{GITHUB_API_URL}/users/{username}", headers=_headers()) as r:
            if r.status != 200:
                return None
            return await r.json()


async def get_repos(username: str) -> list:
    async with aiohttp.ClientSession() as session:
        url = f"{GITHUB_API_URL}/users/{username}/repos?per_page=100&sort=updated"
        async with session.get(url, headers=_headers()) as r:
            if r.status != 200:
                return []
            return await r.json()


async def get_user_events(username: str) -> list:
    async with aiohttp.ClientSession() as session:
        url = f"{GITHUB_API_URL}/users/{username}/events/public?per_page=30"
        async with session.get(url, headers=_headers()) as r:
            if r.status != 200:
                return []
            return await r.json()


async def get_repo_info(owner: str, repo: str) -> dict | None:
    async with aiohttp.ClientSession() as session:
        url = f"{GITHUB_API_URL}/repos/{owner}/{repo}"
        async with session.get(url, headers=_headers()) as r:
            if r.status != 200:
                return None
            return await r.json()


async def get_repo_tree(owner: str, repo: str) -> list:
    info = await get_repo_info(owner, repo)
    if not info:
        return []
    branch = info.get("default_branch", "main")

    async with aiohttp.ClientSession() as session:
        url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/git/trees/{branch}?recursive=1"
        async with session.get(url, headers=_headers()) as r:
            if r.status != 200:
                return []
            data = await r.json()
            return data.get("tree", [])


async def get_file_content(owner: str, repo: str, path: str) -> str | None:
    async with aiohttp.ClientSession() as session:
        url = f"{GITHUB_API_URL}/repos/{owner}/{repo}/contents/{path}"
        async with session.get(url, headers=_headers()) as r:
            if r.status != 200:
                return None
            data = await r.json()
            if data.get("encoding") != "base64":
                return None
            try:
                return base64.b64decode(data["content"]).decode("utf-8", errors="ignore")
            except Exception:
                return None


def analyze_repos(repos: list) -> dict:
    if not repos:
        return {}

    languages = {}
    total_stars = 0
    total_forks = 0
    topics_all = []

    for repo in repos:
        if repo.get("fork"):
            continue
        lang = repo.get("language")
        if lang:
            languages[lang] = languages.get(lang, 0) + 1
        total_stars += repo.get("stargazers_count", 0)
        total_forks += repo.get("forks_count", 0)
        topics_all.extend(repo.get("topics", []))

    top_langs = sorted(languages.items(), key=lambda x: x[1], reverse=True)[:5]
    top_topics = list(dict.fromkeys(topics_all))[:10]  # уникальные топики

    top_repos = sorted(
        [r for r in repos if not r.get("fork")],
        key=lambda x: x.get("stargazers_count", 0),
        reverse=True
    )[:5]

    return {
        "languages": top_langs,
        "total_stars": total_stars,
        "total_forks": total_forks,
        "topics": top_topics,
        "top_repos": top_repos,
        "original_count": len([r for r in repos if not r.get("fork")]),
        "fork_count": len([r for r in repos if r.get("fork")]),
    }


def analyze_activity(events: list) -> dict:
    if not events:
        return {}

    event_types = {}
    for e in events:
        t = e.get("type", "Other")
        event_types[t] = event_types.get(t, 0) + 1

    readable = {
        "PushEvent": "🔨 Коммиты",
        "PullRequestEvent": "🔀 Pull Requests",
        "IssuesEvent": "🐛 Issues",
        "WatchEvent": "⭐ Starred репозитории",
        "ForkEvent": "🍴 Форки",
        "CreateEvent": "🆕 Создание веток/тегов",
        "IssueCommentEvent": "💬 Комментарии",
        "ReleaseEvent": "📦 Релизы",
    }

    result = {}
    for k, v in event_types.items():
        label = readable.get(k, k)
        result[label] = v

    return dict(sorted(result.items(), key=lambda x: x[1], reverse=True))
