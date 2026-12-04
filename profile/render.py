#!/usr/bin/env python3
import base64
import datetime as dt
import io
import json
import math
import os
import random
import re
import sys
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape as _xml_escape

from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
CARDS = ROOT / "cards"
FONTS = ROOT / "fonts"
STATIC = os.environ.get("STATIC", "0") == "1"
TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()

BG = "#050506"
BORDER = "#27272B"
TEXT = "#F7F7F7"
MUTED = "#A1A1A7"
ORANGE = "#FF2B2B"
BUTTER = "#FFFFFF"
SAGE = "#B9B9BF"
BLUSH = "#8E8E95"
DARK = "#050506"
HEAT = ["#19191C", "#3A0E10", "#7A1014", "#B8141B", "#FF2B2B", "#FFFFFF"]

CONFIG = {
    "name": "TripleN",
    "login": os.environ.get("GITHUB_USERNAME", "imtriplen"),
    "roles": [
        "Full-Stack Developer",
        "Cyber Security Student",
        "Red Team Enthusiast",
        "Open-Source Builder",
    ],
    "location": "Kochi, Kerala, India",
    "college": "RedTeam Hacker Academy",
    "years": "Cyber Security",
    "learning": "Cloud security, advanced React and offensive tooling",
    "email": "triplenback001@gmail.com",
    "projects": [
        {
            "name": "sentinel-recon",
            "desc": "Async recon toolkit that maps attack surface and flags risky exposures before they ship.",
            "lang": "Python",
            "lang_icon": "python",
            "tech": ["fastapi", "docker", "redis"],
        },
        {
            "name": "redteam-notes",
            "desc": "Searchable field notes and engagement playbooks for red-team operators, built for speed.",
            "lang": "TypeScript",
            "lang_icon": "typescript",
            "tech": ["nextjs", "postgresql", "prisma"],
        },
        {
            "name": "phishguard",
            "desc": "Real-time phishing URL detector with explainable risk scoring and a live analyst dashboard.",
            "lang": "Python",
            "lang_icon": "python",
            "tech": ["flask", "mongodb", "docker"],
        },
        {
            "name": "devboard",
            "desc": "Full-stack project tracker with realtime boards, auth and a keyboard-first interface.",
            "lang": "JavaScript",
            "lang_icon": "javascript",
            "tech": ["react", "nodejs", "mongodb"],
        },
    ],
    "cp": [
        {"key": "leetcode", "name": "LeetCode", "value": 420, "unit": "solved", "ratio": 0.42, "color": ORANGE},
        {"key": "codechef", "name": "CodeChef", "value": "3 star", "unit": "1650 rating", "ratio": 0.68, "color": BLUSH},
        {"key": "geeksforgeeks", "name": "GeeksforGeeks", "value": 210, "unit": "solved", "ratio": 0.35, "color": SAGE},
        {"key": "hackerrank", "name": "HackerRank", "value": "5 star", "unit": "problem solving", "ratio": 0.83, "color": BUTTER},
    ],
    "links": [
        ("Email", "gmail", "mailto:triplenback001@gmail.com"),
        ("LinkedIn", "linkedin", "https://www.linkedin.com/in/imtriplen/"),
        ("LeetCode", "leetcode", "https://leetcode.com/u/imtriplen/"),
        ("CodeChef", "codechef", "https://www.codechef.com/users/imtriplen"),
        ("GFG", "geeksforgeeks", "https://www.geeksforgeeks.org/user/imtriplen/"),
        ("HackerRank", "hackerrank", "https://www.hackerrank.com/profile/imtriplen"),
        ("Instagram", "instagram", "https://www.instagram.com/im.naviinn/"),
    ],
}

ACHIEVEMENTS = [
    ("Pull Shark", "shark"),
    ("Quickdraw", "bolt"),
    ("Pair Extraordinaire", "pair"),
    ("YOLO", "rocket"),
    ("Public Sponsor", "heart"),
    ("Arctic Code Vault", "snow"),
    ("Galaxy Brain", "brain"),
    ("Starstruck", "star"),
]

SAMPLE_ACHIEVEMENTS = [
    {"name": "Pull Shark", "tier": 2, "glyph": "shark"},
    {"name": "Quickdraw", "tier": 1, "glyph": "bolt"},
    {"name": "Pair Extraordinaire", "tier": 2, "glyph": "pair"},
    {"name": "YOLO", "tier": 1, "glyph": "rocket"},
    {"name": "Public Sponsor", "tier": 1, "glyph": "heart"},
    {"name": "Arctic Code Vault", "tier": 1, "glyph": "snow"},
    {"name": "Galaxy Brain", "tier": 2, "glyph": "brain"},
]

ICONS = json.loads((ROOT / "icons.json").read_text(encoding="utf-8"))


def E(value):
    return _xml_escape(str(value), {'"': "&quot;", "'": "&apos;"})


def clamp(value, low, high):
    return max(low, min(high, value))


def mix(a, b, t):
    t = clamp(t, 0.0, 1.0)
    a = a.lstrip("#")
    b = b.lstrip("#")
    ar, ag, ab = int(a[0:2], 16), int(a[2:4], 16), int(a[4:6], 16)
    br, bg, bb = int(b[0:2], 16), int(b[2:4], 16), int(b[4:6], 16)
    return "#%02X%02X%02X" % (
        round(ar + (br - ar) * t),
        round(ag + (bg - ag) * t),
        round(ab + (bb - ab) * t),
    )


def luminance(hex_color):
    c = hex_color.lstrip("#")
    r, g, b = int(c[0:2], 16) / 255, int(c[2:4], 16) / 255, int(c[4:6], 16) / 255
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def logo_color(hex_color):
    if luminance(hex_color) > 0.72:
        return mix(hex_color, "#27272B", 0.62)
    return hex_color


def logo(key, cx, cy, size, color=None, opacity=1.0):
    icon = ICONS.get(key)
    if not icon:
        letter = (key or "?")[0].upper()
        return (
            f'<g opacity="{opacity}"><circle cx="{cx}" cy="{cy}" r="{size/2}" fill="{color or MUTED}"/>'
            f'<text x="{cx}" y="{cy+size*0.18}" font-size="{size*0.6}" font-weight="700" fill="{DARK}" '
            f'text-anchor="middle" font-family="Bricolage">{E(letter)}</text></g>'
        )
    fill = logo_color(icon["hex"]) if color is None else color
    s = size / 24.0
    return (
        f'<g opacity="{opacity}" transform="translate({cx-size/2:.2f},{cy-size/2:.2f}) scale({s:.5f})">'
        f'<path d="{icon["path"]}" fill="{fill}"/></g>'
    )


class FontBook:
    def __init__(self):
        self.specs = {
            500: ("Bricolage", FONTS / "Bricolage-500.woff"),
            700: ("Bricolage", FONTS / "Bricolage-700.woff"),
            800: ("Bricolage", FONTS / "Bricolage-800.woff"),
            "mono": ("FragmentMono", FONTS / "FragmentMono-400.woff"),
        }
        self.data = {}
        for key, (family, path) in self.specs.items():
            font = TTFont(str(path))
            self.data[key] = {
                "family": family,
                "path": path,
                "cmap": font.getBestCmap(),
                "metrics": font["hmtx"].metrics,
                "upm": font["head"].unitsPerEm,
            }

    def measure(self, text, size, weight=500, mono=False):
        info = self.data["mono" if mono else weight]
        total = 0
        for ch in text:
            gid = info["cmap"].get(ord(ch))
            if gid is None:
                gid = info["cmap"].get(ord("?"))
            if gid is not None:
                total += info["metrics"][gid][0]
        return total / info["upm"] * size

    def face(self, key, chars):
        info = self.data[key]
        if not chars:
            return ""
        font = TTFont(str(info["path"]))
        options = subset.Options()
        options.flavor = "woff"
        options.desubroutinize = True
        options.layout_features = ["*"]
        subsetter = subset.Subsetter(options=options)
        subsetter.populate(text="".join(sorted(chars)))
        subsetter.subset(font)
        font.flavor = "woff"
        buf = io.BytesIO()
        font.save(buf)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        weight = 400 if key == "mono" else key
        return (
            f"@font-face{{font-family:'{info['family']}';font-weight:{weight};font-style:normal;"
            f"src:url(data:font/woff;base64,{b64}) format('woff');}}"
        )


FB = FontBook()
A = "" if STATIC else "a"


def kf(name, frames):
    return f"@keyframes {name}{{{''.join(f'{p}%{{{d}}}' for p, d in frames)}}}"


class Card:
    def __init__(self, width, height, desc):
        self.w = width
        self.h = height
        self.desc = desc
        self.parts = []
        self.used = {500: set(), 700: set(), 800: set(), "mono": set()}

    def add(self, markup):
        if markup:
            self.parts.append(markup)

    def text(self, x, y, value, size=15, weight=500, fill=TEXT, anchor="start", mono=False,
             opacity=1.0, ls=None, extra=""):
        key = "mono" if mono else weight
        self.used.setdefault(key, set()).update(str(value))
        if mono:
            self.used["mono"].add(" ")
        fam = "FragmentMono" if mono else "Bricolage"
        fw = 400 if mono else weight
        attrs = [f'x="{x:.2f}"', f'y="{y:.2f}"', f'font-family="{fam}"', f'font-size="{size}"',
                 f'font-weight="{fw}"', f'fill="{fill}"', f'text-anchor="{anchor}"']
        if opacity != 1.0:
            attrs.append(f'opacity="{opacity}"')
        if ls is not None:
            attrs.append(f'letter-spacing="{ls}"')
        if extra:
            attrs.append(extra)
        return f'<text {" ".join(attrs)}>{E(value)}</text>'

    def width(self, value, size, weight=500, mono=False):
        return FB.measure(str(value), size, weight, mono)

    def wrap(self, value, max_width, size, weight=500, mono=False, max_lines=None):
        words = str(value).split()
        lines = []
        current = ""
        for word in words:
            probe = word if not current else current + " " + word
            if self.width(probe, size, weight, mono) <= max_width or not current:
                current = probe
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        if max_lines and len(lines) > max_lines:
            lines = lines[:max_lines]
            last = lines[-1]
            while self.width(last + "...", size, weight, mono) > max_width and last:
                last = last[:-1]
            lines[-1] = last + "..."
        return lines

    def common_css(self):
        static_rules = "*{animation:none!important}.smil{display:none!important}.rest{display:inline!important}" if STATIC else ""
        return (
            "text{font-family:'Bricolage',sans-serif;font-kerning:normal}"
            ".rest{display:none}"
            "@media (prefers-reduced-motion: reduce){.a{animation:none!important}"
            ".smil{display:none!important}.rest{display:inline!important}}"
            + static_rules
        )

    def render(self, extra_defs="", extra_css=""):
        faces = []
        for key in (500, 700, 800, "mono"):
            chars = set(self.used.get(key, set()))
            chars.add(" ")
            faces.append(FB.face(key, chars))
        style = "".join(faces) + self.common_css() + extra_css
        desc = E(self.desc)
        return (
            f'<?xml version="1.0" encoding="UTF-8"?><svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
            f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{desc}">'
            f"<title>{desc}</title><desc>{desc}</desc>"
            f"<style>{style}</style><defs>{extra_defs}</defs>"
            f'<rect x="0" y="0" width="{self.w}" height="{self.h}" rx="18" fill="{BG}" '
            f'stroke="{BORDER}" stroke-width="1"/>'
            + "".join(self.parts)
            + "</svg>"
        )


def card_shell(card, kicker, title, note=None, accent=ORANGE, y=44):
    card.add(card.text(48, y, kicker, 11, 500, accent, mono=True, ls="2.4"))
    card.add(card.text(48, y + 34, title, 30, 700, TEXT))
    if note:
        card.add(card.text(card.w - 48, y + 6, note, 11, 500, MUTED, anchor="end", mono=True))


def sample_pill(card, x, y):
    card.add(
        f'<g><rect x="{x}" y="{y}" width="84" height="22" rx="11" fill="#141416" stroke="{BORDER}"/>'
        f'<circle cx="{x+13}" cy="{y+11}" r="3.2" fill="{BUTTER}"/>'
        + card.text(x + 22, y + 15, "SAMPLE DATA", 8.5, 500, BUTTER, mono=True, ls="0.8")
        + "</g>"
    )


def soften(value, factor=0.45):
    return mix(value, BG, factor)


def hex_points(cx, cy, r):
    pts = []
    for i in range(6):
        a = math.radians(-90 + i * 60)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)


