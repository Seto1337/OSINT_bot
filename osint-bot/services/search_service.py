import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import aiohttp
from config import GITHUB_API_URL, GITHUB_TOKEN


def _headers():
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers


async def search_by_name(name: str) -> dict:
    """Поиск GitHub аккаунтов по имени"""
    results = {"github_users": [], "links": {}}

    async with aiohttp.ClientSession() as session:
        url = f"{GITHUB_API_URL}/search/users?q={name}+in:name&per_page=5"
        async with session.get(url, headers=_headers()) as r:
            if r.status == 200:
                data = await r.json()
                results["github_users"] = data.get("items", [])
                results["total_count"] = data.get("total_count", 0)

    encoded = name.replace(" ", "+")
    encoded_url = name.replace(" ", "%20")
    results["links"] = {
        "linkedin": f"https://www.linkedin.com/search/results/people/?keywords={encoded}",
        "hh": f"https://hh.ru/search/resume?text={encoded}",
        "github_search": f"https://github.com/search?q={encoded}&type=users",
        "google": f"https://www.google.com/search?q={encoded_url}+site:github.com",
    }

    return results


async def search_by_email(email: str) -> dict:
    """Поиск GitHub аккаунта по email"""
    results = {"github_users": [], "total_count": 0}

    async with aiohttp.ClientSession() as session:
        url = f"{GITHUB_API_URL}/search/users?q={email}+in:email&per_page=5"
        async with session.get(url, headers=_headers()) as r:
            if r.status == 200:
                data = await r.json()
                results["github_users"] = data.get("items", [])
                results["total_count"] = data.get("total_count", 0)

        url2 = f"{GITHUB_API_URL}/search/commits?q=author-email:{email}&per_page=3"
        headers2 = _headers()
        headers2["Accept"] = "application/vnd.github.cloak-preview+json"
        async with session.get(url2, headers=headers2) as r:
            if r.status == 200:
                data = await r.json()
                commits = data.get("items", [])
                results["commits"] = commits
                authors = {}
                for commit in commits:
                    author = commit.get("author")
                    if author and author.get("login") not in authors:
                        authors[author["login"]] = author
                results["commit_authors"] = list(authors.values())

    return results
