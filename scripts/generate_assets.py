#!/usr/bin/env python3
"""Generate adaptive Dark/Light SVG assets for Nojatij's GitHub profile README.

Zero third-party dependencies (Python 3.12 stdlib only).
Strictly reads ONLY public GitHub data — private repos are never queried or exposed.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Nojatij")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "bg2": "#111827",
        "surface": "#161b22",
        "surface2": "#1c2330",
        "border": "#30363d",
        "border_soft": "#21262d",
        "text": "#e6edf3",
        "muted": "#8b949e",
        "dim": "#6e7681",
        "cyan": "#38bdf8",
        "blue": "#58a6ff",
        "emerald": "#34d399",
        "violet": "#a78bfa",
        "amber": "#fbbf24",
        "rose": "#fb7185",
        "grid": "#30363d",
        "grid_op": "0.28",
        "glow_op": "0.20",
        "chip_bg": "#1f2937",
        "chip_border": "#334155",
        "bar_bg": "#21262d",
        "shadow_op": "0.45",
        "titlebar": "#161b22",
    },
    "light": {
        "bg": "#ffffff",
        "bg2": "#f0f7ff",
        "surface": "#f6f8fa",
        "surface2": "#eef2f7",
        "border": "#d0d7de",
        "border_soft": "#e5e9ef",
        "text": "#1f2328",
        "muted": "#59636e",
        "dim": "#8c959f",
        "cyan": "#0284c7",
        "blue": "#0969da",
        "emerald": "#059669",
        "violet": "#6d28d9",
        "amber": "#b45309",
        "rose": "#e11d48",
        "grid": "#cbd5e1",
        "grid_op": "0.45",
        "glow_op": "0.14",
        "chip_bg": "#eff6ff",
        "chip_border": "#bfdbfe",
        "bar_bg": "#e2e8f0",
        "shadow_op": "0.08",
        "titlebar": "#eef2f6",
    },
}

LANG_COLORS = {
    "Python": "#3572A5",
    "Jupyter Notebook": "#DA5B0B",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Go": "#00ADD8",
    "C#": "#178600",
    "C++": "#f34b7d",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Shell": "#89e051",
    "Java": "#b07219",
}

FONT_SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"
FONT_MONO = "'JetBrains Mono', 'Cascadia Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def gh_token() -> str | None:
    return os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")


def gh_get(url: str, token: str | None = None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-generator",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def gh_graphql(query: str, variables: dict, token: str):
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-profile-generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        if "errors" in data:
            raise RuntimeError(f"GraphQL errors: {data['errors']}")
        return data["data"]


def fetch_public_stats() -> dict:
    token = gh_token()
    stats_cache = DATA / "stats.json"

    try:
        user = gh_get(f"https://api.github.com/users/{USERNAME}", token)
        repos = gh_get(
            f"https://api.github.com/users/{USERNAME}/repos?type=owner&per_page=100&sort=pushed",
            token,
        )
        # Strictly public repos only
        public_repos = [r for r in repos if not r.get("private", False)]

        stars = sum(int(r.get("stargazers_count", 0)) for r in public_repos)
        forks = sum(int(r.get("forks_count", 0)) for r in public_repos)
        latest_repo = next(
            (r for r in public_repos if r["name"].lower() != USERNAME.lower()),
            public_repos[0] if public_repos else None,
        )

        # Aggregate language bytes across public non-fork repos (+ allow forks only for counts? No, own code!)
        lang_bytes: dict[str, int] = {}
        repo_meta: dict[str, dict] = {}
        for r in public_repos:
            name = r["name"]
            repo_meta[name] = {
                "stars": int(r.get("stargazers_count", 0)),
                "forks": int(r.get("forks_count", 0)),
                "language": r.get("language") or "Multi",
                "pushed_at": (r.get("pushed_at") or "")[:10],
                "is_fork": bool(r.get("fork", False)),
            }
            if r.get("fork", False):
                continue
            try:
                langs = gh_get(r["languages_url"], token)
                for lang, b in langs.items():
                    lang_bytes[lang] = lang_bytes.get(lang, 0) + int(b)
            except Exception:
                pass

        # GraphQL public contributions & monthly calendar (if token available)
        ytd_commits = 0
        ytd_prs = 0
        total_prs_merged = 0
        total_prs_open = 0
        monthly = [0] * 12
        month_labels: list[str] = []
        now = dt.datetime.now(dt.timezone.utc)
        for i in range(11, -1, -1):
            m_dt = (now.replace(day=1) - dt.timedelta(days=i * 30))
            month_labels.append(m_dt.strftime("%b"))

        if token:
            try:
                gql = """
                query($login: String!) {
                  user(login: $login) {
                    contributionsCollection {
                      totalCommitContributions
                      totalPullRequestContributions
                      contributionCalendar {
                        totalContributions
                        weeks {
                          contributionDays {
                            date
                            contributionCount
                          }
                        }
                      }
                    }
                    pullRequests(first: 100) {
                      nodes {
                        state
                        repository { isPrivate }
                      }
                    }
                  }
                }
                """
                data = gh_graphql(gql, {"login": USERNAME}, token)
                cc = data["user"]["contributionsCollection"]
                ytd_commits = int(cc["totalCommitContributions"])
                ytd_prs = int(cc["totalPullRequestContributions"])
                total_contrib = int(cc["contributionCalendar"]["totalContributions"])

                # Strictly public PRs
                pub_prs = [
                    p for p in data["user"]["pullRequests"]["nodes"]
                    if p.get("repository") and not p["repository"].get("isPrivate", True)
                ]
                total_prs_merged = sum(1 for p in pub_prs if p["state"] == "MERGED")
                total_prs_open = sum(1 for p in pub_prs if p["state"] == "OPEN")

                # Bucket last 12 months
                month_buckets: dict[str, int] = {}
                for w in cc["contributionCalendar"]["weeks"]:
                    for d in w["contributionDays"]:
                        ym = d["date"][:7]
                        month_buckets[ym] = month_buckets.get(ym, 0) + int(d["contributionCount"])
                keys = sorted(month_buckets.keys())[-12:]
                if keys:
                    monthly = [month_buckets[k] for k in keys]
                    month_labels = [dt.datetime.strptime(k, "%Y-%m").strftime("%b") for k in keys]
            except Exception as e:
                print(f"[warn] GraphQL stats partial fallback: {e}", file=sys.stderr)
                total_contrib = ytd_commits
        else:
            total_contrib = 0

        created_year = int((user.get("created_at") or "2017-01-01")[:4])
        created_date = (user.get("created_at") or "2017-03-22")[:10]
        age_years = max(1, now.year - created_year)

        stats = {
            "username": USERNAME,
            "name": user.get("name") or "Egor Balakin",
            "created_at": created_date,
            "age_years": age_years,
            "public_repos": len(public_repos),
            "followers": int(user.get("followers", 0)),
            "following": int(user.get("following", 0)),
            "stars": stars,
            "forks": forks,
            "ytd_commits": ytd_commits,
            "ytd_prs": ytd_prs,
            "total_contrib": total_contrib,
            "prs_merged": total_prs_merged,
            "prs_open": total_prs_open,
            "latest_repo": latest_repo["name"] if latest_repo else USERNAME,
            "latest_push": (latest_repo.get("pushed_at") or "")[:10] if latest_repo else now.strftime("%Y-%m-%d"),
            "lang_bytes": lang_bytes,
            "monthly": monthly,
            "month_labels": month_labels,
            "repos": repo_meta,
            "updated_at": now.strftime("%Y-%m-%d %H:%M UTC"),
        }
        DATA.mkdir(parents=True, exist_ok=True)
        stats_cache.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
        return stats
    except Exception as e:
        print(f"[warn] Live GitHub fetch failed ({e}), trying cache...", file=sys.stderr)
        if stats_cache.exists():
            return json.loads(stats_cache.read_text(encoding="utf-8"))
        raise


def build_hero(theme_name: str) -> str:
    t = THEMES[theme_name]
    is_dark = theme_name == "dark"

    # Build PDE wave paths (1D Burgers-like steepened harmonic waves)
    def wave_path(amp: float, freq: float, phase: float, y0: float, x_start: int = 600, x_end: int = 1200) -> str:
        pts = []
        steps = 90
        for i in range(steps + 1):
            x = x_start + (x_end - x_start) * i / steps
            u = (x - x_start) / (x_end - x_start)
            env = math.sin(u * math.pi) ** 0.85
            y = y0 + env * (
                amp * math.sin(2 * math.pi * freq * u + phase)
                + (amp * 0.35) * math.sin(4 * math.pi * freq * u + phase * 1.4)
            )
            pts.append(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}")
        return " ".join(pts)

    w1 = wave_path(46, 2.0, 0.2, 158)
    w2 = wave_path(34, 2.5, 1.8, 158)
    w3 = wave_path(22, 3.2, 3.1, 158)

    # Background coordinate grid lines
    grid_lines = []
    for x in range(0, 1201, 48):
        grid_lines.append(f'<line x1="{x}" y1="0" x2="{x}" y2="310" />')
    for y in range(0, 311, 48):
        grid_lines.append(f'<line x1="0" y1="{y}" x2="1200" y2="{y}" />')

    # Decorative floating particles
    particles = [
        (715, 76, 3.0, t["cyan"], "0s", "5.5s"),
        (845, 58, 2.2, t["violet"], "1.1s", "6.2s"),
        (985, 84, 3.5, t["emerald"], "0.4s", "4.8s"),
        (1090, 118, 2.5, t["cyan"], "2.0s", "6.0s"),
        (770, 232, 2.4, t["emerald"], "1.5s", "5.2s"),
        (930, 244, 3.0, t["violet"], "0.8s", "6.5s"),
        (1055, 224, 2.2, t["amber"], "2.3s", "5.8s"),
    ]
    p_svg = "\n".join(
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{col}" opacity="0.85">'
        f'<animate attributeName="cy" values="{cy};{cy-9};{cy}" dur="{dur}" begin="{beg}" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0.35;0.95;0.35" dur="{dur}" begin="{beg}" repeatCount="indefinite"/>'
        f'</circle>'
        for cx, cy, r, col, beg, dur in particles
    )

    grad_border_stop = f'<stop offset="0%" stop-color="{t["cyan"]}" stop-opacity="0.7"/>' \
                       f'<stop offset="50%" stop-color="{t["violet"]}" stop-opacity="0.65"/>' \
                       f'<stop offset="100%" stop-color="{t["emerald"]}" stop-opacity="0.7"/>'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 310" width="100%" role="img" aria-label="Egor Balakin (@Nojatij) — Engineering Profile">
  <defs>
    <linearGradient id="bg-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['bg']}"/>
      <stop offset="55%" stop-color="{t['surface']}"/>
      <stop offset="100%" stop-color="{t['bg2']}"/>
    </linearGradient>
    <linearGradient id="accent-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['cyan']}"/>
      <stop offset="50%" stop-color="{t['violet']}"/>
      <stop offset="100%" stop-color="{t['emerald']}"/>
    </linearGradient>
    <linearGradient id="border-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      {grad_border_stop}
    </linearGradient>
    <radialGradient id="orb1-{theme_name}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['cyan']}" stop-opacity="{t['glow_op']}"/>
      <stop offset="100%" stop-color="{t['cyan']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="orb2-{theme_name}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['violet']}" stop-opacity="{t['glow_op']}"/>
      <stop offset="100%" stop-color="{t['violet']}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="orb3-{theme_name}" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{t['emerald']}" stop-opacity="{t['glow_op']}"/>
      <stop offset="100%" stop-color="{t['emerald']}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="round-{theme_name}">
      <rect x="1" y="1" width="1198" height="308" rx="18"/>
    </clipPath>
    <filter id="softglow-{theme_name}" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="2.8" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <style>
      .role {{
        font-family: {FONT_MONO};
        font-size: 18px;
        font-weight: 600;
        fill: {t['cyan']};
        opacity: 0;
        animation: cycle 16s ease-in-out infinite;
      }}
      .r1 {{ animation-delay: 0s; }}
      .r2 {{ animation-delay: -12s; }}
      .r3 {{ animation-delay: -8s; }}
      .r4 {{ animation-delay: -4s; }}
      @keyframes cycle {{
        0%   {{ opacity: 1; transform: translateY(0); }}
        19%  {{ opacity: 1; transform: translateY(0); }}
        24%  {{ opacity: 0; transform: translateY(-8px); }}
        96%  {{ opacity: 0; transform: translateY(8px); }}
        100% {{ opacity: 1; transform: translateY(0); }}
      }}
      .dash-flow {{
        stroke-dasharray: 10 8;
        animation: flow 12s linear infinite;
      }}
      .dash-flow-rev {{
        stroke-dasharray: 6 10;
        animation: flowrev 16s linear infinite;
      }}
      @keyframes flow {{ to {{ stroke-dashoffset: -360; }} }}
      @keyframes flowrev {{ to {{ stroke-dashoffset: 320; }} }}
      .pulse {{
        animation: pulse 2.6s ease-in-out infinite;
      }}
      @keyframes pulse {{
        0%, 100% {{ opacity: 0.45; }}
        50% {{ opacity: 1; }}
      }}
      .orbit-slow {{
        transform-origin: 915px 158px;
        animation: spin 26s linear infinite;
      }}
      .orbit-rev {{
        transform-origin: 915px 158px;
        animation: spinrev 34s linear infinite;
      }}
      @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
      @keyframes spinrev {{ to {{ transform: rotate(-360deg); }} }}
      .scanline {{
        animation: scan 6s ease-in-out infinite;
      }}
      @keyframes scan {{
        0% {{ transform: translateX(-220px); opacity: 0; }}
        20% {{ opacity: 0.5; }}
        80% {{ opacity: 0.5; }}
        100% {{ transform: translateX(1260px); opacity: 0; }}
      }}
    </style>
  </defs>

  <g clip-path="url(#round-{theme_name})">
    <rect x="0" y="0" width="1200" height="310" fill="url(#bg-{theme_name})"/>

    <!-- Subtle coordinate grid -->
    <g stroke="{t['grid']}" stroke-width="1" opacity="{t['grid_op']}">
      {''.join(grid_lines)}
    </g>

    <!-- Drifting aurora glow orbs -->
    <circle cx="920" cy="145" r="240" fill="url(#orb1-{theme_name})">
      <animate attributeName="cx" values="920;960;900;920" dur="14s" repeatCount="indefinite"/>
      <animate attributeName="cy" values="145;115;175;145" dur="14s" repeatCount="indefinite"/>
    </circle>
    <circle cx="190" cy="60" r="220" fill="url(#orb2-{theme_name})">
      <animate attributeName="cx" values="190;240;170;190" dur="18s" repeatCount="indefinite"/>
    </circle>
    <circle cx="1070" cy="260" r="200" fill="url(#orb3-{theme_name})">
      <animate attributeName="cy" values="260;220;260" dur="12s" repeatCount="indefinite"/>
    </circle>

    <!-- Top glowing scanline shimmer -->
    <rect class="scanline" x="0" y="0" width="180" height="3" fill="url(#accent-{theme_name})"/>

    <!-- Right-side interactive-looking orbital + PDE harmonic field -->
    <g>
      <ellipse cx="915" cy="158" rx="210" ry="74" fill="none" stroke="{t['border']}" stroke-width="1" stroke-dasharray="4 6" opacity="0.65"/>
      <g class="orbit-slow">
        <circle cx="915" cy="158" r="108" fill="none" stroke="{t['cyan']}" stroke-width="1.2" stroke-dasharray="14 22" opacity="0.45"/>
        <circle cx="1023" cy="158" r="4.5" fill="{t['cyan']}" filter="url(#softglow-{theme_name})"/>
      </g>
      <g class="orbit-rev">
        <circle cx="915" cy="158" r="78" fill="none" stroke="{t['violet']}" stroke-width="1.2" stroke-dasharray="8 16" opacity="0.5"/>
        <circle cx="837" cy="158" r="3.8" fill="{t['violet']}" filter="url(#softglow-{theme_name})"/>
      </g>
      <circle cx="915" cy="158" r="44" fill="{t['surface']}" stroke="url(#accent-{theme_name})" stroke-width="1.5" opacity="{'0.72' if is_dark else '0.88'}"/>
      <text x="915" y="153" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" fill="{t['muted']}" letter-spacing="1.8">FIELD</text>
      <text x="915" y="171" text-anchor="middle" font-family="{FONT_MONO}" font-size="15" font-weight="700" fill="{t['text']}">NB//26</text>

      <!-- Harmonic wave streamlines -->
      <path d="{w1}" fill="none" stroke="{t['cyan']}" stroke-width="2.2" opacity="0.72" class="dash-flow" filter="url(#softglow-{theme_name})"/>
      <path d="{w2}" fill="none" stroke="{t['violet']}" stroke-width="1.8" opacity="0.62" class="dash-flow-rev"/>
      <path d="{w3}" fill="none" stroke="{t['emerald']}" stroke-width="1.4" opacity="0.58"/>

      <!-- Ambient nodes -->
      {p_svg}

      <!-- Subtle math / telemetry annotation -->
      <text x="1158" y="38" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t['dim']}">∂u/∂t + u·∂u/∂x = ν·∂²u/∂x²</text>
      <text x="1158" y="284" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t['dim']}">SYS.STATUS: ACTIVE // 2017–2026</text>
    </g>

    <!-- Left-side Identity Block -->
    <g transform="translate(56, 0)">
      <!-- Handle / Status pill -->
      <rect x="0" y="42" width="166" height="28" rx="14" fill="{t['chip_bg']}" stroke="{t['chip_border']}" stroke-width="1"/>
      <circle cx="16" cy="56" r="4.5" fill="{t['emerald']}" class="pulse"/>
      <text x="29" y="60.5" font-family="{FONT_MONO}" font-size="12.5" font-weight="600" fill="{t['text']}">@Nojatij</text>
      <text x="104" y="60.5" font-family="{FONT_MONO}" font-size="11.5" fill="{t['muted']}">· est. 2017</text>

      <!-- Display Name -->
      <text x="0" y="132" font-family="{FONT_SANS}" font-size="56" font-weight="800" letter-spacing="-1.2" fill="{t['text']}">Egor Balakin</text>

      <!-- Gradient underline accent -->
      <rect x="0" y="148" width="150" height="4" rx="2" fill="url(#accent-{theme_name})">
        <animate attributeName="width" values="120;210;120" dur="8s" repeatCount="indefinite"/>
      </rect>

      <!-- Cycling roles (pure CSS keyframes) -->
      <g transform="translate(0, 192)">
        <text x="0" y="0" font-family="{FONT_MONO}" font-size="18" fill="{t['muted']}">&gt;</text>
        <text class="role r1" x="20" y="0">AI Tooling &amp; MCP Server Engineering</text>
        <text class="role r2" x="20" y="0">Scientific ML · PDEBench · Geostatistics</text>
        <text class="role r3" x="20" y="0">Embedded Systems &amp; Wearable Software</text>
        <text class="role r4" x="20" y="0">Python · Go · JavaScript · C# · C++</text>
      </g>

      <!-- Domain pills -->
      <g transform="translate(0, 226)">
        <rect x="0" y="0" width="136" height="30" rx="8" fill="{t['chip_bg']}" stroke="{t['chip_border']}" stroke-width="1"/>
        <circle cx="15" cy="15" r="3.5" fill="{t['cyan']}"/>
        <text x="27" y="19.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{t['text']}">AI / MCP</text>

        <rect x="148" y="0" width="152" height="30" rx="8" fill="{t['chip_bg']}" stroke="{t['chip_border']}" stroke-width="1"/>
        <circle cx="163" cy="15" r="3.5" fill="{t['violet']}"/>
        <text x="175" y="19.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{t['text']}">Scientific ML</text>

        <rect x="312" y="0" width="174" height="30" rx="8" fill="{t['chip_bg']}" stroke="{t['chip_border']}" stroke-width="1"/>
        <circle cx="327" cy="15" r="3.5" fill="{t['emerald']}"/>
        <text x="339" y="19.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{t['text']}">Systems &amp; IoT</text>
      </g>
    </g>
  </g>

  <!-- Crisp outer border -->
  <rect x="1" y="1" width="1198" height="308" rx="18" fill="none" stroke="url(#border-{theme_name})" stroke-width="1.5"/>
</svg>'''


def build_divider(theme_name: str) -> str:
    t = THEMES[theme_name]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 20" width="100%">
  <defs>
    <linearGradient id="dl-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['cyan']}" stop-opacity="0"/>
      <stop offset="50%" stop-color="{t['cyan']}" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="{t['violet']}" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="base-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['border']}" stop-opacity="0.1"/>
      <stop offset="50%" stop-color="{t['border']}" stop-opacity="0.8"/>
      <stop offset="100%" stop-color="{t['border']}" stop-opacity="0.1"/>
    </linearGradient>
  </defs>
  <rect x="0" y="9" width="1200" height="1.5" fill="url(#base-{theme_name})"/>
  <rect x="0" y="8" width="220" height="3" rx="1.5" fill="url(#dl-{theme_name})">
    <animate attributeName="x" values="-220;1200" dur="5.2s" repeatCount="indefinite"/>
  </rect>
</svg>'''


def build_terminal(stats: dict, theme_name: str) -> str:
    t = THEMES[theme_name]

    # Top code languages from real public non-fork repos (excluding .ipynb base64 plot blobs)
    raw_langs = stats.get("lang_bytes", {})
    nb_bytes = raw_langs.get("Jupyter Notebook", 0)
    code_langs = {k: v for k, v in raw_langs.items() if k != "Jupyter Notebook"}
    lang_bytes = code_langs if code_langs else raw_langs
    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:5]
    lang_title = "CODE LANGUAGES (EXCL. .IPYNB BLOBS)" if nb_bytes and code_langs else "TOP LANGUAGES (OWN PUBLIC)"

    # Stacked bar segments (width 370)
    bar_w = 368
    bar_x = 0
    bar_segs = []
    lang_rows = []
    for i, (lang, b) in enumerate(top_langs):
        pct = (b / total_bytes) * 100
        seg_w = max(4.0, (b / total_bytes) * bar_w)
        col = LANG_COLORS.get(lang, t["cyan"])
        bar_segs.append(
            f'<rect x="{bar_x:.1f}" y="0" width="{seg_w:.1f}" height="10" fill="{col}" />'
        )
        bar_x += seg_w
        y = 26 + i * 23
        short_lang = "Jupyter" if lang == "Jupyter Notebook" else lang
        lang_rows.append(
            f'<circle cx="6" cy="{y}" r="4.5" fill="{col}"/>'
            f'<text x="19" y="{y+4}" font-family="{FONT_MONO}" font-size="12" fill="{t["text"]}">{esc(short_lang)}</text>'
            f'<text x="{bar_w}" y="{y+4}" text-anchor="end" font-family="{FONT_MONO}" font-size="12" fill="{t["muted"]}">{pct:.1f}%</text>'
        )

    # 12-month sparkline
    monthly = stats.get("monthly") or [0] * 12
    labels = stats.get("month_labels") or [""] * 12
    if len(monthly) < 2:
        monthly = [0, 0]
    m_max = max(max(monthly), 1)
    sp_w = 368
    sp_h = 66
    pts = []
    dots = []
    for i, val in enumerate(monthly):
        x = (i / (len(monthly) - 1)) * sp_w
        y = sp_h - 6 - (val / m_max) * (sp_h - 16)
        pts.append((x, y))
        dots.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{t["cyan"]}"/>')
    line_d = " ".join(f"{'M' if i==0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
    area_d = line_d + f" L{sp_w},{sp_h} L0,{sp_h} Z"
    first_lbl = labels[0] if labels else ""
    mid_lbl = labels[len(labels) // 2] if labels else ""
    last_lbl = labels[-1] if labels else ""

    # System telemetry rows (real public facts only!)
    rows = [
        ("host", "github.com/Nojatij", t["cyan"]),
        ("uptime", f"{stats['age_years']} yrs (since {stats['created_at'][:4]})", t["text"]),
        ("public repos", f"{stats['public_repos']} repositories", t["text"]),
        ("stars / forks", f"{stats['stars']} ★  ·  {stats['forks']} forks", t["amber"]),
        ("public PRs", f"{stats['prs_merged']} merged  ·  {stats['prs_open']} open", t["emerald"]),
        ("commits (ytd)", f"{stats['ytd_commits']} public commits", t["violet"]),
        ("followers", f"{stats['followers']} followers · {stats['following']} following", t["text"]),
        ("latest push", f"{stats['latest_repo']} ({stats['latest_push']})", t["cyan"]),
    ]
    rows_svg = []
    for i, (k, v, vc) in enumerate(rows):
        y = 92 + i * 28
        rows_svg.append(
            f'<text x="275" y="{y}" font-family="{FONT_MONO}" font-size="12.5" font-weight="700" fill="{t["muted"]}">{esc(k)}</text>'
            f'<text x="392" y="{y}" font-family="{FONT_MONO}" font-size="12.5" fill="{t["dim"]}">:</text>'
            f'<text x="408" y="{y}" font-family="{FONT_MONO}" font-size="12.5" font-weight="600" fill="{vc}">{esc(v)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1160 368" width="100%" role="img" aria-label="Nojatij live GitHub telemetry terminal">
  <defs>
    <linearGradient id="tline-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['cyan']}"/>
      <stop offset="100%" stop-color="{t['violet']}"/>
    </linearGradient>
    <linearGradient id="sarea-{theme_name}" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{t['cyan']}" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="{t['cyan']}" stop-opacity="0.02"/>
    </linearGradient>
    <clipPath id="tclip-{theme_name}">
      <rect x="1" y="1" width="1158" height="366" rx="14"/>
    </clipPath>
    <clipPath id="barclip-{theme_name}">
      <rect x="0" y="0" width="{bar_w}" height="10" rx="5"/>
    </clipPath>
    <style>
      .tspin {{ transform-origin: 122px 186px; animation: tspin 20s linear infinite; }}
      .tspin2 {{ transform-origin: 122px 186px; animation: tspin2 28s linear infinite; }}
      @keyframes tspin {{ to {{ transform: rotate(360deg); }} }}
      @keyframes tspin2 {{ to {{ transform: rotate(-360deg); }} }}
      .tpulse {{ animation: tpulse 2.2s ease-in-out infinite; }}
      @keyframes tpulse {{ 0%,100% {{ opacity: 0.45; }} 50% {{ opacity: 1; }} }}
      .cursor {{ animation: blink 1.1s steps(1) infinite; }}
      @keyframes blink {{ 0%,49% {{ opacity: 1; }} 50%,100% {{ opacity: 0; }} }}
    </style>
  </defs>

  <g clip-path="url(#tclip-{theme_name})">
    <rect x="0" y="0" width="1160" height="368" fill="{t['bg']}"/>

    <!-- Window Titlebar -->
    <rect x="0" y="0" width="1160" height="40" fill="{t['titlebar']}"/>
    <line x1="0" y1="40" x2="1160" y2="40" stroke="{t['border_soft']}" stroke-width="1"/>
    <circle cx="22" cy="20" r="6" fill="#ff5f56"/>
    <circle cx="42" cy="20" r="6" fill="#ffbd2e"/>
    <circle cx="62" cy="20" r="6" fill="#27c93f"/>
    <text x="580" y="24.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="12.5" fill="{t['muted']}">egor@github: ~/profile — telemetry --public</text>
    <circle cx="1076" cy="20" r="4" fill="{t['emerald']}" class="tpulse"/>
    <text x="1086" y="24" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{t['emerald']}">LIVE</text>

    <!-- Left Geometric Vector Emblem -->
    <g>
      <rect x="24" y="64" width="196" height="244" rx="12" fill="{t['surface']}" stroke="{t['border_soft']}" stroke-width="1"/>
      <g class="tspin">
        <polygon points="122,118 180,152 180,220 122,254 64,220 64,152" fill="none" stroke="{t['cyan']}" stroke-width="1.3" stroke-dasharray="10 6" opacity="0.55"/>
      </g>
      <g class="tspin2">
        <polygon points="122,130 170,158 170,214 122,242 74,214 74,158" fill="none" stroke="{t['violet']}" stroke-width="1.2" stroke-dasharray="6 8" opacity="0.6"/>
      </g>
      <polygon points="122,148 156,168 156,204 122,224 88,204 88,168" fill="{t['surface2']}" stroke="url(#tline-{theme_name})" stroke-width="2"/>
      <text x="122" y="194" text-anchor="middle" font-family="{FONT_MONO}" font-size="24" font-weight="800" fill="{t['text']}">NB</text>
      <text x="122" y="280" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{t['cyan']}">Nojatij</text>
      <text x="122" y="297" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" fill="{t['dim']}">public snapshot</text>
    </g>

    <!-- Middle Telemetry Readout -->
    <g>
      <text x="275" y="68" font-family="{FONT_MONO}" font-size="14" font-weight="800" fill="{t['cyan']}">egor</text>
      <text x="310" y="68" font-family="{FONT_MONO}" font-size="14" fill="{t['dim']}">@</text>
      <text x="320" y="68" font-family="{FONT_MONO}" font-size="14" font-weight="800" fill="{t['emerald']}">github</text>
      <rect x="275" y="75" width="420" height="1" fill="{t['border_soft']}"/>
      {''.join(rows_svg)}
    </g>

    <!-- Vertical Divider -->
    <line x1="726" y1="64" x2="726" y2="308" stroke="{t['border_soft']}" stroke-width="1"/>

    <!-- Right Panel: Languages + 12-Month Velocity Sparkline -->
    <g transform="translate(756, 66)">
      <text x="0" y="2" font-family="{FONT_MONO}" font-size="11.2" font-weight="700" fill="{t['muted']}" letter-spacing="1.0">{esc(lang_title)}</text>
      <g transform="translate(0, 14)">
        <rect x="0" y="0" width="{bar_w}" height="10" rx="5" fill="{t['bar_bg']}"/>
        <g clip-path="url(#barclip-{theme_name})">
          {''.join(bar_segs)}
        </g>
        {''.join(lang_rows)}
      </g>

      <text x="0" y="162" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{t['muted']}" letter-spacing="1.2">12-MONTH ACTIVITY ({stats.get('total_contrib', 0)} TOTAL)</text>
      <g transform="translate(0, 172)">
        <path d="{area_d}" fill="url(#sarea-{theme_name})"/>
        <path d="{line_d}" fill="none" stroke="url(#tline-{theme_name})" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
        {''.join(dots)}
        <line x1="0" y1="{sp_h}" x2="{sp_w}" y2="{sp_h}" stroke="{t['border_soft']}" stroke-width="1"/>
        <text x="0" y="{sp_h+15}" font-family="{FONT_MONO}" font-size="10.5" fill="{t['dim']}">{esc(first_lbl)}</text>
        <text x="{sp_w/2:.1f}" y="{sp_h+15}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" fill="{t['dim']}">{esc(mid_lbl)}</text>
        <text x="{sp_w}" y="{sp_h+15}" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" fill="{t['dim']}">{esc(last_lbl)}</text>
      </g>
    </g>

    <!-- Bottom Prompt Footer -->
    <rect x="0" y="330" width="1160" height="38" fill="{t['titlebar']}"/>
    <line x1="0" y1="330" x2="1160" y2="330" stroke="{t['border_soft']}" stroke-width="1"/>
    <text x="24" y="353.5" font-family="{FONT_MONO}" font-size="11.5" fill="{t['emerald']}">$</text>
    <text x="38" y="353.5" font-family="{FONT_MONO}" font-size="11.5" fill="{t['text']}">auto-synced via GitHub Actions</text>
    <rect class="cursor" x="252" y="343" width="7" height="14" fill="{t['cyan']}"/>
    <text x="1136" y="353.5" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t['dim']}">updated: {esc(stats['updated_at'])}</text>
  </g>
  <rect x="1" y="1" width="1158" height="366" rx="14" fill="none" stroke="{t['border']}" stroke-width="1.2"/>
</svg>'''


PROJECTS = [
    {
        "slug": "academic-humanizer-ru",
        "title": "academic-humanizer-ru",
        "badge": "AI / NLP · FORK",
        "accent": "cyan",
        "lang": "Python",
        "desc_en": [
            "Agent skill & offline toolkit for natural Russian/EN academic writing",
            "(DOCX/OMML, LaTeX, Markdown) with Fact Lock & style audit (0–100).",
        ],
        "desc_ru": [
            "Скилл и офлайн-инструментарий для редактуры научных текстов (RU/EN):",
            "DOCX/OMML, LaTeX, Fact Lock, проверка омоглифов и оценка стиля 0–100.",
        ],
        "tags": ["Python", "DOCX/OMML", "LaTeX"],
    },
    {
        "slug": "anycubic-slicer-mcp",
        "title": "anycubic-slicer-mcp",
        "badge": "MCP SERVER · FORK",
        "accent": "violet",
        "lang": "Python",
        "desc_en": [
            "MCP server enabling AI agents to slice, inspect and preview 3D prints",
            "with Anycubic Slicer Next — extended with MCP 2.x compatibility.",
        ],
        "desc_ru": [
            "MCP-сервер для слайсинга, инспекции и превью 3D-печати в Anycubic",
            "Slicer Next с поддержкой протокола MCP 1.x и 2.x.",
        ],
        "tags": ["MCP", "Python", "3D Printing"],
    },
    {
        "slug": "data_driven_project",
        "title": "data_driven_project",
        "badge": "SCIENTIFIC ML",
        "accent": "emerald",
        "lang": "Jupyter Notebook",
        "desc_en": [
            "PDEBench PDE identification & dynamic prediction for 1D Burgers and",
            "Advection equations using DMD, SINDy and PyTorch workflows.",
        ],
        "desc_ru": [
            "Идентификация УРЧП и прогноз динамики на PDEBench (1D Burgers",
            "и Advection) методами DMD и SINDy на Python / PyTorch.",
        ],
        "tags": ["DMD / SINDy", "PyTorch", "HDF5"],
    },
    {
        "slug": "res_sim_project",
        "title": "res_sim_project",
        "badge": "GEOSTATISTICS",
        "accent": "amber",
        "lang": "Jupyter Notebook",
        "desc_en": [
            "Reservoir simulation & kriging pipeline covering UNISIM-I-M, COSTA",
            "production data and generated SPE10-style benchmark cases.",
        ],
        "desc_ru": [
            "Геостатистика и кригинг для задач моделирования пластов:",
            "UNISIM-I-M, кейс COSTA и генеративный бенчмарк в стиле SPE10.",
        ],
        "tags": ["PyKrige", "SciPy", "Reservoir"],
    },
    {
        "slug": "WatchdripService",
        "title": "WatchdripService",
        "badge": "WEARABLES · ZEPPOS",
        "accent": "rose",
        "lang": "JavaScript",
        "desc_en": [
            "Background service & watch widget for ZeppOS 3+ wearables receiving",
            "real-time glucose data with low battery overhead and status card.",
        ],
        "desc_ru": [
            "Фоновый сервис и виджет для часов на ZeppOS 3+: приём данных",
            "глюкозы в реальном времени с низким энергопотреблением.",
        ],
        "tags": ["ZeppOS 3+", "JavaScript", "IoT"],
    },
    {
        "slug": "user-segmentation-service",
        "title": "user-segmentation-service",
        "badge": "BACKEND API",
        "accent": "cyan",
        "lang": "Go",
        "desc_en": [
            "Containerized Go REST API for dynamic user segmentation built with",
            "Gin, GORM, PostgreSQL, integration tests and Docker Compose.",
        ],
        "desc_ru": [
            "Микросервис сегментации пользователей на Go: REST API на Gin,",
            "GORM, PostgreSQL, автотесты и запуск через Docker Compose.",
        ],
        "tags": ["Go 1.21", "PostgreSQL", "Docker"],
    },
]


def build_project_card(proj: dict, repo_info: dict, theme_name: str, lang_ui: str) -> str:
    t = THEMES[theme_name]
    accent = t[proj["accent"]]
    lcol = LANG_COLORS.get(proj["lang"], t["cyan"])
    desc = proj["desc_en"] if lang_ui == "en" else proj["desc_ru"]
    pushed = repo_info.get("pushed_at", "")[:4] or "2026"
    forks = repo_info.get("forks", 0)
    stars = repo_info.get("stars", 0)
    meta_parts = [pushed]
    if stars > 0:
        meta_parts.append(f"★{stars}")
    if forks > 0:
        meta_parts.append(f"{forks} fork" if forks == 1 else f"{forks} forks")
    meta_str = " · ".join(meta_parts)
    short_lang = "Jupyter" if proj["lang"] == "Jupyter Notebook" else proj["lang"]
    meta_w = len(meta_str) * 6.8
    lang_text_x = 546 - meta_w - 16
    lang_dot_x = lang_text_x - len(short_lang) * 6.8 - 10

    # Tags
    tag_svg = []
    tx = 22
    for tag in proj["tags"]:
        tw = max(58, len(tag) * 7.6 + 20)
        tag_svg.append(
            f'<rect x="{tx}" y="124" width="{tw:.1f}" height="24" rx="6" fill="{t["chip_bg"]}" stroke="{t["chip_border"]}" stroke-width="1"/>'
            f'<text x="{tx + tw/2:.1f}" y="140" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.8" fill="{t["muted"]}">{esc(tag)}</text>'
        )
        tx += tw + 8

    # Truncate title font size slightly for long names
    title_size = 17.5 if len(proj["title"]) <= 22 else 15.8

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 568 168" width="100%" role="img" aria-label="{esc(proj['title'])}">
  <defs>
    <clipPath id="pc-{proj['slug']}-{theme_name}">
      <rect x="1" y="1" width="566" height="166" rx="14"/>
    </clipPath>
  </defs>
  <g clip-path="url(#pc-{proj['slug']}-{theme_name})">
    <rect x="0" y="0" width="568" height="168" fill="{t['surface']}"/>
    <!-- Top accent strip -->
    <rect x="0" y="0" width="568" height="3.5" fill="{accent}"/>
    <!-- Subtle corner glow -->
    <circle cx="520" cy="20" r="80" fill="{accent}" opacity="{'0.08' if theme_name=='dark' else '0.06'}"/>

    <!-- Header Row -->
    <g transform="translate(22, 34)">
      <!-- Minimal repo glyph -->
      <rect x="0" y="-13" width="14" height="16" rx="2.5" fill="none" stroke="{accent}" stroke-width="1.6"/>
      <line x1="3.5" y1="-8" x2="10.5" y2="-8" stroke="{accent}" stroke-width="1.3"/>
      <line x1="3.5" y1="-3" x2="8.5" y2="-3" stroke="{accent}" stroke-width="1.3"/>
      <text x="23" y="0" font-family="{FONT_MONO}" font-size="{title_size}" font-weight="700" fill="{t['text']}">{esc(proj['title'])}</text>
    </g>

    <!-- Category badge -->
    <rect x="404" y="19" width="142" height="22" rx="11" fill="{t['bg']}" stroke="{accent}" stroke-width="0.9" opacity="0.95"/>
    <text x="475" y="33.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.6" font-weight="700" fill="{accent}" letter-spacing="0.5">{esc(proj['badge'])}</text>

    <!-- Description -->
    <text x="22" y="72" font-family="{FONT_SANS}" font-size="13.5" fill="{t['muted']}">{esc(desc[0])}</text>
    <text x="22" y="93" font-family="{FONT_SANS}" font-size="13.5" fill="{t['muted']}">{esc(desc[1])}</text>

    <!-- Divider -->
    <line x1="22" y1="111" x2="546" y2="111" stroke="{t['border_soft']}" stroke-width="1"/>

    <!-- Tech chips -->
    {''.join(tag_svg)}

    <!-- Language + Meta right (dynamically positioned to prevent overlap) -->
    <circle cx="{lang_dot_x:.1f}" cy="136" r="4.5" fill="{lcol}"/>
    <text x="{lang_text_x:.1f}" y="140" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t['text']}">{esc(short_lang)}</text>
    <text x="546" y="140" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="{t['dim']}">{esc(meta_str)}</text>
  </g>
  <rect x="1" y="1" width="566" height="166" rx="14" fill="none" stroke="{t['border']}" stroke-width="1.2"/>
</svg>'''


def build_footer(theme_name: str) -> str:
    t = THEMES[theme_name]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 100" width="100%">
  <defs>
    <linearGradient id="fw1-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['cyan']}" stop-opacity="0.35"/>
      <stop offset="50%" stop-color="{t['violet']}" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="{t['emerald']}" stop-opacity="0.35"/>
    </linearGradient>
    <linearGradient id="fw2-{theme_name}" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{t['violet']}" stop-opacity="0.25"/>
      <stop offset="100%" stop-color="{t['cyan']}" stop-opacity="0.25"/>
    </linearGradient>
  </defs>
  <path fill="url(#fw1-{theme_name})" d="M0,45 Q150,15 300,45 T600,45 T900,45 T1200,45 L1200,100 L0,100 Z">
    <animate attributeName="d" dur="9s" repeatCount="indefinite"
      values="M0,45 Q150,15 300,45 T600,45 T900,45 T1200,45 L1200,100 L0,100 Z;
              M0,45 Q150,70 300,45 T600,45 T900,45 T1200,45 L1200,100 L0,100 Z;
              M0,45 Q150,15 300,45 T600,45 T900,45 T1200,45 L1200,100 L0,100 Z"/>
  </path>
  <path fill="url(#fw2-{theme_name})" d="M0,62 Q200,88 400,62 T800,62 T1200,62 L1200,100 L0,100 Z">
    <animate attributeName="d" dur="7s" repeatCount="indefinite"
      values="M0,62 Q200,88 400,62 T800,62 T1200,62 L1200,100 L0,100 Z;
              M0,62 Q200,38 400,62 T800,62 T1200,62 L1200,100 L0,100 Z;
              M0,62 Q200,88 400,62 T800,62 T1200,62 L1200,100 L0,100 Z"/>
  </path>
  <text x="600" y="84" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.5" fill="{t['text']}" opacity="0.85">engineered with precision · adaptive dark/light · live via GitHub Actions</text>
</svg>'''


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)

    stats = fetch_public_stats()

    for theme_name in ("dark", "light"):
        (ASSETS / f"hero-{theme_name}.svg").write_text(build_hero(theme_name), encoding="utf-8")
        (ASSETS / f"divider-{theme_name}.svg").write_text(build_divider(theme_name), encoding="utf-8")
        (ASSETS / f"terminal-{theme_name}.svg").write_text(build_terminal(stats, theme_name), encoding="utf-8")
        (ASSETS / f"footer-{theme_name}.svg").write_text(build_footer(theme_name), encoding="utf-8")

        for proj in PROJECTS:
            rinfo = stats.get("repos", {}).get(proj["slug"], {})
            for lang_ui in ("en", "ru"):
                suffix = "" if lang_ui == "en" else "-ru"
                out = ASSETS / f"card-{proj['slug']}{suffix}-{theme_name}.svg"
                out.write_text(build_project_card(proj, rinfo, theme_name, lang_ui), encoding="utf-8")

    print(f"Generated SVGs in {ASSETS} (public_repos={stats['public_repos']}, stars={stats['stars']}, ytd_commits={stats['ytd_commits']})")


if __name__ == "__main__":
    main()