def heat_level(count, thresholds):
    if count <= 0:
        return 0
    level = 1
    for threshold in thresholds:
        if count > threshold:
            level += 1
    return clamp(level, 0, 5)


def quantile(values, q):
    if not values:
        return 0
    index = (len(values) - 1) * q
    lo = int(math.floor(index))
    hi = int(math.ceil(index))
    if lo == hi:
        return values[lo]
    return values[lo] * (hi - index) + values[hi] * (index - lo)


def parse_date(value):
    try:
        return dt.date.fromisoformat(str(value)[:10])
    except Exception:
        return dt.date.today()


def fmt_date(value, style="short"):
    if isinstance(value, str):
        value = parse_date(value)
    return value.strftime("%b %d, %Y" if style == "long" else "%b %d")


def empty_week(offset=0):
    today = dt.date.today()
    sunday = today - dt.timedelta(days=(today.weekday() + 1) % 7)
    days = []
    for i in range(7):
        day = sunday - dt.timedelta(weeks=1 + offset) + dt.timedelta(days=i)
        days.append({"date": day.isoformat(), "count": 0, "weekday": i})
    return days


def normalize_weeks(weeks):
    out = []
    for week in weeks:
        days = []
        for i in range(7):
            if i < len(week):
                item = week[i]
                days.append({
                    "date": str(item.get("date", ""))[:10],
                    "count": int(item.get("count", item.get("contributionCount", 0)) or 0),
                    "weekday": int(item.get("weekday", i)),
                })
            else:
                days.append({"date": "", "count": 0, "weekday": i})
        out.append(days)
    while len(out) < 53:
        out.insert(0, empty_week(len(out)))
    return out[-53:]


def sample_weeks():
    rng = random.Random(20261204)
    today = dt.date.today()
    sunday_this = today - dt.timedelta(days=(today.weekday() + 1) % 7)
    start = sunday_this - dt.timedelta(weeks=52)
    weeks = []
    for w in range(53):
        days = []
        for d in range(7):
            day = start + dt.timedelta(weeks=w, days=d)
            weekend = d in (0, 6)
            base = 0 if weekend else 2
            chance = 0.42 if weekend else 0.78
            if rng.random() < chance:
                count = base + int(abs(rng.gauss(4.4, 4.0)))
                if rng.random() < 0.07:
                    count += rng.randint(8, 18)
            else:
                count = 0
            if day > today:
                count = 0
            days.append({"date": day.isoformat(), "count": count, "weekday": d})
        weeks.append(days)
    return weeks


def calendar_stats(weeks):
    days = [day for week in weeks for day in week if day["date"]]
    days.sort(key=lambda d: d["date"])
    counts = [d["count"] for d in days]
    nonzero = sorted(c for c in counts if c > 0)
    thresholds = [quantile(nonzero, q) for q in (0.2, 0.4, 0.6, 0.8)]
    by_date = {d["date"]: d["count"] for d in days}
    today = dt.date.today()
    cursor = today
    if by_date.get(today.isoformat(), 0) == 0:
        cursor = today - dt.timedelta(days=1)
    current = 0
    current_end = cursor
    while by_date.get(cursor.isoformat(), 0) > 0:
        current += 1
        cursor -= dt.timedelta(days=1)
    current_start = current_end - dt.timedelta(days=max(current - 1, 0))
    longest = 0
    run = 0
    best_start = best_end = run_start = None
    for d in days:
        if d["count"] > 0:
            if run == 0:
                run_start = parse_date(d["date"])
            run += 1
            if run > longest:
                longest = run
                best_start = run_start
                best_end = parse_date(d["date"])
        else:
            run = 0
    busiest = max(days, key=lambda d: d["count"]) if days else {"date": today.isoformat(), "count": 0}
    return {
        "days": days,
        "thresholds": thresholds,
        "total": sum(counts),
        "current": current,
        "current_start": current_start,
        "current_end": current_end,
        "longest": longest,
        "longest_start": best_start,
        "longest_end": best_end,
        "busiest": busiest,
        "today": today,
    }


