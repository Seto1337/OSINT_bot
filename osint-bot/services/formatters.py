from datetime import datetime


def format_profile(user: dict, stats: dict) -> str:
    name = user.get("name") or user.get("login")
    login = user.get("login")
    bio = user.get("bio") or "—"
    location = user.get("location") or "—"
    company = user.get("company") or "—"
    blog = user.get("blog") or "—"
    followers = user.get("followers", 0)
    following = user.get("following", 0)
    public_repos = user.get("public_repos", 0)
    public_gists = user.get("public_gists", 0)
    twitter = user.get("twitter_username")

    created_at = user.get("created_at", "")
    if created_at:
        dt = datetime.strptime(created_at, "%Y-%m-%dT%H:%M:%SZ")
        created_str = dt.strftime("%d.%m.%Y")
    else:
        created_str = "—"

    lines = [
        f"👤 *{name}* (`{login}`)",
        f"",
        f"📝 Bio: {bio}",
        f"📍 Локация: {location}",
        f"🏢 Компания: {company}",
    ]

    if blog and blog != "—":
        lines.append(f"🔗 Сайт: {blog}")
    if twitter:
        lines.append(f"🐦 Twitter: @{twitter}")

    lines += [
        f"",
        f"📅 На GitHub с: {created_str}",
        f"👥 Подписчики: *{followers}* | Подписки: {following}",
        f"📦 Публичных репо: *{public_repos}* | Gists: {public_gists}",
    ]

    if stats:
        lines.append(f"")
        lines.append(f"📊 *Статистика репозиториев:*")
        lines.append(f"⭐ Всего звёзд: *{stats['total_stars']}*")
        lines.append(f"🍴 Всего форков: *{stats['total_forks']}*")
        lines.append(f"📁 Оригинальных: {stats['original_count']} | Форков: {stats['fork_count']}")

        if stats.get("languages"):
            langs = " · ".join([f"{l} ({c})" for l, c in stats["languages"]])
            lines.append(f"💻 Языки: {langs}")

        if stats.get("topics"):
            topics = " ".join([f"`{t}`" for t in stats["topics"][:6]])
            lines.append(f"🏷 Топики: {topics}")

    return "\n".join(lines)


def format_repos(repos_stats: dict, username: str) -> str:
    if not repos_stats or not repos_stats.get("top_repos"):
        return "📭 Репозиториев не найдено."

    lines = [f"📁 *Топ репозитории {username}:*\n"]

    for i, repo in enumerate(repos_stats["top_repos"], 1):
        rname = repo.get("name", "")
        desc = repo.get("description") or "без описания"
        stars = repo.get("stargazers_count", 0)
        forks = repo.get("forks_count", 0)
        lang = repo.get("language") or "—"
        url = repo.get("html_url", "")
        updated = repo.get("updated_at", "")
        if updated:
            dt = datetime.strptime(updated, "%Y-%m-%dT%H:%M:%SZ")
            updated_str = dt.strftime("%d.%m.%Y")
        else:
            updated_str = "—"

        lines.append(
            f"*{i}. [{rname}]({url})*\n"
            f"   📝 {desc[:80]}{'...' if len(desc) > 80 else ''}\n"
            f"   ⭐ {stars} · 🍴 {forks} · 💻 {lang} · 🕓 {updated_str}\n"
        )

    return "\n".join(lines)


def format_activity(activity: dict, username: str) -> str:
    if not activity:
        return f"📭 Нет публичной активности у {username}."

    lines = [f"📈 *Последняя активность {username}:*\n"]
    for label, count in activity.items():
        bar = "▓" * min(count, 10) + "░" * (10 - min(count, 10))
        lines.append(f"{label}: {bar} {count}")

    return "\n".join(lines)


def format_compare(user1: dict, stats1: dict, user2: dict, stats2: dict) -> str:
    def val(u, s, key):
        if key == "stars":
            return s.get("total_stars", 0) if s else 0
        if key == "repos":
            return u.get("public_repos", 0)
        if key == "followers":
            return u.get("followers", 0)
        if key == "forks":
            return s.get("total_forks", 0) if s else 0

    metrics = [
        ("⭐ Звёзды", "stars"),
        ("📦 Репозитории", "repos"),
        ("👥 Подписчики", "followers"),
        ("🍴 Форки", "forks"),
    ]

    l1 = user1.get("login", "User1")
    l2 = user2.get("login", "User2")

    lines = [f"⚔️ *Сравнение: {l1} vs {l2}*\n"]

    score1, score2 = 0, 0
    for label, key in metrics:
        v1 = val(user1, stats1, key)
        v2 = val(user2, stats2, key)
        if v1 > v2:
            winner = f"✅ {l1}"
            score1 += 1
        elif v2 > v1:
            winner = f"✅ {l2}"
            score2 += 1
        else:
            winner = "🤝 Ничья"
        lines.append(f"{label}: *{v1}* vs *{v2}* → {winner}")

    lines.append(f"\n🏆 Итог: {l1} {score1}:{score2} {l2}")
    if score1 > score2:
        lines.append(f"🥇 Победитель: *{l1}*")
    elif score2 > score1:
        lines.append(f"🥇 Победитель: *{l2}*")
    else:
        lines.append("🤝 Ничья!")

    return "\n".join(lines)


def format_name_search(results: dict, name: str) -> str:
    users = results.get("github_users", [])
    total = results.get("total_count", 0)
    links = results.get("links", {})

    lines = [f"🔍 *Поиск по ФИО: {name}*\n"]

    if users:
        lines.append(f"👤 *GitHub аккаунты* (найдено ~{total}):\n")
        for u in users:
            login = u.get("login", "")
            url = u.get("html_url", "")
            avatar = "👤"
            lines.append(f"{avatar} [{login}]({url})")
    else:
        lines.append("😔 GitHub аккаунты не найдены по этому имени.\n")

    lines.append(f"\n🌐 *Поиск в других источниках:*")
    lines.append(f"• [LinkedIn]({links.get('linkedin', '')})")
    lines.append(f"• [HH.ru]({links.get('hh', '')})")
    lines.append(f"• [GitHub поиск]({links.get('github_search', '')})")
    lines.append(f"• [Google → GitHub]({links.get('google', '')})")

    lines.append(f"\n💡 _Нажми на ссылку чтобы открыть поиск в браузере_")

    return "\n".join(lines)


def format_email_search(results: dict, email: str) -> str:
    users = results.get("github_users", [])
    total = results.get("total_count", 0)
    commit_authors = results.get("commit_authors", [])

    lines = [f"📧 *Поиск по email: {email}*\n"]

    if users:
        lines.append(f"👤 *Найдено в профилях GitHub* (~{total}):\n")
        for u in users:
            login = u.get("login", "")
            url = u.get("html_url", "")
            lines.append(f"• [{login}]({url})")
    else:
        lines.append("😔 Аккаунтов с этим email в профиле не найдено.\n")

    if commit_authors:
        lines.append(f"\n🔨 *Найдено в коммитах:*\n")
        for a in commit_authors:
            login = a.get("login", "")
            url = a.get("html_url", "")
            lines.append(f"• [{login}]({url})")

    if not users and not commit_authors:
        lines.append("\n💡 _Email не найден в публичных профилях и коммитах GitHub._")
        lines.append("_Возможно аккаунт скрыт или email не указан публично._")

    return "\n".join(lines)