def fetch_github(login):
    if not TOKEN:
        return None
    query = """
    query($login:String!){
      user(login:$login){
        name login bio location avatarUrl createdAt
        followers{totalCount} following{totalCount}
        repositories(first:100, ownerAffiliations:OWNER, isFork:false, orderBy:{field:STARRED_AT,direction:DESC}){
          totalCount
          nodes{ name stargazerCount isFork primaryLanguage{name color} languages(first:12){edges{size node{name color}}} }
        }
        contributionsCollection{
          totalCommitContributions totalPullRequestContributions totalIssueContributions totalRepositoryContributions
          contributionCalendar{ totalContributions weeks{ contributionDays{ date contributionCount weekday } } }
        }
        pullRequests{totalCount}
        issues{totalCount}
        repositoriesContributedTo(first:1, includeUserRepositories:false){totalCount}
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "profile-cards-renderer",
            "Accept": "application/vnd.github+json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            body = json.loads(response.read().decode("utf-8"))
        if body.get("errors"):
            print("GraphQL errors:", body["errors"], file=sys.stderr)
            return None
        user = body.get("data", {}).get("user")
        if not user:
            return None
        repo_nodes = user["repositories"]["nodes"]
        languages = {}
        for repo in repo_nodes:
            for edge in (repo.get("languages") or {}).get("edges", []):
                name = edge["node"]["name"]
                color = edge["node"].get("color") or MUTED
                languages.setdefault(name, {"bytes": 0, "color": color})
                languages[name]["bytes"] += int(edge.get("size", 0))
        lang_list = sorted(
            [{"name": k, "bytes": v["bytes"], "color": v["color"]} for k, v in languages.items()],
            key=lambda x: x["bytes"], reverse=True,
        )
        weeks = []
        for week in user["contributionsCollection"]["contributionCalendar"]["weeks"]:
            weeks.append([
                {"date": d["date"], "count": int(d["contributionCount"]), "weekday": int(d["weekday"])}
                for d in week["contributionDays"]
            ])
        collection = user["contributionsCollection"]
        return {
            "login": user["login"],
            "name": user.get("name") or login,
            "bio": user.get("bio") or "",
            "location": user.get("location") or "",
            "avatar_url": user.get("avatarUrl") or "",
            "created_at": user.get("createdAt") or "",
            "followers": int(user["followers"]["totalCount"]),
            "following": int(user["following"]["totalCount"]),
            "stars": sum(int(r.get("stargazerCount", 0)) for r in repo_nodes),
            "repos": int(user["repositories"]["totalCount"]),
            "commits": int(collection.get("totalCommitContributions", 0)),
            "prs": int(collection.get("totalPullRequestContributions", 0)),
            "issues": int(collection.get("totalIssueContributions", 0)),
            "contributed_to": int(user["repositoriesContributedTo"]["totalCount"]),
            "weeks": normalize_weeks(weeks),
            "languages": lang_list,
        }
    except Exception as exc:
        print("GitHub fetch failed:", exc, file=sys.stderr)
        return None


def scrape_achievements(login):
    url = f"https://github.com/{login}?tab=achievements"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 profile-cards"})
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            html = response.read().decode("utf-8", errors="ignore")
        plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
        found = []
        for name, glyph in ACHIEVEMENTS:
            idx = plain.find(name)
            if idx < 0:
                continue
            match = re.search(r"\bx([1-9])\b", plain[idx: idx + 160])
            found.append({"name": name, "tier": int(match.group(1)) if match else 1, "glyph": glyph})
        if found:
            return found
    except Exception as exc:
        print("Achievement scrape failed:", exc, file=sys.stderr)
    return None


def sample_languages():
    rows = [("Python", "#FF2B2B", 38), ("TypeScript", "#FFFFFF", 27), ("JavaScript", "#B9B9BF", 16),
            ("Go", "#8E8E95", 8), ("Rust", "#000000", 5), ("Other", "#A1A1A7", 6)]
    return [{"name": n, "color": c, "bytes": p, "pct": p} for n, c, p in rows]


def download_avatar(login, avatar_url=""):
    cache = ROOT / ".avatar.png"
    urls = []
    if avatar_url:
        urls.append(avatar_url)
    urls.extend([f"https://avatars.githubusercontent.com/{login}", f"https://github.com/{login}.png"])
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 profile-cards"})
            with urllib.request.urlopen(req, timeout=25) as response:
                image = Image.open(io.BytesIO(response.read())).convert("RGB")
            side = min(image.size)
            image = image.crop(((image.width - side) // 2, (image.height - side) // 2,
                                (image.width + side) // 2, (image.height + side) // 2)).resize((320, 320), Image.LANCZOS)
            image.save(cache)
            return image
        except Exception:
            continue
    if cache.exists():
        try:
            return Image.open(cache).convert("RGB")
        except Exception:
            pass
    image = Image.new("RGB", (320, 320), "#141416")
    draw = ImageDraw.Draw(image)
    for y in range(320):
        draw.line([(0, y), (320, y)], fill=mix("#18181A", "#3A0C0E", y / 319))
    draw.ellipse((40, 40, 280, 280), fill=ORANGE)
    image = image.filter(ImageFilter.GaussianBlur(0.4))
    draw = ImageDraw.Draw(image)
    draw.text((160, 160), "TN", fill=DARK, anchor="mm", font_size=88)
    image.save(cache)
    return image


def image_b64(image):
    buf = io.BytesIO()
    image.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def avatar_tiles(image, radius=118, spacing=10.0):
    img = image.convert("RGB").resize((320, 320), Image.LANCZOS)
    pixels = img.load()
    tiles = []
    n = int(radius // spacing)
    index = 0
    for gy_i in range(-n, n + 1):
        for gx_i in range(-n, n + 1):
            gx, gy = gx_i * spacing, gy_i * spacing
            if gx * gx + gy * gy > (radius - 4) ** 2:
                continue
            px = int(clamp((gx + radius) / (2 * radius), 0, 0.999) * 319)
            py = int(clamp((gy + radius) / (2 * radius), 0, 0.999) * 319)
            r = g = b = 0
            for oy in (-2, 0, 2):
                for ox in (-2, 0, 2):
                    rr, gg, bb = pixels[clamp(px + ox, 0, 319), clamp(py + oy, 0, 319)]
                    r += rr
                    g += gg
                    b += bb
            tiles.append((gx, gy, "#%02X%02X%02X" % (r // 9, g // 9, b // 9), index))
            index += 1
    return tiles


def build_data():
    login = CONFIG["login"]
    fetched = fetch_github(login)
    sample = fetched is None
    if fetched:
        data = fetched
    else:
        data = {
            "login": login, "name": CONFIG["name"],
            "bio": "Full-stack developer and red-team student building sharp, secure products.",
            "location": CONFIG["location"], "avatar_url": "", "created_at": "2021-04-12T00:00:00Z",
            "followers": 128, "following": 64, "stars": 342, "repos": 41,
            "commits": 980, "prs": 142, "issues": 57, "contributed_to": 18,
            "weeks": sample_weeks(), "languages": sample_languages(),
        }
    data["weeks"] = normalize_weeks(data["weeks"])
    data["stats"] = calendar_stats(data["weeks"])
    data["yearly"] = data["stats"]["total"]
    data["sample"] = sample
    if not data["languages"]:
        data["languages"] = sample_languages()
    lang_total = sum(x["bytes"] for x in data["languages"]) or 1
    data["languages"] = sorted(data["languages"], key=lambda x: x["bytes"], reverse=True)[:6]
    for lang in data["languages"]:
        lang["pct"] = round(lang["bytes"] / lang_total * 100, 1)
    try:
        created = dt.datetime.fromisoformat(str(data["created_at"]).replace("Z", "+00:00")).date()
    except Exception:
        created = dt.date.today()
    data["created"] = created
    data["age_years"] = round(max((dt.date.today() - created).days, 0) / 365.25, 1)
    achievements = scrape_achievements(login)
    data["achievements"] = achievements or SAMPLE_ACHIEVEMENTS
    data["achievements_sample"] = achievements is None
    avatar = download_avatar(login, data.get("avatar_url", ""))
    data["avatar_img"] = avatar
    data["avatar_b64"] = image_b64(avatar)
    data["avatar_tiles"] = avatar_tiles(avatar)
    score = (data["stars"] + data["commits"] * 0.035 + data["prs"] * 1.6 +
             data["followers"] * 2.2 + data["repos"] * 1.1 + data["yearly"] * 0.02)
    data["rank"] = "S" if score >= 700 else "A+" if score >= 460 else "A" if score >= 300 else \
        "A-" if score >= 190 else "B+" if score >= 110 else "B"
    data["score"] = score
    return data


def card_header(d):
    card = Card(1280, 440, "TripleN profile header with animated avatar, contribution halo and live GitHub stats")
    weekly = [sum(day["count"] for day in week) for week in d["weeks"]][-52:]
    weekly_thresholds = [quantile(sorted(set(weekly)), q) for q in (0.2, 0.4, 0.6, 0.8)]
    defs = (
        '<clipPath id="avclip"><circle cx="250" cy="203" r="118"/></clipPath>'
        '<clipPath id="sweepclip"><circle cx="250" cy="203" r="118"/></clipPath>'
        '<linearGradient id="ringGrad" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="{ORANGE}"/><stop offset=".36" stop-color="{BUTTER}"/>'
        f'<stop offset=".7" stop-color="{SAGE}"/><stop offset="1" stop-color="{ORANGE}"/></linearGradient>'
        '<linearGradient id="scanGrad" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0" stop-color="{BUTTER}" stop-opacity="0"/>'
        '<stop offset=".5" stop-color="#FFFFFF" stop-opacity=".92"/>'
        f'<stop offset="1" stop-color="{BUTTER}" stop-opacity="0"/></linearGradient>'
        '<radialGradient id="avGlow" cx="50%" cy="50%" r="50%">'
        f'<stop offset=".55" stop-color="{ORANGE}" stop-opacity="0"/>'
        f'<stop offset=".82" stop-color="{ORANGE}" stop-opacity=".18"/>'
        f'<stop offset="1" stop-color="{ORANGE}" stop-opacity="0"/></radialGradient>'
    )
    css = (
        kf("tileFly", [
            (0, "opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.35)"),
            (10, "opacity:1"),
            (20, "opacity:1;transform:translate(0,0) rotate(0deg) scale(1)"),
            (70, "opacity:1;transform:translate(0,0) rotate(0deg) scale(1)"),
            (82, "opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.35)"),
            (100, "opacity:0;transform:translate(var(--dx),var(--dy)) rotate(var(--r)) scale(.35)"),
        ])
        + kf("photoFade", [(0, "opacity:1"), (68, "opacity:1"), (73, "opacity:0"),
                           (79, "opacity:0"), (82, "opacity:1"), (100, "opacity:1")])
        + kf("scanSweep", [(0, "opacity:0;transform:translateX(-150px) rotate(-18deg)"),
                           (20, "opacity:0;transform:translateX(-150px) rotate(-18deg)"),
                           (24, "opacity:.9"),
                           (34, "opacity:0;transform:translateX(150px) rotate(-18deg)"),
                           (100, "opacity:0;transform:translateX(150px) rotate(-18deg)")])
        + kf("ringSpin", [(0, "transform:rotate(0deg)"), (100, "transform:rotate(360deg)")])
        + ".tile{opacity:0;transform-box:fill-box}"
        + ".spin{transform-box:view-box;transform-origin:250px 203px;animation:ringSpin 16s linear infinite}"
        + ".scan{transform-box:view-box;animation:scanSweep 14s linear infinite}"
        + ".photo{animation:photoFade 14s linear infinite}"
        + ".tile{animation:tileFly 14s ease-in-out infinite}"
    )
    card.add(f'<circle cx="250" cy="203" r="176" fill="url(#avGlow)"/>')
    for i, total in enumerate(weekly):
        angle = i * 360.0 / max(len(weekly), 1) - 90
        level = heat_level(total, weekly_thresholds)
        card.add(
            f'<g transform="translate(250,203) rotate({angle:.2f})">'
            f'<rect x="-1.7" y="-163" width="3.4" height="{8 + level * 3.6:.1f}" rx="1.7" '
            f'fill="{HEAT[level]}" opacity="{0.55 + level * 0.09:.2f}"/></g>'
        )
    card.add('<circle cx="250" cy="203" r="178" fill="none" stroke="#3A3A3E" stroke-width="1" stroke-dasharray="2 9" opacity=".8"/>')
    card.add(f'<g class="{A} spin"><circle cx="250" cy="203" r="124" fill="none" stroke="url(#ringGrad)" stroke-width="7" stroke-linecap="round"/></g>')
    card.add(f'<circle cx="250" cy="203" r="132" fill="none" stroke="{BORDER}" stroke-width="1"/>')
    rng = random.Random(7)
    tile_markup = []
    for gx, gy, color, index in d["avatar_tiles"]:
        dx = int((gx / 118.0) * rng.uniform(150, 260))
        dy = int((gy / 118.0) * rng.uniform(110, 210)) - rng.randint(10, 60)
        rot = rng.randint(-220, 220)
        tile_markup.append(
            f'<rect x="{250+gx-5.25:.2f}" y="{203+gy-5.25:.2f}" width="10.5" height="10.5" '
            f'fill="{color}" class="{A} tile" style="--dx:{dx}px;--dy:{dy}px;--r:{rot}deg;'
            f'animation-delay:{round(index * 0.006, 3)}s"/>'
        )
    card.add(f'<g clip-path="url(#avclip)">{"".join(tile_markup)}')
    card.add(
        f'<image class="{A} photo" x="132" y="85" width="236" height="236" '
        f'preserveAspectRatio="xMidYMid slice" href="data:image/png;base64,{d["avatar_b64"]}"/>'
    )
    card.add(f'<g clip-path="url(#sweepclip)"><rect class="{A} scan" x="170" y="70" width="160" height="270" fill="url(#scanGrad)" opacity="0"/></g>')
    card.add("</g>")
    card.add(f'<circle cx="250" cy="203" r="118" fill="none" stroke="{BORDER}" stroke-width="2"/>')

    orbit = ["react", "nodejs", "typescript", "docker", "python", "linux", "git", "mongodb"]
    orbit_colors = [ORANGE, BUTTER, SAGE, BLUSH]
    for i, key in enumerate(orbit):
        angle = math.radians(i * 45 + 20)
        x, y = 250 + 178 * math.cos(angle), 203 + 178 * math.sin(angle)
        card.add(
            f'<g class="rest" transform="translate({x:.1f},{y:.1f})"><circle r="17" '
            f'fill="#141416" stroke="{BORDER}"/>' + logo(key, 0, 0, 17, orbit_colors[i % len(orbit_colors)]) + "</g>"
        )
    if not STATIC:
        inner = []
        for i, key in enumerate(orbit):
            angle = math.radians(i * 45 + 20)
            x, y = 250 + 178 * math.cos(angle), 203 + 178 * math.sin(angle)
            inner.append(
                f'<g transform="translate({x:.1f},{y:.1f})"><g>'
                '<animateTransform attributeName="transform" type="rotate" from="360 0 0" to="0 0 0" dur="34s" repeatCount="indefinite"/>'
                f'<circle r="17" fill="#141416" stroke="{BORDER}"/>' + logo(key, 0, 0, 17, orbit_colors[i % len(orbit_colors)]) + "</g></g>"
            )
        card.add(
            '<g class="smil"><g><animateTransform attributeName="transform" type="rotate" '
            'from="0 250 203" to="360 250 203" dur="34s" repeatCount="indefinite"/>'
            + "".join(inner) + "</g></g>"
        )
    card.add(
        f'<g><rect x="155" y="401" width="190" height="27" rx="13.5" fill="#141416" stroke="{BORDER}"/>'
        f'<circle cx="171" cy="414.5" r="7" fill="{SAGE}" opacity=".18"/>'
        f'<circle cx="171" cy="414.5" r="4" fill="{SAGE}"/>'
        + card.text(182, 418.5, "open to internships", 10.5, 500, TEXT, mono=True) + "</g>"
    )
    if d["sample"]:
        sample_pill(card, 1168, 26)
    card.add(card.text(520, 76, "~/github $", 15, 500, SAGE, mono=True))
    card.add(card.text(624, 76, "whoami", 15, 500, MUTED, mono=True))
    card.add(card.text(520, 152, d["name"], 70, 800, TEXT))
    card.add(f'<circle cx="{520 + card.width(d["name"], 70, 800) + 16:.1f}" cy="126" r="7" fill="{ORANGE}"/>')

    tw_x, tw_y, tw_size = 520, 194, 22
    if STATIC:
        card.add(card.text(tw_x, tw_y, CONFIG["roles"][0], tw_size, 400, BUTTER, mono=True))
        card.add(f'<rect x="{tw_x + card.width(CONFIG["roles"][0], tw_size, mono=True) + 5:.1f}" y="{tw_y-18}" width="11" height="21" fill="{ORANGE}"/>')
    else:
        clip_defs, groups = [], []
        for i, role in enumerate(CONFIG["roles"]):
            tw = card.width(role, tw_size, mono=True)
            p0, p1 = i / 4.0, (i + 1) / 4.0
            clip_defs.append(
                f'<clipPath id="twc{i}"><rect x="{tw_x}" y="{tw_y-22}" width="0" height="30">'
                f'<animate attributeName="width" values="0;0;{tw:.1f};{tw:.1f};0;0" '
                f'keyTimes="0;{p0:.4f};{p0+0.06:.4f};{p1-0.01:.4f};{p1:.4f};1" dur="16s" repeatCount="indefinite"/>'
                "</rect></clipPath>"
            )
            groups.append(
                '<g class="smil" opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" '
                f'keyTimes="0;{p0:.4f};{p0+0.002:.4f};{p1-0.002:.4f};{p1:.4f};1" dur="16s" repeatCount="indefinite"/>'
                + card.text(tw_x, tw_y, role, tw_size, 400, BUTTER, mono=True, extra=f'clip-path="url(#twc{i})"')
                + f'<rect x="{tw_x+tw+6:.1f}" y="{tw_y-18}" width="11" height="21" fill="{ORANGE}"/></g>'
            )
        defs += "".join(clip_defs)
        card.add("".join(groups))
        card.add(
            f'<g class="rest">{card.text(tw_x, tw_y, CONFIG["roles"][0], tw_size, 400, BUTTER, mono=True)}'
            f'<rect x="{tw_x + card.width(CONFIG["roles"][0], tw_size, mono=True) + 6:.1f}" y="{tw_y-18}" width="11" height="21" fill="{ORANGE}"/></g>'
        )

    info = [
        ("pin", CONFIG["location"]),
        ("cap", f'{CONFIG["college"]} / {CONFIG["years"]}'),
        ("book", f'currently learning: {CONFIG["learning"]}'),
    ]
    styles = {
        "pin": f'<path d="M0-9c-4.4 0-8 3.5-8 7.9C-8 4.9 0 13 0 13s8-8.1 8-13.1C8-5.5 4.4-9 0-9Z" fill="none" stroke="{ORANGE}" stroke-width="1.6"/><circle cx="0" cy="-1" r="2.4" fill="{ORANGE}"/>',
        "cap": f'<path d="M-11-2 0-8l11 6-11 6-11-6Z" fill="{BUTTER}"/><path d="M-6 1v5c0 2.4 12 2.4 12 0V1" fill="none" stroke="{BUTTER}" stroke-width="1.6"/>',
        "book": f'<path d="M-9-7h7c1.4 0 2 .6 2 2v12c0-1.4-.6-2-2-2h-7V-7Z" fill="none" stroke="{SAGE}" stroke-width="1.5"/><path d="M9-7H2c-1.4 0-2 .6-2 2v12c0-1.4.6-2 2-2h7V-7Z" fill="none" stroke="{SAGE}" stroke-width="1.5"/>',
    }
    for i, (icon_key, value) in enumerate(info):
        y = 246 + i * 31
        card.add(f'<g transform="translate(531,{y-4})">{styles[icon_key]}</g>')
        card.add(card.text(548, y, value, 14, 500, MUTED))
    card.add(card.text(520, 352, "// building secure products, one commit at a time", 11, 500, mix(MUTED, BG, 0.25), mono=True))
    stats = [(d["followers"], "followers"), (d["stars"], "stars"), (d["repos"], "repos"), (d["yearly"], "contributions")]
    for i, (value, label) in enumerate(stats):
        x = 520 + i * 178
        card.add(card.text(x, 400, value, 30, 700, TEXT if i != 3 else BUTTER))
        card.add(card.text(x, 419, label.upper(), 9.5, 500, MUTED, mono=True, ls="1.3"))
    card.add(f'<line x1="520" y1="368" x2="1220" y2="368" stroke="{BORDER}" stroke-width="1"/>')
    return card.render(defs, css)


def card_about(d):
    card = Card(1280, 640, "About TripleN as an animated chat conversation")
    messages = [
        ("q", "Hey! What do you actually build?"),
        ("a", "Full-stack web apps: React and Next.js on the front, Node, Express and Postgres on the back."),
        ("q", "And the cyber security side?"),
        ("a", "Red-team mindset. I recon, break and harden systems, then write the playbook for the next person."),
        ("q", "What are you learning right now?"),
        ("a", "Cloud security, advanced React patterns and offensive tooling in Python."),
        ("q", "Where are you based?"),
        ("a", "Kochi, Kerala, India. Late-night builds, early ships."),
    ]
    defs = '<clipPath id="miniAv"><circle cx="70" cy="61" r="19"/></clipPath>'
    card.add(f'<rect x="28" y="22" width="1224" height="76" rx="16" fill="#141416" stroke="{BORDER}"/>')
    card.add(f'<image x="51" y="42" width="38" height="38" preserveAspectRatio="xMidYMid slice" clip-path="url(#miniAv)" href="data:image/png;base64,{d["avatar_b64"]}"/>')
    card.add(f'<circle cx="70" cy="61" r="19" fill="none" stroke="{BORDER}" stroke-width="2"/>')
    card.add(f'<circle cx="84" cy="75" r="5.5" fill="{SAGE}" stroke="#141416" stroke-width="2"/>')
    card.add(card.text(102, 55, "imtriplen", 16, 700, TEXT))
    card.add(card.text(102, 77, "online \u00b7 usually replies in a commit", 11.5, 500, SAGE, mono=True))
    for i, color in enumerate([ORANGE, BUTTER, SAGE]):
        card.add(f'<circle cx="{1196 - i * 18}" cy="60" r="4.5" fill="{color}" opacity=".7"/>')
    card.add(card.text(1216, 92, "dm", 10, 500, MUTED, anchor="end", mono=True))

    bubble_font = 14.5
    max_w = 620
    y = 132.0
    rows = []
    for side, text in messages:
        lines = card.wrap(text, max_w - 34, bubble_font, 500, max_lines=2)
        tw = max(card.width(line, bubble_font, 500) for line in lines)
        bw = tw + 34
        bh = len(lines) * 20 + 20
        rows.append((side, lines, bw, bh, y))
        y += bh + 14
    css = ""
    for i, (side, lines, bw, bh, ry) in enumerate(rows):
        appear = (0.45 + i * 0.95) / 9.0
        typ_start = max(appear - 0.12, 0.0)
        css += kf(f"msg{i}", [
            (0, "opacity:0;transform:translateY(10px)"),
            (round(typ_start * 100, 3), "opacity:0;transform:translateY(10px)"),
            (round((appear - 0.004) * 100, 3), "opacity:0;transform:translateY(10px)"),
            (round((appear + 0.012) * 100, 3), "opacity:1;transform:translateY(0)"),
            (100, "opacity:1;transform:translateY(0)"),
        ])
        css += kf(f"typ{i}", [
            (0, "opacity:0"), (round(typ_start * 100, 3), "opacity:0"),
            (round((typ_start + 0.012) * 100, 3), "opacity:1"),
            (round((appear - 0.008) * 100, 3), "opacity:1"),
            (round(appear * 100, 3), "opacity:0"), (100, "opacity:0"),
        ])
    css += (kf("dotBounce", [(0, "transform:translateY(0);opacity:.45"), (40, "transform:translateY(-4px);opacity:1"),
                            (80, "transform:translateY(0);opacity:.45"), (100, "transform:translateY(0);opacity:.45")])
            + ".dot{animation:dotBounce .9s ease-in-out infinite}")

    for i, (side, lines, bw, bh, ry) in enumerate(rows):
        bx = 70 if side == "q" else 1210 - bw
        fill = "#141416" if side == "q" else ORANGE
        stroke = BORDER if side == "q" else "none"
        txt_color = TEXT if side == "q" else DARK
        tail = (
            f'<path d="M{bx+18:.1f},{ry+bh-6:.1f} l-11,7 l11,6 z" fill="{fill}"/>'
            if side == "q" else
            f'<path d="M{bx+bw-18:.1f},{ry+bh-6:.1f} l11,7 l-11,6 z" fill="{fill}"/>'
        )
        tx = bx + 17
        inner = "".join(
            card.text(tx, ry + 22 + j * 20, line, bubble_font, 500, txt_color) for j, line in enumerate(lines)
        )
        card.add(
            f'<g class="{A}" style="animation:msg{i} 9s linear both">{tail}'
            f'<rect x="{bx:.1f}" y="{ry:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="14" fill="{fill}" stroke="{stroke}"/>'
            + inner + "</g>"
        )
        typ_x = 70 if side == "q" else 1210 - 56
        typ_fill = "#141416" if side == "q" else "#B31217"
        dots = "".join(
            f'<circle cx="{typ_x+17+k*13}" cy="{ry+18}" r="3.4" fill="{MUTED if side == "q" else DARK}" '
            f'class="{A} dot" style="animation-delay:{k*0.13:.2f}s"/>' for k in range(3)
        )
        card.add(
            f'<g class="{A}" opacity="0" style="animation:typ{i} 9s linear both">'
            f'<rect x="{typ_x}" y="{ry}" width="56" height="38" rx="14" fill="{typ_fill}" stroke="{stroke}"/>'
            + dots + "</g>"
        )
    return card.render(defs, css)


def card_stack(d):
    card = Card(1280, 660, "Tech stack on three spinning three dimensional rings")
    defs = (
        '<radialGradient id="glassG" cx="34%" cy="24%" r="80%">'
        '<stop offset="0" stop-color="#FFFFFF" stop-opacity=".16"/>'
        '<stop offset=".55" stop-color="#FFFFFF" stop-opacity=".02"/>'
        '<stop offset="1" stop-color="#000000" stop-opacity=".26"/></radialGradient>'
    )
    rings = [
        (760, 170, 430, 58, 34, 1, ORANGE, "01 \u00b7 FRONTEND", "twelve tools, one interface",
         ["python", "javascript", "typescript", "react", "nextjs", "nodejs", "express", "html5", "css3", "tailwind", "svelte", "vite"]),
        (760, 360, 372, 50, 28, -1, BUTTER, "02 \u00b7 BACKEND & DATA", "bytes, queues and schemas",
         ["mongodb", "postgresql", "mysql", "redis", "prisma", "graphql", "docker", "kubernetes", "git", "github", "linux", "bash"]),
        (760, 550, 314, 42, 23, 1, SAGE, "03 \u00b7 INFRA & LANGUAGES", "ship it, then harden it",
         ["django", "flask", "fastapi", "c", "cplusplus", "go", "rust", "aws", "firebase", "nginx", "cloudflare", "vercel"]),
    ]

    def ball(key, accent):
        tint = mix(accent, TEXT, 0.3)
        return (
            f'<circle r="32" fill="{accent}" opacity=".055"/>'
            f'<circle r="27" fill="#141416" stroke="{accent}" stroke-opacity=".55" stroke-width="1.2"/>'
            '<circle r="27" fill="url(#glassG)"/>'
            '<circle r="20.5" fill="none" stroke="#FFFFFF" stroke-opacity=".05"/>'
            + logo(key, 0, 0, 20, tint)
        )

    card_shell(card, "// 03  TECH STACK", "The stack I reach for", "36 tools in three orbits", accent=ORANGE, y=30)
    rest = []
    for ridx, (cx, cy, rx, ry, dur, direction, accent, title, subtitle, tools) in enumerate(rings):
        card.add(
            f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{accent}" '
            'stroke-width="1.1" opacity=".22" stroke-dasharray="2 8"/>'
        )
        card.add(f'<rect x="48" y="{cy-34}" width="2" height="52" rx="1" fill="{accent}" opacity=".85"/>')
        card.add(card.text(64, cy - 6, title, 12, 500, accent, mono=True, ls="2"))
        card.add(card.text(64, cy + 14, subtitle, 10, 500, mix(MUTED, BG, 0.12), mono=True))
        card.add(card.text(64, cy + 32, f"{len(tools)} tools", 8.5, 500, mix(MUTED, BG, 0.3), mono=True, ls="0.8"))
        animated = []
        for i, key in enumerate(tools):
            base = i * (360.0 / len(tools)) + ridx * 11
            tx, ty, sc, op = [], [], [], []
            for s in range(13):
                ang = math.radians(base + direction * (s / 12.0) * 360.0)
                x = cx + rx * math.cos(ang)
                y = cy + ry * math.sin(ang)
                depth = math.sin(ang)
                scale = 0.62 + 0.38 * (depth * 0.5 + 0.5)
                alpha = 0.32 + 0.68 * (depth * 0.5 + 0.5)
                tx.append(f"{x:.2f},{y:.2f}")
                sc.append(f"{scale:.4f}")
                op.append(f"{alpha:.4f}")
            x0, y0 = tx[0].split(",")
            base_scale, base_op = sc[0], op[0]
            content = ball(key, accent)
            if not STATIC:
                animated.append(
                    f'<g transform="translate({x0},{y0})">'
                    f'<animateTransform attributeName="transform" type="translate" values="{";".join(tx)}" '
                    f'dur="{dur}s" repeatCount="indefinite"/>'
                    f'<g transform="scale({base_scale})">'
                    f'<animateTransform attributeName="transform" type="scale" values="{";".join(sc)}" '
                    f'dur="{dur}s" repeatCount="indefinite"/>'
                    f'<g opacity="{base_op}"><animate attributeName="opacity" values="{";".join(op)}" '
                    f'dur="{dur}s" repeatCount="indefinite"/>' + content + "</g></g></g>"
                )
            rest.append(f'<g transform="translate({x0},{y0}) scale({base_scale})" opacity="{base_op}">{content}</g>')
        if not STATIC:
            card.add(f'<g class="smil">{"".join(animated)}</g>')
    card.add(f'<g class="rest">{"".join(rest)}</g>')
    return card.render(defs, "")


def card_stats(d):
    card = Card(630, 430, "GitHub stats as isometric three dimensional bars beside a red rank coin")
    defs = (
        '<linearGradient id="goldG" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#FF9A9A"/><stop offset=".35" stop-color="#FF2B2B"/>'
        '<stop offset=".72" stop-color="#B31217"/><stop offset="1" stop-color="#5A080B"/></linearGradient>'
        '<radialGradient id="goldR" cx="34%" cy="28%" r="76%">'
        '<stop offset="0" stop-color="#FFD9D9"/><stop offset=".45" stop-color="#FF2B2B"/>'
        '<stop offset=".82" stop-color="#B31217"/><stop offset="1" stop-color="#5A080B"/></radialGradient>'
    )
    css = (
        kf("grow", [(0, "transform:scaleY(.03);opacity:.2"), (68, "transform:scaleY(1.05);opacity:1"),
                    (100, "transform:scaleY(1);opacity:1")])
        + ".bar{transform-box:fill-box;transform-origin:50% 100%;animation:grow .9s cubic-bezier(.2,.9,.3,1.15) both}"
        + kf("coinFlip", [(0, "transform:scaleX(1)"), (42, "transform:scaleX(1)"),
                          (50, "transform:scaleX(.1)"), (58, "transform:scaleX(.1)"),
                          (66, "transform:scaleX(1)"), (100, "transform:scaleX(1)")])
        + ".coin{transform-box:fill-box;transform-origin:50% 50%;animation:coinFlip 6s ease-in-out infinite}"
    )
    card_shell(card, "// 04  GITHUB STATS", "Momentum, measured", None if d["sample"] else "last 12 months", accent=ORANGE, y=36)
    card.add(card.text(48, 96, "log-scaled, because small numbers deserve big bars", 10, 500, mix(MUTED, BG, 0.2), mono=True))
    metrics = [
        (d["commits"], "COMMITS", ORANGE),
        (d["prs"], "PRS", BUTTER),
        (d["issues"], "ISSUES", SAGE),
        (d["stars"], "STARS", BLUSH),
        (d["repos"], "REPOS", ORANGE),
        (d["followers"], "FLWRS", SAGE),
    ]
    values = [max(int(v), 0) for v, _, _ in metrics]
    maxv = max(values) or 1
    base_y = 372
    for i, (value, label, color) in enumerate(metrics):
        x = 62 + i * 62
        h = 34 + 190 * math.log(value + 1) / math.log(maxv + 1)
        top = base_y - h
        dx, dy, w = 10, 6, 34
        front = mix(color, BG, 0.12)
        right = mix(color, BG, 0.36)
        topc = mix(color, "#FFFFFF", 0.38)
        bar = (
            f'<g class="{A} bar" style="animation-delay:{i*0.08:.2f}s">'
            f'<polygon points="{x},{top:.1f} {x+w},{top:.1f} {x+w},{base_y} {x},{base_y}" fill="{front}"/>'
            f'<polygon points="{x+w},{top:.1f} {x+w+dx},{top-dy:.1f} {x+w+dx},{base_y-dy} {x+w},{base_y}" fill="{right}"/>'
            f'<polygon points="{x},{top:.1f} {x+w},{top:.1f} {x+w+dx},{top-dy:.1f} {x+dx},{top-dy:.1f}" fill="{topc}"/>'
            "</g>"
        )
        card.add(bar)
        card.add(card.text(x + w / 2 + dx / 2, top - dy - 8, value, 13.5, 700, TEXT, anchor="middle"))
        card.add(card.text(x + w / 2 + dx / 2, base_y + 22, label, 8.2, 500, MUTED, anchor="middle", mono=True, ls="0.8"))
    card.add(f'<line x1="52" y1="{base_y}" x2="430" y2="{base_y}" stroke="{BORDER}" stroke-width="1"/>')
    card.add(f'<line x1="52" y1="{base_y}" x2="52" y2="150" stroke="{BORDER}" stroke-width="1" opacity=".5"/>')
    card.add(f'<circle cx="520" cy="214" r="76" fill="{ORANGE}" opacity=".08"/>')
    card.add(
        f'<g class="{A} coin"><circle cx="520" cy="214" r="62" fill="url(#goldR)" stroke="#5A080B" stroke-width="2"/>'
        '<circle cx="520" cy="214" r="53" fill="none" stroke="#FF6B6B" stroke-width="1.4" opacity=".7"/>'
        '<circle cx="520" cy="214" r="47" fill="none" stroke="#FFFFFF" stroke-width="1" opacity=".55"/>'
        '<ellipse cx="500" cy="188" rx="18" ry="9" fill="#FFFFFF" opacity=".38" transform="rotate(-28 500 188)"/>'
        + card.text(520, 235, d["rank"], 58, 800, TEXT, anchor="middle")
        + card.text(520, 258, "GITHUB RANK", 7.5, 500, TEXT, anchor="middle", mono=True, ls="1.2")
        + "</g>"
    )
    card.add(card.text(520, 304, f"score {int(d['score'])}", 10, 500, mix(MUTED, BG, 0.15), anchor="middle", mono=True))
    card.add(card.text(520, 324, "S \u00b7 A+ \u00b7 A \u00b7 A- \u00b7 B+ \u00b7 B", 8.5, 500, MUTED, anchor="middle", mono=True))
    if d["sample"]:
        sample_pill(card, 498, 30)
    return card.render(defs, css)


def card_languages(d):
    card = Card(630, 430, "Most used languages as a tilted three dimensional donut")
    defs = ""
    css = (
        kf("sliceIn", [(0, "opacity:0;transform:translateY(-54px) scale(.94)"), (62, "opacity:1;transform:translateY(4px) scale(1.01)"),
                       (100, "opacity:1;transform:translateY(0) scale(1)")])
        + ".slice{animation:sliceIn .8s cubic-bezier(.2,1.15,.3,1) both}"
        + kf("lift", [(0, "transform:translateY(0) scale(1)"), (50, "transform:translateY(-6px) scale(1.025)"),
                      (100, "transform:translateY(0) scale(1)")])
        + ".lift{animation:lift 3s ease-in-out infinite}"
    )
    card_shell(card, "// 05  MOST USED LANGUAGES", "By the bytes", None if d["sample"] else "this year", accent=SAGE, y=36)
    palette = [ORANGE, SAGE, BUTTER, BLUSH, mix(ORANGE, SAGE, 0.5), mix(SAGE, BUTTER, 0.5)]
    langs = d["languages"][:6]
    total = sum(x["pct"] for x in langs) or 1
    cx, cy, R, r = 226, 232, 112, 62
    gap = 2.2
    angle = -90.0

    def sector(a0, a1, rr, ro, dxoff=0.0, dyoff=0.0):
        large = 1 if (a1 - a0) > 180 else 0
        x0, y0 = ro * math.cos(math.radians(a0)), ro * math.sin(math.radians(a0))
        x1, y1 = ro * math.cos(math.radians(a1)), ro * math.sin(math.radians(a1))
        x2, y2 = rr * math.cos(math.radians(a1)), rr * math.sin(math.radians(a1))
        x3, y3 = rr * math.cos(math.radians(a0)), rr * math.sin(math.radians(a0))
        return (f"M{x0+dxoff:.2f},{y0+dyoff:.2f} A{ro},{ro} 0 {large} 1 {x1+dxoff:.2f},{y1+dyoff:.2f} "
                f"L{x2+dxoff:.2f},{y2+dyoff:.2f} A{rr},{rr} 0 {large} 0 {x3+dxoff:.2f},{y3+dyoff:.2f} Z")

    walls, tops = [], []
    for i, lang in enumerate(langs):
        span = max(lang["pct"] / total * 360.0 - gap, 1.0)
        a0, a1 = angle + gap / 2, angle + gap / 2 + span
        angle += lang["pct"] / total * 360.0
        color = palette[i % len(palette)]
        wall_color = mix(color, BG, 0.55)
        walls.append(
            f'<g class="{A} slice" style="animation-delay:{i*0.08:.2f}s">'
            f'<path d="{sector(a0, a1, r, R, 0, 13)}" fill="{wall_color}"/></g>'
        )
        top_path = f'<path d="{sector(a0, a1, r, R)}" fill="{color}" stroke="{mix(color, BG, 0.25)}" stroke-width="1"/>'
        if i == 0:
            top_path = f'<g class="{A} lift" style="animation-delay:.2s">{top_path}</g>'
        tops.append(
            f'<g class="{A} slice" style="animation-delay:{i*0.08:.2f}s">{top_path}</g>'
        )
    card.add(f'<g transform="translate({cx},{cy}) rotate(-16) scale(1,.72)">')
    card.add("".join(walls))
    card.add("".join(tops))
    card.add("</g>")
    card.add(card.text(cx, cy - 6, "TOP", 8.5, 500, MUTED, anchor="middle", mono=True, ls="1.2"))
    top_name = langs[0]["name"] if langs else "n/a"
    card.add(card.text(cx, cy + 13, top_name, 15, 700, TEXT, anchor="middle"))
    card.add(card.text(cx, cy + 30, f'{langs[0]["pct"] if langs else 0:.0f}%', 11, 500, ORANGE, anchor="middle", mono=True))
    legend_x = 386
    for i, lang in enumerate(langs):
        y = 120 + i * 40
        color = palette[i % len(palette)]
        card.add(f'<circle cx="{legend_x}" cy="{y-4}" r="5" fill="{color}"/>')
        card.add(card.text(legend_x + 14, y, lang["name"], 13, 500, TEXT))
        card.add(card.text(596, y, f'{lang["pct"]:.1f}%', 11, 500, MUTED, anchor="end", mono=True))
        card.add(f'<rect x="{legend_x}" y="{y+7}" width="210" height="3.5" rx="1.75" fill="#242428"/>')
        card.add(f'<rect x="{legend_x}" y="{y+7}" width="{210*lang["pct"]/100:.1f}" height="3.5" rx="1.75" fill="{color}"/>')
    if d["sample"]:
        sample_pill(card, 486, 30)
    card.add(card.text(48, 404, "share of code across public repos - updated daily", 9, 500, mix(MUTED, BG, 0.2), mono=True))
    return card.render(defs, css)


def card_streak(d):
    card = Card(1280, 320, "Contribution streak card with animated flame and progress ring")
    stats = d["stats"]
    defs = (
        '<linearGradient id="flameG" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{BUTTER}"/><stop offset=".55" stop-color="{ORANGE}"/>'
        '<stop offset="1" stop-color="#C4141A"/></linearGradient>'
    )
    radius = 54
    circ = 2 * math.pi * radius
    progress = clamp(stats["current"] / max(stats["longest"], 1), 0, 1)
    target = circ * (1 - progress)
    css = (
        kf("flameFlicker", [(0, "transform:scale(1,1) rotate(-2deg)"), (35, "transform:scale(1.06,.95) rotate(2deg)"),
                             (70, "transform:scale(.96,1.05) rotate(-1deg)"), (100, "transform:scale(1,1) rotate(-2deg)")])
        + ".flame{transform-box:fill-box;transform-origin:50% 100%;animation:flameFlicker 1.4s ease-in-out infinite}"
        + kf("ringFill", [(0, f"stroke-dashoffset:{circ:.2f}"), (100, f"stroke-dashoffset:{target:.2f}")])
        + ".ringfill{animation:ringFill 1.6s cubic-bezier(.2,.8,.2,1) both}"
    )
    card_shell(card, "// 06  STREAK", "Consistency compounds", None if d["sample"] else "the habit behind the numbers", accent=BUTTER, y=36)
    card.add(f'<line x1="440" y1="112" x2="440" y2="286" stroke="{BORDER}"/>')
    card.add(f'<line x1="840" y1="112" x2="840" y2="286" stroke="{BORDER}"/>')
    card.add(card.text(240, 196, f'{stats["total"]:,}', 62, 800, TEXT, anchor="middle"))
    card.add(card.text(240, 228, "TOTAL CONTRIBUTIONS", 10, 500, MUTED, anchor="middle", mono=True, ls="1.4"))
    card.add(card.text(240, 258, f'since {d["created"].strftime("%b %Y")}', 12, 500, MUTED, anchor="middle", mono=True))
    card.add(card.text(240, 278, "every square counts", 10, 500, mix(MUTED, BG, 0.2), anchor="middle", mono=True))

    card.add(f'<circle cx="680" cy="190" r="{radius}" fill="none" stroke="#242428" stroke-width="7"/>')
    card.add(
        f'<circle class="{A} ringfill" cx="680" cy="190" r="{radius}" fill="none" stroke="{ORANGE}" stroke-width="7" '
        f'stroke-linecap="round" stroke-dasharray="{circ:.2f}" stroke-dashoffset="{target:.2f}" '
        f'transform="rotate(-90 680 190)"/>'
    )
    card.add(card.text(680, 200, str(stats["current"]), 40, 800, ORANGE, anchor="middle"))
    card.add(card.text(680, 219, "DAYS", 8, 500, MUTED, anchor="middle", mono=True, ls="1.2"))
    card.add(card.text(680, 228, "CURRENT STREAK", 10, 500, TEXT, anchor="middle", mono=True, ls="1.2"))
    card.add(card.text(680, 258, f'{fmt_date(stats["current_start"])} - {fmt_date(stats["current_end"])}', 11, 500, MUTED, anchor="middle", mono=True))
    card.add(card.text(680, 278, "keep the fire alive", 10, 500, mix(MUTED, BG, 0.2), anchor="middle", mono=True))
    card.add(
        f'<g transform="translate(648,198) scale(.62)"><g class="{A} flame">'
        f'<path d="M0 20C-16 6-10-10 0-28 12-12 20 2 10 16 8 20 2 24 0 20Z" fill="url(#flameG)"/>'
        '<path d="M0 14C-7 6-4-2 0-10 5-2 9 4 5 11 3 15 1 16 0 14Z" fill="#FFFFFF" opacity=".9"/>'
        '<circle cx="3" cy="-30" r="2.2" fill="#FFFFFF" opacity=".8"/>'
        "</g></g>"
    )

    longest_range = (
        f'{fmt_date(stats["longest_start"])} - {fmt_date(stats["longest_end"])}'
        if stats["longest_start"] and stats["longest_end"] else "no streak yet"
    )
    card.add(card.text(1040, 196, str(stats["longest"]), 62, 800, BUTTER, anchor="middle"))
    card.add(card.text(1040, 228, "LONGEST STREAK", 10, 500, MUTED, anchor="middle", mono=True, ls="1.4"))
    card.add(card.text(1040, 258, longest_range, 12, 500, MUTED, anchor="middle", mono=True))
    card.add(card.text(1040, 278, "personal best", 10, 500, mix(MUTED, BG, 0.2), anchor="middle", mono=True))
    if d["sample"]:
        sample_pill(card, 1148, 26)
    return card.render(defs, css)


def card_tetris(d):
    card = Card(1280, 390, "Contribution Tetris built from the real fifty three by seven contribution grid")
    weeks = d["weeks"]
    stats = d["stats"]
    grid_x, grid_y, cell, gap = 74, 150, 17.0, 4.2
    step = cell + gap
    grid_w = 53 * step - gap
    grid_h = 7 * step - gap
    defs = ""
    css = (
        kf("todayPulse", [(0, "transform:scale(1)"), (50, "transform:scale(1.2)"),
                            (100, "transform:scale(1)")])
        + kf("todayShow", [(0, "opacity:0"), (40, "opacity:0"), (41, "opacity:1"),
                           (88, "opacity:1"), (90, "opacity:0"), (100, "opacity:0")])
        + kf("markerShow", [(0, "opacity:0"), (4, "opacity:0"), (5, "opacity:1"),
                            (88, "opacity:1"), (91, "opacity:0"), (100, "opacity:0")])
        + ".pulse{transform-box:fill-box;transform-origin:50% 50%;animation:todayPulse 2.2s ease-in-out infinite}"
        + ".pulseShow{animation:todayShow 16s linear infinite both}"
        + ".markerShow{animation:markerShow 16s linear infinite both}"
    )
    for col in range(53):
        p0 = round(col * 0.75, 3)
        frames = [(0, "opacity:0;transform:translateY(-72px)"),
                  (p0, "opacity:0;transform:translateY(-72px)"),
                  (round(p0 + 2.2, 3), "opacity:1;transform:translateY(0)"),
                  (round(p0 + 3.6, 3), "opacity:1;transform:translateY(-6px)"),
                  (round(p0 + 5.0, 3), "opacity:1;transform:translateY(0)"),
                  (88, "opacity:1;transform:translateY(0) scale(1)"),
                  (93, "opacity:0;transform:translateY(0) scale(1.22)"),
                  (100, "opacity:0;transform:translateY(0) scale(1)")]
        css += kf(f"td{col}", frames)
    card_shell(card, "// 07  CONTRIBUTION TETRIS", "The year, one block at a time",
               None if d["sample"] else f"{stats['total']:,} contributions \u00b7 {len(stats['days'])} days", accent=ORANGE, y=34)
    card.add(card.text(48, 86, "gantry crane drops each week, then the whole year clears", 10, 500, mix(MUTED, BG, 0.2), mono=True))
    months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    last_month = None
    last_x = -99
    for col, week in enumerate(weeks):
        day = week[1] if len(week) > 1 else week[0]
        if not day.get("date"):
            continue
        m = parse_date(day["date"]).month - 1
        x = grid_x + col * step
        if m != last_month and x - last_x > 34:
            card.add(card.text(x, grid_y - 10, months[m], 9, 500, MUTED, mono=True, ls="1"))
            last_month = m
            last_x = x
    for row, label in [(1, "MON"), (3, "WED"), (5, "FRI")]:
        card.add(card.text(grid_x - 12, grid_y + row * step + cell * 0.78, label, 8.5, 500, MUTED, anchor="end", mono=True))
    for col, week in enumerate(weeks):
        cells = []
        for row in range(7):
            day = week[row] if row < len(week) else {"date": "", "count": 0}
            count = int(day.get("count", 0))
            level = heat_level(count, stats["thresholds"])
            x = grid_x + col * step
            y = grid_y + row * step
            rect = (
                f'<rect x="{x:.2f}" y="{y:.2f}" width="{cell}" height="{cell}" rx="2.8" fill="{HEAT[level]}" '
                f'stroke="{mix(HEAT[level], "#000000", 0.22)}" stroke-width=".7"/>'
            )
            if level >= 4:
                rect += f'<rect x="{x+1.4:.2f}" y="{y+1.4:.2f}" width="{cell-2.8}" height="{cell-2.8}" rx="2" fill="{mix(HEAT[level], "#FFFFFF", 0.18)}" opacity=".35"/>'
            cells.append(rect)
        card.add(f'<g class="{A} cell" style="animation:td{col} 16s linear infinite both">{"".join(cells)}</g>')
    crane_x = grid_x + 52 * step + cell / 2 if STATIC else grid_x + cell / 2
    card.add(
        f'<g transform="translate({crane_x:.2f},104)"><g class="{A}" style="animation:craneMove 16s linear infinite">'
        '<g><rect x="-23" y="-11" width="46" height="22" rx="6" fill="#FFFFFF" stroke="#5A080B" stroke-width="1.4"/>'
        '<circle cx="-13" cy="12" r="3.2" fill="#141416" stroke="#FFFFFF" stroke-width="1"/>'
        '<circle cx="13" cy="12" r="3.2" fill="#141416" stroke="#FFFFFF" stroke-width="1"/>'
        '<rect x="-6" y="-5" width="12" height="5" rx="1.5" fill="#5A080B" opacity=".6"/>'
        '<path d="M0 11v20" stroke="#FFFFFF" stroke-width="2"/>'
        '<path d="M-8 32l8 7 8-7" fill="none" stroke="#FFFFFF" stroke-width="2" stroke-linecap="round"/>'
        f'<rect x="-7" y="39" width="14" height="12" rx="2" fill="{ORANGE}" stroke="#5A080B" stroke-width="1"/>'
        "</g></g></g>"
    )
    crane_frames = []
    for col in range(53):
        crane_frames.append((round(col * 0.75, 3), f"transform:translateX({col * step:.2f}px)"))
    crane_frames.append((96, f"transform:translateX({52 * step:.2f}px)"))
    crane_frames.append((100, "transform:translateX(0px)"))
    crane_frames = sorted({p: d for p, d in crane_frames}.items())
    css += kf("craneMove", crane_frames)
    busiest = stats["busiest"]
    b_col = b_row = None
    for col, week in enumerate(weeks):
        for row, day in enumerate(week):
            if day.get("date") == busiest.get("date"):
                b_col, b_row = col, row
    if b_col is not None:
        bx = grid_x + b_col * step + cell / 2
        by = grid_y + b_row * step + cell / 2
        label = f'{fmt_date(busiest["date"])} \u00b7 {busiest["count"]} contributions'
        lw = card.width(label, 10, mono=True) + 24
        tx = clamp(bx - lw / 2, 30, 1280 - lw - 30)
        ty = by - 40 if b_row >= 2 else by + 30
        card.add(
            f'<g class="{A} markerShow">'
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{cell*0.62:.1f}" fill="none" stroke="{BUTTER}" stroke-width="1.5" opacity=".9"/>'
            f'<g><rect x="{tx:.1f}" y="{ty:.1f}" width="{lw:.1f}" height="22" rx="11" fill="#141416" stroke="{BUTTER}" stroke-width=".8"/>'
            f'<circle cx="{tx+11:.1f}" cy="{ty+11:.1f}" r="3" fill="{BUTTER}"/>'
            + card.text(tx + 19, ty + 14.5, label, 10, 500, TEXT, mono=True)
            + f'<path d="M{bx-5:.1f},{ty+22 if b_row>=2 else ty:.1f} l5,5 l5,-5 z" fill="{BUTTER}"/></g></g>'
        )
    today_cell = None
    for col, week in enumerate(weeks):
        for row, day in enumerate(week):
            if day.get("date") == stats["today"].isoformat():
                today_cell = (col, row)
    if today_cell:
        col, row = today_cell
        x = grid_x + col * step
        y = grid_y + row * step
        card.add(f'<g class="{A} pulseShow"><rect class="{A} pulse" x="{x-2:.2f}" y="{y-2:.2f}" width="{cell+4}" height="{cell+4}" rx="4" fill="none" stroke="{BUTTER}" stroke-width="1.6"/></g>')
    lx = 1000
    card.add(card.text(lx, 362, "LESS", 9, 500, MUTED, mono=True, ls="1"))
    for i, color in enumerate(HEAT):
        card.add(f'<rect x="{lx+42+i*17}" y="352" width="12" height="12" rx="2.2" fill="{color}" stroke="{BORDER}" stroke-width=".6"/>')
    card.add(card.text(lx + 42 + 6 * 17 + 4, 362, "MORE", 9, 500, MUTED, mono=True, ls="1"))
    card.add(card.text(48, 362, "53 weeks \u00b7 7 days \u00b7 one clean loop", 9.5, 500, mix(MUTED, BG, 0.2), mono=True))
    if d["sample"]:
        sample_pill(card, 1148, 26)
    return card.render(defs, css)


def card_activity(d):
    card = Card(1280, 350, "Contribution activity for the last sixty days as a three dimensional ribbon")
    days = d["stats"]["days"][-60:]
    while len(days) < 60:
        days.insert(0, {"date": "", "count": 0})
    defs = (
        '<linearGradient id="frontG" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{ORANGE}"/><stop offset=".55" stop-color="#C4141A"/>'
        '<stop offset="1" stop-color="#4A0709"/></linearGradient>'
    )
    css = (
        kf("rise", [(0, "transform:scaleY(.02)"), (72, "transform:scaleY(1.04)"), (100, "transform:scaleY(1)")])
        + ".rise{transform-box:view-box;transform-origin:640px 282px;animation:rise 1.5s cubic-bezier(.2,.9,.3,1.1) both}"
    )
    card_shell(card, "// 08  CONTRIBUTION ACTIVITY", "The last sixty days", None if d["sample"] else "a ridge of shipped work", accent=ORANGE, y=34)
    x0, x1 = 80.0, 1200.0
    floor = 282.0
    n = 60
    step = (x1 - x0) / (n - 1)
    counts = [int(day.get("count", 0)) for day in days]
    maxc = max(counts) or 1
    tops = []
    for i, count in enumerate(counts):
        h = 10 + 126 * (math.log(count + 1) / math.log(maxc + 1))
        tops.append((x0 + i * step, floor - h))
    card.add(f'<polygon points="60,{floor} 1228,{floor} 1240,{floor+14} 72,{floor+14}" fill="#121214" stroke="{BORDER}"/>')
    for gx in range(70, 1240, 58):
        card.add(f'<line x1="{gx}" y1="{floor+2}" x2="{gx+12}" y2="{floor+14}" stroke="{BORDER}" stroke-width=".8" opacity=".8"/>')
    card.add(f'<line x1="64" y1="{floor+7}" x2="1234" y2="{floor+7}" stroke="{BORDER}" stroke-width=".8" opacity=".7"/>')
    card.add(f'<g class="{A} rise">')
    for i in range(n - 1):
        ax, ay = tops[i]
        bx, by = tops[i + 1]
        card.add(f'<polygon points="{ax:.2f},{ay:.2f} {bx:.2f},{by:.2f} {bx:.2f},{floor} {ax:.2f},{floor}" fill="url(#frontG)"/>')
    for i in range(n - 1):
        ax, ay = tops[i]
        bx, by = tops[i + 1]
        t = clamp((floor - ay) / 136.0, 0, 1)
        roof = mix(BUTTER, ORANGE, t)
        card.add(
            f'<polygon points="{ax:.2f},{ay:.2f} {bx:.2f},{by:.2f} {bx+10:.2f},{by-6:.2f} {ax+10:.2f},{ay-6:.2f}" '
            f'fill="{roof}" stroke="{mix(roof, BG, 0.3)}" stroke-width=".7" opacity=".96"/>'
        )
    card.add("</g>")
    peak_i = max(range(n), key=lambda i: counts[i])
    px, py = tops[peak_i]
    ridge = "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in tops)
    marker_path = "M" + " L".join(f"{x:.2f},{y-8:.2f}" for x, y in tops)
    if not STATIC:
        card.add(
            f'<g class="smil"><g><animateMotion path="{marker_path}" dur="11s" repeatCount="indefinite"/>'
            f'<circle r="11" fill="{ORANGE}" opacity=".2"/>'
            f'<circle r="5" fill="{BUTTER}" stroke="{ORANGE}" stroke-width="1.5"/></g></g>'
        )
    card.add(f'<g class="rest"><circle cx="{px:.2f}" cy="{py-8:.2f}" r="11" fill="{ORANGE}" opacity=".2"/>'
             f'<circle cx="{px:.2f}" cy="{py-8:.2f}" r="5" fill="{BUTTER}" stroke="{ORANGE}" stroke-width="1.5"/></g>')
    label = f'PEAK \u00b7 {counts[peak_i]} on {fmt_date(days[peak_i].get("date", ""))}'
    lw = card.width(label, 9.5, mono=True) + 22
    tx = clamp(px - lw / 2, 30, 1280 - lw - 30)
    ty = max(py - 42, 112)
    card.add(f'<line x1="{px:.2f}" y1="{ty+22:.2f}" x2="{px:.2f}" y2="{py-7:.2f}" stroke="{BUTTER}" stroke-width="1" opacity=".7"/>')
    card.add(
        f'<g><rect x="{tx:.2f}" y="{ty:.2f}" width="{lw:.2f}" height="22" rx="11" fill="#141416" stroke="{BUTTER}" stroke-width=".8"/>'
        f'<circle cx="{tx+11:.2f}" cy="{ty+11:.2f}" r="3" fill="{BUTTER}"/>'
        + card.text(tx + 19, ty + 14.5, label, 9.5, 500, TEXT, mono=True) + "</g>"
    )
    card.add(card.text(x0, 318, "60 days ago", 9, 500, MUTED, mono=True))
    card.add(card.text(x1, 318, "today", 9, 500, MUTED, anchor="end", mono=True))
    card.add(card.text(640, 318, f'{sum(counts):,} contributions in window', 9, 500, mix(MUTED, BG, 0.2), anchor="middle", mono=True))
    if d["sample"]:
        sample_pill(card, 1148, 26)
    return card.render(defs, css)


def card_trophies(d):
    card = Card(1280, 430, "Seven auto ranked three dimensional trophies in red, white and graphite")
    defs = (
        '<linearGradient id="goldM" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#5A080B"/><stop offset=".22" stop-color="#FF2B2B"/>'
        '<stop offset=".42" stop-color="#FF9A9A"/><stop offset=".62" stop-color="#B31217"/>'
        '<stop offset=".82" stop-color="#FF6B6B"/><stop offset="1" stop-color="#5A080B"/></linearGradient>'
        '<linearGradient id="silverM" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#4E4E53"/><stop offset=".22" stop-color="#D9D9DE"/>'
        '<stop offset=".42" stop-color="#FFFFFF"/><stop offset=".62" stop-color="#9A9A9F"/>'
        '<stop offset=".82" stop-color="#F0F0F3"/><stop offset="1" stop-color="#4E4E53"/></linearGradient>'
        '<linearGradient id="bronzeM" x1="0" y1="0" x2="1" y2="0">'
        '<stop offset="0" stop-color="#3A3A3E"/><stop offset=".22" stop-color="#8A8A90"/>'
        '<stop offset=".42" stop-color="#C9C9CE"/><stop offset=".62" stop-color="#6E6E74"/>'
        '<stop offset=".82" stop-color="#A8A8AE"/><stop offset="1" stop-color="#3A3A3E"/></linearGradient>'
        '<linearGradient id="spotG" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{BUTTER}" stop-opacity=".14"/>'
        f'<stop offset="1" stop-color="{BUTTER}" stop-opacity="0"/></linearGradient>'
        '<clipPath id="cupclip"><path d="M-38-62 L38-62 C38-18 22 4 0 10 C-22 4 -38-18 -38-62 Z"/></clipPath>'
    )
    css = (
        kf("floaty", [(0, "transform:translateY(0)"), (50, "transform:translateY(-5px)"), (100, "transform:translateY(0)")])
        + ".tfloat{animation:floaty 4s ease-in-out infinite}"
        + kf("turn", [(0, "transform:translateX(-70px)"), (100, "transform:translateX(92px)")])
        + ".turn{animation:turn 6s linear infinite}"
        + kf("trophyIn", [(0, "opacity:0;transform:translateY(16px) scale(.86)"), (100, "opacity:1;transform:translateY(0) scale(1)")])
        + ".tin{animation:trophyIn .8s cubic-bezier(.2,.9,.3,1.1) both}"
    )
    card_shell(card, "// 09  TROPHY CABINET", "Proof of work", None if d["sample"] else "auto-ranked by output", accent=BUTTER, y=34)
    metrics = [
        ("COMMITS", d["commits"], 500, 150, "commits"),
        ("STARS", d["stars"], 150, 40, "stars"),
        ("PULL REQUESTS", d["prs"], 120, 35, "prs"),
        ("REPOSITORIES", d["repos"], 35, 12, "repos"),
        ("FOLLOWERS", d["followers"], 120, 40, "followers"),
        ("ISSUES", d["issues"], 60, 18, "issues"),
        ("YEARS", d["age_years"], 4, 2, "years"),
    ]
    palette = {"gold": ORANGE, "silver": "#D9D9DE", "bronze": "#8A8A90"}
    cols = 7
    left = 48
    gap = 12
    width = (1280 - left * 2 - gap * (cols - 1)) / cols
    order = sorted(range(len(metrics)), key=lambda k: float(metrics[k][1]), reverse=True)
    tier_of = {idx: ("gold" if rank < 2 else "silver" if rank < 4 else "bronze") for rank, idx in enumerate(order)}
    for i, (label, value, gold, silver, key) in enumerate(metrics):
        cx = left + width / 2 + i * (width + gap)
        tier = tier_of[i]
        metal = f"url(#{tier}M)"
        accent = palette[tier]
        ratio = clamp(float(value) / gold, 0, 1)
        card.add(f'<polygon points="{cx-52:.1f},96 {cx+52:.1f},96 {cx+40:.1f},300 {cx-40:.1f},300" fill="url(#spotG)"/>')
        card.add(f'<ellipse cx="{cx:.1f}" cy="300" rx="50" ry="12" fill="{accent}" opacity=".10"/>')
        card.add(
            f'<g transform="translate({cx:.1f},294)">'
            '<polygon points="-52,0 0,-24 52,0 0,24" fill="#1A1A1C" stroke="#3A3A3E" stroke-width="1"/>'
            '<polygon points="-52,0 0,24 0,52 -52,28" fill="#121214" stroke="#2A2A2E"/>'
            '<polygon points="52,0 0,24 0,52 52,28" fill="#161618" stroke="#2A2A2E"/>'
            + card.text(0, 30, f"{i+1:02d}", 10, 700, "#77777D", anchor="middle", mono=True)
            + "</g>"
        )
        card.add(
            f'<g transform="translate({cx:.1f},240)"><g class="{A} tfloat" style="animation-delay:{i*0.22:.2f}s">'
            '<g class="' + A + ' tin" style="animation-delay:' + f'{i*0.07:.2f}s">'
            f'<path d="M-38-62 L38-62 C38-18 22 4 0 10 C-22 4 -38-18 -38-62 Z" fill="{metal}" stroke="#303034" stroke-width="1"/>'
            f'<path d="M-38-52 C-63-52 -63-16 -33-12" fill="none" stroke="{metal}" stroke-width="6" stroke-linecap="round"/>'
            f'<path d="M38-52 C63-52 63-16 33-12" fill="none" stroke="{metal}" stroke-width="6" stroke-linecap="round"/>'
            f'<rect x="-44" y="-68" width="88" height="9" rx="4.5" fill="{metal}" stroke="#303034" stroke-width=".8"/>'
            '<g clip-path="url(#cupclip)"><rect class="' + A + '" x="-70" y="-72" width="26" height="90" fill="#FFFFFF" opacity=".35" style="animation:turn 6s linear infinite"/></g>'
            f'<rect x="-6" y="9" width="12" height="28" rx="3" fill="{metal}" stroke="#303034" stroke-width=".8"/>'
            f'<path d="M-24 36 L24 36 L31 50 L-31 50 Z" fill="{metal}" stroke="#303034" stroke-width=".9"/>'
            f'<rect x="-33" y="50" width="66" height="7" rx="2" fill="{metal}" stroke="#303034" stroke-width=".8"/>'
            + card.text(0, -26, tier[0].upper(), 27, 800, "#160203" if tier == "gold" else "#151517" if tier == "silver" else "#F7F7F7", anchor="middle")
            + "</g></g></g>"
        )
        shown = f"{value:,.1f}y" if key == "years" else f"{int(value):,}"
        card.add(card.text(cx, 352, label, 8.5, 500, MUTED, anchor="middle", mono=True, ls="1"))
        card.add(card.text(cx, 380, shown, 21, 700, TEXT, anchor="middle"))
        card.add(f'<rect x="{cx-width*0.4:.1f}" y="392" width="{width*0.8:.1f}" height="5" rx="2.5" fill="#242428"/>')
        card.add(f'<rect x="{cx-width*0.4:.1f}" y="392" width="{width*0.8*ratio:.1f}" height="5" rx="2.5" fill="{accent}"/>')
        card.add(card.text(cx, 412, tier.upper(), 8, 500, accent, anchor="middle", mono=True, ls="1.4"))
    if d["sample"]:
        sample_pill(card, 1148, 26)
    return card.render(defs, css)


def card_achievements(d):
    card = Card(1280, 282, "GitHub achievements as animated hexagon badges with tier chips")
    css = (
        kf("spinIn", [(0, "opacity:0;transform:rotate(-150deg) scale(.2)"), (70, "opacity:1;transform:rotate(8deg) scale(1.06)"),
                      (100, "opacity:1;transform:rotate(0deg) scale(1)")])
        + ".badge{animation:spinIn .9s cubic-bezier(.2,.9,.3,1.15) both}"
        + kf("badgeFlip", [(0, "transform:scaleX(1)"), (78, "transform:scaleX(1)"), (84, "transform:scaleX(.08)"),
                           (92, "transform:scaleX(1)"), (100, "transform:scaleX(1)")])
        + ".bflip{animation:badgeFlip 7s ease-in-out infinite}"
    )
    card_shell(card, "// 10  GITHUB ACHIEVEMENTS", "Badges earned in public",
               None, accent=BLUSH, y=34)

    def glyph(kind, color):
        bg = BG
        if kind == "shark":
            return (f'<path d="M-20 8 C-8-8 8-14 20-20 15-2 4 10-12 14Z" fill="{color}"/>'
                    f'<path d="M-22 18 q10-5 21 0 t21 0" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round"/>')
        if kind == "bolt":
            return f'<path d="M2-23-13 2H-2L-6 23 15-6H3Z" fill="{color}"/>'
        if kind == "pair":
            return (f'<circle cx="-8" cy="-9" r="6" fill="none" stroke="{color}" stroke-width="2.2"/>'
                    f'<circle cx="8" cy="-6" r="6" fill="none" stroke="{color}" stroke-width="2.2"/>'
                    f'<path d="M-18 15c0-8 5-12 10-12s9 4 9 12M-2 14c0-6 4-10 9-10s10 4 10 10" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round"/>')
        if kind == "rocket":
            return (f'<path d="M0-23C9-14 11-2 6 9H-6C-11-2-9-14 0-23Z" fill="none" stroke="{color}" stroke-width="2.2"/>'
                    f'<circle cx="0" cy="-4" r="3" fill="{color}"/>'
                    f'<path d="M-6 7-15 18-4 14M6 7 15 18 4 14" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round"/>')
        if kind == "heart":
            return f'<path d="M0 18C-18 4-20-10-10-16-4-20 0-14 0-10 0-14 4-20 10-16 20-10 18 4 0 18Z" fill="{color}"/>'
        if kind == "snow":
            lines = []
            for a in range(0, 360, 60):
                r = math.radians(a)
                lines.append(f'<path d="M0 0 L{20*math.cos(r):.2f},{20*math.sin(r):.2f}" stroke="{color}" stroke-width="2.2" stroke-linecap="round"/>')
                for off in (-8, 8):
                    rr = math.radians(a + off)
                    bx, by = 13 * math.cos(r), 13 * math.sin(r)
                    lines.append(f'<path d="M{bx:.2f},{by:.2f} L{bx + 6*math.cos(rr):.2f},{by + 6*math.sin(rr):.2f}" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>')
            return "".join(lines)
        if kind == "brain":
            return (f'<path d="M-9-16c-8 0-12 6-10 12-5 4-3 12 5 12 2 6 10 8 14 3 6 3 12-1 12-7 6-2 6-10 0-12 1-7-6-11-11-8-2-5-9-5-10 0Z" fill="none" stroke="{color}" stroke-width="2.1"/>'
                    f'<path d="M-9-15c2 4 1 7-2 9M1-12c3 3 2 7-1 9M10-13c-3 3-3 7 0 10" fill="none" stroke="{color}" stroke-width="1.5" opacity=".8"/>')
        pts = []
        for i in range(10):
            a = math.radians(-90 + i * 36)
            rr = 20 if i % 2 == 0 else 8.5
            pts.append(f"{rr*math.cos(a):.2f},{rr*math.sin(a):.2f}")
        return f'<polygon points="{" ".join(pts)}" fill="{color}"/>'

    badges = d["achievements"][:8]
    n = max(len(badges), 1)
    gap = 16
    width = (1280 - 96 - gap * (n - 1)) / n
    accents = [ORANGE, BUTTER, SAGE, BLUSH, ORANGE, SAGE, BLUSH, BUTTER]
    for i, badge in enumerate(badges):
        cx = 48 + width / 2 + i * (width + gap)
        cy = 170
        accent = accents[i % len(accents)]
        tier = int(badge.get("tier", 1))
        hexo = hex_points(0, 0, 54)
        hexi = hex_points(0, 0, 44)
        card.add(
            f'<g transform="translate({cx:.1f},{cy})">'
            f'<g class="{A} badge" style="animation-delay:{i*0.09:.2f}s">'
            f'<g class="{A} bflip" style="animation-delay:{i*0.42:.2f}s">'
            f'<polygon points="{hexo}" fill="#121214" stroke="{accent}" stroke-width="2"/>'
            f'<polygon points="{hexi}" fill="none" stroke="{accent}" stroke-width="1" opacity=".35"/>'
            + glyph(badge.get("glyph", "star"), accent)
            + f'<g transform="translate(30,32)"><rect x="-15" y="-9" width="30" height="18" rx="9" fill="{accent}"/>'
            + card.text(0, 3.5, f"x{tier}", 9.5, 700, DARK, anchor="middle", mono=True) + "</g>"
            + "</g></g></g>"
        )
        lines = card.wrap(badge["name"], width - 16, 10.5, 500, max_lines=2)
        for j, line in enumerate(lines):
            card.add(card.text(cx, 246 + j * 13, line, 10.5, 500, TEXT, anchor="middle"))
    if d["achievements_sample"]:
        sample_pill(card, 1148, 26)
    return card.render("", css)


def card_cp(d):
    card = Card(1280, 330, "Competitive programming profiles as solid colour cards")
    defs = ""
    css = (
        kf("cpfloat", [(0, "transform:translateY(0)"), (50, "transform:translateY(-4px)"), (100, "transform:translateY(0)")])
        + ".cpfloat{animation:cpfloat 5s ease-in-out infinite}"
    )
    card_shell(card, "// 11  COMPETITIVE PROGRAMMING", "Sharpening the blade", "problem solving, on the clock", accent=ORANGE, y=34)
    for i, item in enumerate(CONFIG["cp"]):
        x = 48 + i * 300
        y = 108
        w, h = 284, 168
        color = item["color"]
        icon = item["key"]
        card.add(
            f'<g class="{A} cpfloat" style="animation-delay:{i*0.3:.1f}s">'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{color}"/>'
            f'<rect x="{x+1}" y="{y+1}" width="{w-2}" height="{h-2}" rx="15" fill="none" stroke="{DARK}" stroke-opacity=".14"/>'
            + logo(icon, x + w - 58, y + 92, 148, DARK, 0.10)
            + logo(icon, x + 26, y + 28, 22, DARK)
            + card.text(x + 44, y + 34, item["name"], 17, 700, DARK)
            + card.text(x + 20, y + 96, str(item["value"]), 38, 800, DARK)
            + card.text(x + 20, y + 116, item["unit"], 10, 500, DARK, mono=True, opacity=0.72, ls="0.6")
            + f'<rect x="{x+20}" y="{y+136}" width="{w-40}" height="7" rx="3.5" fill="{DARK}" opacity=".16"/>'
            + f'<rect x="{x+20}" y="{y+136}" width="{(w-40)*item["ratio"]:.1f}" height="7" rx="3.5" fill="{DARK}" opacity=".72"/>'
            + card.text(x + w - 20, y + 34, "OPEN", 8, 500, DARK, anchor="end", mono=True, opacity=0.6, ls="0.8")
            + "</g>"
        )
    card.add(card.text(640, 310, "platform counts are sample values \u00b7 edit CONFIG in profile/render.py", 8.5, 500, mix(MUTED, BG, 0.15), anchor="middle", mono=True))
    return card.render(defs, css)


def card_projects(d):
    card = Card(1280, 470, "Four pinned project cards with repo names descriptions and tech chips")
    defs = ""
    colors = [ORANGE, BLUSH, SAGE, BUTTER]
    coords = [(48, 112), (648, 112), (48, 292), (648, 292)]
    w, h = 584, 160
    css = ""
    card_shell(card, "// 12  SELECTED WORK", "Things I have shipped", "four repos, zero fluff", accent=SAGE, y=34)
    for i, project in enumerate(CONFIG["projects"][:4]):
        x, y = coords[i]
        color = colors[i]
        tech = project["tech"][:3]
        lang_w = card.width(project["lang"], 10.5, 500, mono=True)
        pill_w = 52 + lang_w
        chip_start = x + 20 + pill_w + 8
        desc_lines = card.wrap(project["desc"], w - 40, 12.5, 500, max_lines=2)
        chips = "".join(
            f'<g><rect x="{chip_start + t*32:.1f}" y="{y+h-38}" width="26" height="22" rx="7" fill="{DARK}" opacity=".12"/>'
            + logo(key, chip_start + t * 32 + 13, y + h - 27, 14, DARK) + "</g>"
            for t, key in enumerate(tech)
        )
        desc = "".join(
            card.text(x + 20, y + 62 + j * 20, line, 12.5, 500, DARK, opacity=0.78)
            for j, line in enumerate(desc_lines)
        )
        card.add(
            f'<a href="https://github.com/{CONFIG["login"]}/{project["name"]}">'
            f'<g><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{color}"/>'
            f'<rect x="{x+1}" y="{y+1}" width="{w-2}" height="{h-2}" rx="15" fill="none" stroke="{DARK}" stroke-opacity=".13"/>'
            + logo(tech[0], x + w - 66, y + 116, 132, DARK, 0.08)
            + card.text(x + 20, y + 34, project["name"], 20, 700, DARK)
            + f'<g><rect x="{x+w-92}" y="{y+18}" width="72" height="20" rx="10" fill="{DARK}" opacity=".13"/>'
            + card.text(x + w - 56, y + 32, "PUBLIC", 8.5, 500, DARK, anchor="middle", mono=True, ls="0.9") + "</g>"
            + desc
            + f'<g><rect x="{x+20}" y="{y+h-38}" width="{pill_w:.1f}" height="22" rx="11" fill="{DARK}" opacity=".12"/>'
            + logo(project["lang_icon"], x + 31, y + h - 27, 12, DARK)
            + card.text(x + 42, y + h - 23, project["lang"], 10.5, 500, DARK, mono=True) + "</g>"
            + chips
            + "</g></a>"
        )
    return card.render(defs, css)


def card_links(d):
    card = Card(1280, 170, "Seven social link buttons with real logos and glowing underlines")
    defs = (
        '<filter id="linkGlow" x="-50%" y="-50%" width="200%" height="200%">'
        '<feGaussianBlur stdDeviation="3"/></filter>'
    )
    card.add(card.text(48, 30, "// 13  FIND ME", 11, 500, ORANGE, mono=True, ls="2.4"))
    card.add(card.text(1232, 30, "seven ways in", 10, 500, MUTED, anchor="end", mono=True))
    width = 1280 * 0.134
    gap = (1280 - 40 - width * 7) / 6
    accents = [ORANGE, BLUSH, BUTTER, SAGE, ORANGE, BUTTER, BLUSH]
    y = 54
    for i, (label, icon, href) in enumerate(CONFIG["links"]):
        x = 20 + i * (width + gap)
        accent = accents[i % len(accents)]
        card.add(
            f'<a href="{E(href)}"><g>'
            f'<rect x="{x:.2f}" y="{y}" width="{width:.2f}" height="76" rx="14" fill="#141416" stroke="{BORDER}"/>'
            f'<rect x="{x+10:.2f}" y="{y+8}" width="{width-20:.2f}" height="1" fill="#FFFFFF" opacity=".05"/>'
            + logo(icon, x + 28, y + 38, 22, accent)
            + card.text(x + 46, y + 43, label, 12.5, 500, TEXT)
            + f'<line x1="{x+18:.2f}" y1="{y+62}" x2="{x+width-18:.2f}" y2="{y+62}" stroke="{accent}" stroke-width="2" opacity=".9" filter="url(#linkGlow)"/>'
            + f'<line x1="{x+18:.2f}" y1="{y+62}" x2="{x+width-18:.2f}" y2="{y+62}" stroke="{accent}" stroke-width="1.4"/>'
            + "</g></a>"
        )
    return card.render(defs, "")


def card_footer(d):
    card = Card(1280, 120, "Monospace footer typing thanks for stopping by")
    text = "Thanks for stopping by \u2014 let's build something that scales."
    size = 18
    tw = card.width(text, size, mono=True)
    sx = (1280 - tw) / 2
    defs = (
        f'<clipPath id="typeclip"><rect x="{sx:.2f}" y="40" width="{tw:.2f}" height="34">'
        f'<animate attributeName="width" values="0;0;{tw:.2f};{tw:.2f};{tw:.2f}" keyTimes="0;.08;.55;.92;1" '
        'dur="8s" repeatCount="indefinite"/></rect></clipPath>'
    )
    css = (
        kf("blink", [(0, "opacity:1"), (48, "opacity:1"), (50, "opacity:0"), (98, "opacity:0"), (100, "opacity:1")])
        + ".cursor{animation:blink 1.1s steps(1,end) infinite}"
    )
    card.add(card.text(sx, 30, "// EOF", 9, 500, mix(MUTED, BG, 0.15), mono=True, ls="1.2"))
    if STATIC:
        card.add(card.text(sx, 72, text, size, 400, TEXT, mono=True))
    else:
        clip_attr = 'clip-path="url(#typeclip)"'
        card.add(
            f'<g class="smil">{card.text(sx, 72, text, size, 400, TEXT, mono=True, extra=clip_attr)}'
            f'<rect class="{A} cursor" x="{sx+tw+8:.2f}" y="54" width="9" height="22" fill="{ORANGE}"/></g>'
        )
        card.add(f'<g class="rest">{card.text(sx, 72, text, size, 400, TEXT, mono=True)}'
                 f'<rect x="{sx+tw+8:.2f}" y="54" width="9" height="22" fill="{ORANGE}"/></g>')
    card.add(f'<line x1="48" y1="92" x2="1232" y2="92" stroke="{BORDER}"/>')
    card.add(card.text(640, 108, "built with python, fontTools, pillow and a stubborn love for detail", 8.5, 500, mix(MUTED, BG, 0.2), anchor="middle", mono=True))
    return card.render(defs, css)


def write_svg(name, svg):
    CARDS.mkdir(parents=True, exist_ok=True)
    path = CARDS / f"{name}.svg"
    path.write_text(svg, encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT.parent)} ({len(svg):,} bytes)")


def write_readme(d):
    login = d["login"]
    cards = [
        ("header", "Animated profile header"),
        ("about", "About me as a chat"),
        ("stack", "Tech stack"),
        ("streak", "Contribution streak"),
        ("tetris", "Contribution Tetris"),
        ("activity", "Contribution activity"),
        ("trophies", "Trophy cabinet"),
        ("achievements", "GitHub achievements"),
        ("cp", "Competitive programming"),
        ("projects", "Selected projects"),
        ("links", "Links"),
        ("footer", "Footer"),
    ]
    lines = ["<div align=\"center\">", ""]
    for name, alt in cards:
        if name == "footer":
            lines.append(f'  <img src="profile/cards/footer.svg" width="100%" alt="{alt}">')
        elif name == "header":
            lines.append(f'  <img src="profile/cards/header.svg" width="100%" alt="{alt}">')
            lines.append("")
            lines.append(f'  <img src="https://komarev.com/ghpvc/?username={login}&amp;label=profile+views&amp;color=FF8A3D&amp;style=flat-square" alt="profile views">')
        elif name == "stack":
            lines.append(f'  <img src="profile/cards/stack.svg" width="100%" alt="{alt}">')
        elif name == "stats":
            continue
        else:
            lines.append(f'  <img src="profile/cards/{name}.svg" width="100%" alt="{alt}">')
        lines.append("")
        if name == "stack":
            lines.append('  <img src="profile/cards/stats.svg" width="49%" alt="GitHub stats">')
            lines.append('  <img src="profile/cards/languages.svg" width="49%" alt="Most used languages">')
            lines.append("")
    lines.append("</div>")
    lines.append("")
    (ROOT.parent / "README.md").write_text("\n".join(lines), encoding="utf-8")
    print("wrote README.md")


def main():
    data = build_data()
    source = "sample data" if data["sample"] else f"GitHub GraphQL for @{data['login']}"
    print(f"rendering from {source}")
    write_svg("header", card_header(data))
    write_svg("about", card_about(data))
    write_svg("stack", card_stack(data))
    write_svg("stats", card_stats(data))
    write_svg("languages", card_languages(data))
    write_svg("streak", card_streak(data))
    write_svg("tetris", card_tetris(data))
    write_svg("activity", card_activity(data))
    write_svg("trophies", card_trophies(data))
    write_svg("achievements", card_achievements(data))
    write_svg("cp", card_cp(data))
    write_svg("projects", card_projects(data))
    write_svg("links", card_links(data))
    write_svg("footer", card_footer(data))
    write_readme(data)


if __name__ == "__main__":
    main()
















