#!/usr/bin/env python3
"""Swiss-editorial adaptive Dark/Light SVG generator for Nojatij's GitHub profile.

Zero third-party dependencies (Python 3.12 stdlib only).
Strictly public GitHub data only — private repos are never read or exposed.
All SVGs share one strict 1200px Swiss grid rail (x=0 left, x=1200 right).
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import sys
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Nojatij")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"

# Archival monochrome canvas (seamless with GitHub) + ONE restrained vermilion accent.
# ink3 tuned for WCAG AA (>= 4.5:1) legibility even at 10-11px mono labels.
THEMES = {
    "dark": {
        "bg": "#0d1117",
        "panel": "#131820",
        "rule": "#272e37",
        "rule_strong": "#3d4652",
        "ink": "#edf0f3",
        "ink2": "#a3acb6",
        "ink3": "#848d97",
        "accent": "#ea5a36",
        "bar_hi": "#edf0f3",
        "bar_mid": "#9aa3ad",
        "bar_lo": "#68717c",
        "bar_dim": "#424a53",
        "bar_bg": "#1c2128",
        "c0": "#161b22",
        "c1": "#2d333b",
        "c2": "#4f5862",
        "c3": "#8b949e",
        "c4": "#ea5a36",
    },
    "light": {
        "bg": "#ffffff",
        "panel": "#f6f8fa",
        "rule": "#dfe4ea",
        "rule_strong": "#adb6c0",
        "ink": "#14171a",
        "ink2": "#4a535d",
        "ink3": "#636c76",
        "accent": "#d44420",
        "bar_hi": "#14171a",
        "bar_mid": "#4a535d",
        "bar_lo": "#76808a",
        "bar_dim": "#aeb7c1",
        "bar_bg": "#eff1f3",
        "c0": "#eff1f3",
        "c1": "#d0d7de",
        "c2": "#8c959f",
        "c3": "#424a53",
        "c4": "#d44420",
    },
}

MONTHS_RU = {
    "Jan": "Янв", "Feb": "Фев", "Mar": "Мар", "Apr": "Апр",
    "May": "Май", "Jun": "Июн", "Jul": "Июл", "Aug": "Авг",
    "Sep": "Сен", "Oct": "Окт", "Nov": "Ноя", "Dec": "Дек",
}

FONT_SANS = "'Helvetica Neue', 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, Arial, sans-serif"
FONT_MONO = "'IBM Plex Mono', 'SFMono-Regular', ui-monospace, 'Cascadia Mono', Menlo, Consolas, monospace"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def loc_month(abbr: str, lang_ui: str) -> str:
    return MONTHS_RU.get(abbr, abbr) if lang_ui == "ru" else abbr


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
        public_repos = [r for r in repos if not r.get("private", False)]
        own_repos = [r for r in public_repos if not r.get("fork", False)]
        fork_repos = [r for r in public_repos if r.get("fork", False)]
        stars = sum(int(r.get("stargazers_count", 0)) for r in public_repos)
        forks = sum(int(r.get("forks_count", 0)) for r in public_repos)
        latest_repo = next(
            (r for r in public_repos if r["name"].lower() != USERNAME.lower()),
            public_repos[0] if public_repos else None,
        )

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

        now = dt.datetime.now(dt.timezone.utc)
        ytd_commits = 0
        ytd_prs = 0
        total_contrib = 0
        total_prs_merged = 0
        total_prs_open = 0
        monthly = [0] * 12
        month_labels = [(now.replace(day=1) - dt.timedelta(days=i * 30)).strftime("%b") for i in range(11, -1, -1)]
        weeks_data: list[list[dict]] = []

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
                        weeks { contributionDays { date contributionCount } }
                      }
                    }
                    pullRequests(first: 100) {
                      nodes { state repository { isPrivate } }
                    }
                  }
                }
                """
                data = gh_graphql(gql, {"login": USERNAME}, token)
                cc = data["user"]["contributionsCollection"]
                ytd_commits = int(cc["totalCommitContributions"])
                ytd_prs = int(cc["totalPullRequestContributions"])
                total_contrib = int(cc["contributionCalendar"]["totalContributions"])
                weeks_data = [
                    [
                        {"date": d["date"], "count": int(d["contributionCount"])}
                        for d in w["contributionDays"]
                    ]
                    for w in cc["contributionCalendar"]["weeks"]
                ]
                pub_prs = [
                    p for p in data["user"]["pullRequests"]["nodes"]
                    if p.get("repository") and not p["repository"].get("isPrivate", True)
                ]
                total_prs_merged = sum(1 for p in pub_prs if p["state"] == "MERGED")
                total_prs_open = sum(1 for p in pub_prs if p["state"] == "OPEN")

                buckets: dict[str, int] = {}
                for w in weeks_data:
                    for d in w:
                        ym = d["date"][:7]
                        buckets[ym] = buckets.get(ym, 0) + d["count"]
                keys = sorted(buckets.keys())[-12:]
                if keys:
                    monthly = [buckets[k] for k in keys]
                    month_labels = [dt.datetime.strptime(k, "%Y-%m").strftime("%b") for k in keys]
            except Exception as e:
                print(f"[warn] GraphQL partial fallback: {e}", file=sys.stderr)

        created_year = int((user.get("created_at") or "2017-01-01")[:4])
        stats = {
            "username": USERNAME,
            "name": user.get("name") or "Egor Balakin",
            "created_at": (user.get("created_at") or "2017-03-22")[:10],
            "age_years": max(1, now.year - created_year),
            "public_repos": len(public_repos),
            "own_repos": len(own_repos),
            "fork_repos": len(fork_repos),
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
            "weeks": weeks_data,
            "repos": repo_meta,
            "updated_at": now.strftime("%Y-%m-%d"),
        }
        DATA.mkdir(parents=True, exist_ok=True)
        stats_cache.write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
        return stats
    except Exception as e:
        print(f"[warn] Live fetch failed ({e}), using cache.", file=sys.stderr)
        if stats_cache.exists():
            return json.loads(stats_cache.read_text(encoding="utf-8"))
        raise


def section_header(num: str, label: str, theme_name: str, right_text: str = "") -> str:
    """Crisp Swiss flush-left section label bar (zero Markdown code pills, 1200px rail)."""
    t = THEMES[theme_name]
    right = (
        f'<text x="1200" y="18" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" fill="{t["ink3"]}" letter-spacing="0.8">{esc(right_text)}</text>'
        if right_text else ""
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 28" width="100%" role="img" aria-label="{esc(num + ' ' + label)}">
  <rect x="0" y="0" width="1200" height="28" fill="{t['bg']}"/>
  <rect x="0" y="11" width="6" height="6" fill="{t['accent']}"/>
  <text x="16" y="18" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t['ink2']}" letter-spacing="1.4">{esc(num)}  /  {esc(label)}</text>
  {right}
</svg>'''


def solve_burgers_1d(nx: int = 180, total_steps: int = 720, snapshots: int = 14, nu: float = 0.0085):
    """Real explicit finite-difference integration of 1D viscous Burgers equation:
    du/dt + u * du/dx = nu * d2u/dx2 on periodic [0, 1].
    Initial condition steepens cleanly into a sharp viscous shock front.
    """
    dx = 1.0 / nx
    dt_step = 0.00048
    u = [math.sin(2.0 * math.pi * i / nx) + 0.22 * math.sin(4.0 * math.pi * i / nx) for i in range(nx)]
    out = [u[:]]
    snap_every = max(1, total_steps // (snapshots - 1))

    for step in range(1, total_steps + 1):
        u_new = [0.0] * nx
        for i in range(nx):
            im = (i - 1) % nx
            ip = (i + 1) % nx
            adv = u[i] * (u[i] - u[im]) / dx if u[i] >= 0 else u[i] * (u[ip] - u[i]) / dx
            diff = nu * (u[ip] - 2.0 * u[i] + u[im]) / (dx * dx)
            u_new[i] = u[i] + dt_step * (-adv + diff)
        u = u_new
        if step % snap_every == 0 and len(out) < snapshots:
            out.append(u[:])
    return out


def build_hero(theme_name: str, lang_ui: str = "en") -> str:
    t = THEMES[theme_name]
    snapshots = solve_burgers_1d()

    # Right column spans strictly x=628..1200 (28px gutter from master x=600 axis)
    x0, x1 = 628.0, 1200.0
    # Compute global min/max so ALL curves fit cleanly inside y=[72, 276]
    max_abs = max(max(abs(v) for v in prof) for prof in snapshots) or 1.0
    y_top, y_bot = 98.0, 250.0
    amp = 24.0  # Max vertical excursion strictly <= 24px -> bounds [74, 274] inside [60, 294]
    n_snap = len(snapshots)

    ridge_svg = []
    for idx, prof in enumerate(snapshots):
        frac = idx / max(1, n_snap - 1)
        base_y = y_top + frac * (y_bot - y_top)
        pts = []
        for i, val in enumerate(prof):
            px = x0 + (i / (len(prof) - 1)) * (x1 - x0)
            py = base_y - (val / max_abs) * amp
            pts.append(f"{px:.1f},{py:.1f}")
        d_line = "M" + " L".join(pts)
        # Occluding fill extends well below trough so back curves never bleed through
        fill_bot = base_y + amp + 24.0
        d_fill = f"M{x0:.1f},{fill_bot:.1f} L" + " L".join(pts) + f" L{x1:.1f},{fill_bot:.1f} Z"
        is_last = idx == n_snap - 1
        stroke = t["accent"] if is_last else (t["ink"] if idx >= n_snap - 3 else t["ink3"])
        sw = "2.1" if is_last else ("1.15" if idx >= n_snap - 3 else "0.95")
        op = "1" if is_last else f"{(0.42 if theme_name == 'dark' else 0.48) + 0.44 * frac:.2f}"
        ridge_svg.append(f'<path d="{d_fill}" fill="{t["bg"]}" stroke="none"/>')
        ridge_svg.append(f'<path d="{d_line}" fill="none" stroke="{stroke}" stroke-width="{sw}" opacity="{op}" stroke-linejoin="round"/>')

    if lang_ui == "en":
        eyebrow = "INDEX  /  00"
        subtitle = "AI / MCP tooling, scientific ML, embedded &amp; backend systems."
        meta_line = "GITHUB.COM/NOJATIJ  ·  PUBLIC INDEX  ·  EST. 2017"
        fig_lbl = "FIG. 01 — BURGERS 1D"
        slices_lbl = "ν = 0.0085  ·  14 time slices"
        front_lbl = "t → shock front"
    else:
        eyebrow = "ИНДЕКС  /  00"
        subtitle = "AI / MCP-инструменты, научный ML, embedded и бэкенд-системы."
        meta_line = "GITHUB.COM/NOJATIJ  ·  ПУБЛИЧНЫЙ ИНДЕКС  ·  С 2017"
        fig_lbl = "РИС. 01 — БЮРГЕРС 1D"
        slices_lbl = "ν = 0.0085  ·  14 шагов по t"
        front_lbl = "t → фронт волны"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 340" width="100%" role="img" aria-label="Egor Balakin — Nojatij">
  <defs>
    <clipPath id="burgers-clip-{theme_name}">
      <rect x="626" y="56" width="576" height="238"/>
    </clipPath>
  </defs>
  <rect x="0" y="0" width="1200" height="340" fill="{t['bg']}"/>

  <!-- Strict full-width structural rules -->
  <line x1="0" y1="1" x2="1200" y2="1" stroke="{t['rule_strong']}" stroke-width="1.2"/>
  <line x1="0" y1="339" x2="1200" y2="339" stroke="{t['rule']}" stroke-width="1"/>

  <!-- Shared master 50/50 vertical axis (x=600, 28px symmetric gutters) -->
  <line x1="600" y1="28" x2="600" y2="314" stroke="{t['rule']}" stroke-width="1"/>

  <!-- Left Column: Swiss Display Typography -->
  <g>
    <rect x="0" y="34" width="7" height="7" fill="{t['accent']}"/>
    <text x="16" y="41.5" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t['ink2']}" letter-spacing="1.4">{eyebrow}</text>

    <text x="0" y="130" font-family="{FONT_SANS}" font-size="74" font-weight="700" letter-spacing="-1.8" fill="{t['ink']}">Egor</text>
    <text x="0" y="200" font-family="{FONT_SANS}" font-size="74" font-weight="700" letter-spacing="-1.8" fill="{t['ink']}">Balakin</text>

    <text x="1" y="246" font-family="{FONT_SANS}" font-size="18" font-weight="400" fill="{t['ink2']}" letter-spacing="-0.1">{subtitle}</text>

    <line x1="0" y1="296" x2="572" y2="296" stroke="{t['rule']}" stroke-width="1"/>
    <text x="0" y="317" font-family="{FONT_MONO}" font-size="10.5" fill="{t['ink3']}" letter-spacing="0.9">{meta_line}</text>
  </g>

  <!-- Right Column: Real 1D Viscous Burgers Equation Evolution Plate (x=628..1200) -->
  <g>
    <text x="628" y="41.5" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t['ink2']}" letter-spacing="1.2">{fig_lbl}</text>
    <text x="1200" y="41.5" text-anchor="end" font-family="{FONT_MONO}" font-size="10.8" fill="{t['ink3']}">∂u/∂t + u·∂u/∂x = ν·∂²u/∂x²</text>

    <g clip-path="url(#burgers-clip-{theme_name})">
      {''.join(ridge_svg)}
    </g>

    <line x1="628" y1="296" x2="1200" y2="296" stroke="{t['rule']}" stroke-width="1"/>
    <text x="628" y="317" font-family="{FONT_MONO}" font-size="10.2" fill="{t['ink3']}">x ∈ [0, 1]</text>
    <text x="914" y="317" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.2" fill="{t['ink3']}">{slices_lbl}</text>
    <text x="1200" y="317" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" fill="{t['accent']}" font-weight="600">{front_lbl}</text>
  </g>
</svg>'''


def build_ledger(stats: dict, theme_name: str, lang_ui: str = "en") -> str:
    """Swiss editorial activity sheet — 1200px rail, built-in section header, zero clipping."""
    t = THEMES[theme_name]

    raw_langs = stats.get("lang_bytes", {})
    code_langs = {k: v for k, v in raw_langs.items() if k != "Jupyter Notebook"}
    lang_bytes = code_langs if code_langs else raw_langs
    total_b = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:5]

    shades = [t["accent"], t["bar_hi"], t["bar_mid"], t["bar_lo"], t["bar_dim"]]
    bar_w = 572.0  # Aligns cleanly x=0..572 matching hero left column guide!
    bx = 0.0
    segs = []
    legend = []
    for i, (lang, b) in enumerate(top_langs):
        pct = (b / total_b) * 100.0
        sw = max(4.0, (b / total_b) * bar_w)
        col = shades[min(i, len(shades) - 1)]
        segs.append(f'<rect x="{bx:.1f}" y="0" width="{max(2.0, sw - 2.0):.1f}" height="10" fill="{col}"/>')
        bx += sw
        # Crisp 2-column tabular legend (3 rows left, 2 rows right) — zero ambiguous Gestalt spacing!
        col_i = 0 if i < 3 else 1
        row_i = i if i < 3 else i - 3
        lx = col_i * 300
        ly = 34 + row_i * 25
        legend.append(
            f'<rect x="{lx}" y="{ly-7.5}" width="8" height="8" fill="{col}"/>'
            f'<text x="{lx+16}" y="{ly}" font-family="{FONT_MONO}" font-size="12" fill="{t["ink"]}">{esc(lang)}</text>'
            f'<text x="{lx+272}" y="{ly}" text-anchor="end" font-family="{FONT_MONO}" font-size="12" fill="{t["ink2"]}">{pct:.1f}%</text>'
        )

    # 12-month bar chart aligned strictly x=628..1200 (width 572, symmetric 28px gutter from x=600)
    monthly = stats.get("monthly") or [0] * 12
    labels = stats.get("month_labels") or [""] * 12
    m_max = max(max(monthly), 1)
    peak_idx = monthly.index(max(monthly))
    cw = 572.0
    ch = 68.0
    slot = cw / len(monthly)
    bars = []
    for i, val in enumerate(monthly):
        x = i * slot + 6
        bw = slot - 12
        bh = 2.0 if val == 0 else max(6.0, (val / m_max) * (ch - 18))
        y = ch - bh
        is_peak = i == peak_idx and val > 0
        col = t["accent"] if is_peak else (t["bar_hi"] if val > 0 else t["bar_bg"])
        bars.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}"/>')
        if val > 0:
            bars.append(f'<text x="{x + bw/2:.1f}" y="{y - 6:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" fill="{t["ink2"]}">{val}</text>')
        lbl = loc_month(labels[i], lang_ui)
        lcol = t["ink"] if is_peak else t["ink3"]
        lwt = "700" if is_peak else "400"
        bars.append(f'<text x="{x + bw/2:.1f}" y="{ch + 18:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="{lwt}" fill="{lcol}">{esc(lbl)}</text>')

    own_n = int(stats.get("own_repos", stats["public_repos"]))
    fork_n = int(stats.get("fork_repos", 0))
    n_langs = len(code_langs) if code_langs else len(raw_langs)

    if lang_ui == "en":
        sec_lbl = "01  /  ACTIVITY LEDGER"
        kpis = [
            ("ACCOUNT AGE", f"{stats['age_years']}y", f"since {stats['created_at'][:4]}"),
            ("PUBLIC REPOS", f"{stats['public_repos']}", f"{own_n} original · {fork_n} forks"),
            ("CONTRIBUTIONS", f"{stats['total_contrib']}", f"{stats['ytd_commits']} commits (ytd)"),
            ("OPEN-SOURCE PRs", f"{stats['prs_merged'] + stats['prs_open']}", f"{stats['prs_merged']} merged · {stats['prs_open']} open"),
        ]
        lang_hdr = "CODE LANGUAGES"
        act_hdr = "12-MONTH ACTIVITY"
        foot_l = f"LATEST PUSH: {stats['latest_repo']} ({stats['latest_push']})   ·   {n_langs} CODE LANGUAGES (OWN REPOS)"
        foot_r = f"SNAPSHOT {stats['updated_at']}"
    else:
        sec_lbl = "01  /  АКТИВНОСТЬ"
        kpis = [
            ("НА GITHUB", f"{stats['age_years']}г", f"с {stats['created_at'][:4]} года"),
            ("ПУБЛИЧНЫХ РЕПО", f"{stats['public_repos']}", f"своих: {own_n} · форков: {fork_n}"),
            ("КОНТРИБУЦИЙ", f"{stats['total_contrib']}", f"{stats['ytd_commits']} коммитов за год"),
            ("OPEN-SOURCE PR", f"{stats['prs_merged'] + stats['prs_open']}", f"{stats['prs_merged']} принят · {stats['prs_open']} открыто"),
        ]
        lang_hdr = "ЯЗЫКИ КОДА"
        act_hdr = "АКТИВНОСТЬ ЗА 12 МЕСЯЦЕВ"
        foot_l = f"ПОСЛЕДНИЙ PUSH: {stats['latest_repo']} ({stats['latest_push']})   ·   {n_langs} ЯЗЫКОВ КОДА (СВОИ РЕПО)"
        foot_r = f"СРЕЗ {stats['updated_at']}"

    kpi_svg = []
    for i, (label, big, sub) in enumerate(kpis):
        x = i * 300
        if i > 0:
            kpi_svg.append(f'<line x1="{x}" y1="0" x2="{x}" y2="112" stroke="{t["rule"]}" stroke-width="1"/>')
        px = x + (0 if i == 0 else 28)
        # All 4 numerals strictly solid ink — zero inverted vermilion hierarchy on smallest count!
        kpi_svg.append(
            f'<text x="{px}" y="22" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="{t["ink3"]}" letter-spacing="1.2">{esc(label)}</text>'
            f'<text x="{px}" y="76" font-family="{FONT_SANS}" font-size="50" font-weight="700" letter-spacing="-1.6" fill="{t["ink"]}">{esc(big)}</text>'
            f'<text x="{px}" y="100" font-family="{FONT_MONO}" font-size="11" fill="{t["ink2"]}">{esc(sub)}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 364" width="100%" role="img" aria-label="Public GitHub activity ledger">
  <rect x="0" y="0" width="1200" height="364" fill="{t['bg']}"/>

  <!-- Built-in Swiss section header -->
  <rect x="0" y="7" width="6" height="6" fill="{t['accent']}"/>
  <text x="16" y="14" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t['ink2']}" letter-spacing="1.4">{sec_lbl}</text>

  <!-- Top KPI Band -->
  <line x1="0" y1="30" x2="1200" y2="30" stroke="{t['rule_strong']}" stroke-width="1.2"/>
  <g transform="translate(0, 44)">
    {''.join(kpi_svg)}
  </g>
  <line x1="0" y1="170" x2="1200" y2="170" stroke="{t['rule']}" stroke-width="1"/>

  <!-- Bottom Split locked to master x=600 axis: Left (0..572) | Divider (600) | Right (628..1200) -->
  <g transform="translate(0, 198)">
    <text x="0" y="0" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="{t['ink3']}" letter-spacing="1.2">{esc(lang_hdr)}</text>
    <g transform="translate(0, 18)">
      {''.join(segs)}
      <g transform="translate(0, 14)">
        {''.join(legend)}
      </g>
    </g>
  </g>

  <line x1="600" y1="170" x2="600" y2="324" stroke="{t['rule']}" stroke-width="1"/>

  <g transform="translate(628, 198)">
    <text x="0" y="0" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="{t['ink3']}" letter-spacing="1.2">{esc(act_hdr)}</text>
    <g transform="translate(0, 14)">
      {''.join(bars)}
      <line x1="0" y1="{ch}" x2="{cw}" y2="{ch}" stroke="{t['rule_strong']}" stroke-width="1"/>
    </g>
  </g>

  <!-- Bottom rule with generous label clearance (y=298 labels vs y=324 rule!) -->
  <line x1="0" y1="324" x2="1200" y2="324" stroke="{t['rule']}" stroke-width="1"/>
  <text x="0" y="346" font-family="{FONT_MONO}" font-size="10.2" fill="{t['ink3']}" letter-spacing="0.5">{esc(foot_l)}</text>
  <text x="1200" y="346" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" fill="{t['ink3']}" letter-spacing="0.5">{esc(foot_r)}</text>
</svg>'''


# Ordered intentionally: real PDE work matching Fig. 01 leads, followed by active upstream PRs & product/backend work.
PROJECTS = [
    {
        "num": "01",
        "slug": "data_driven_project",
        "title": "data_driven_project",
        "role_en": "Jupyter · PyTorch",
        "role_ru": "Jupyter · PyTorch",
        "desc_en": "PDE discovery and dynamics forecasting on PDEBench (1D Burgers, Advection) via DMD and SINDy.",
        "desc_ru": "Идентификация УРЧП и прогноз динамики на PDEBench (1D Burgers, Advection) через DMD и SINDy.",
    },
    {
        "num": "02",
        "slug": "academic-humanizer-ru",
        "title": "academic-humanizer-ru",
        "role_en": "Python · PR #1 merged",
        "role_ru": "Python · PR #1 принят",
        "desc_en": "Offline Russian/English academic editing toolkit (DOCX/OMML, LaTeX, Markdown) with Fact Lock.",
        "desc_ru": "Офлайн-редактура научных текстов RU/EN (DOCX/OMML, LaTeX, Markdown) с Fact Lock.",
    },
    {
        "num": "03",
        "slug": "anycubic-slicer-mcp",
        "title": "anycubic-slicer-mcp",
        "role_en": "Python · PR #2 open",
        "role_ru": "Python · PR #2 открыт",
        "desc_en": "MCP server for slicing, inspecting and previewing prints in Anycubic Slicer Next (MCP 1.x / 2.x).",
        "desc_ru": "MCP-сервер для слайсинга и превью 3D-печати в Anycubic Slicer Next (MCP 1.x / 2.x).",
    },
    {
        "num": "04",
        "slug": "res_sim_project",
        "title": "res_sim_project",
        "role_en": "Jupyter · PyKrige",
        "role_ru": "Jupyter · PyKrige",
        "desc_en": "Reservoir geostatistics and kriging across UNISIM-I-M, COSTA production data and SPE10-style cases.",
        "desc_ru": "Геостатистика и кригинг для пластов: UNISIM-I-M, данные COSTA и бенчмарк в стиле SPE10.",
    },
    {
        "num": "05",
        "slug": "WatchdripService",
        "title": "WatchdripService",
        "role_en": "JS · ZeppOS · 1 fork",
        "role_ru": "JS · ZeppOS · 1 форк",
        "desc_en": "Background glucose data service, shortcut card and watch widget for ZeppOS 3+ wearables.",
        "desc_ru": "Фоновый сервис и виджет данных глюкозы для часов на ZeppOS 3+.",
    },
    {
        "num": "06",
        "slug": "user-segmentation-service",
        "title": "user-segmentation-service",
        "role_en": "Go · PostgreSQL",
        "role_ru": "Go · PostgreSQL",
        "desc_en": "REST service for user segmentation with Gin, GORM, tests and Docker Compose.",
        "desc_ru": "REST-сервис сегментации пользователей: Gin, GORM, тесты и Docker Compose.",
    },
]


def build_project_row(proj: dict, repo_info: dict, theme_name: str, lang_ui: str) -> str:
    """Strict tabular Swiss index row: [0..36] idx | [48..840] title+desc | [860..1085] role | [1152] year | [1200] arrow."""
    t = THEMES[theme_name]
    desc = proj["desc_en"] if lang_ui == "en" else proj["desc_ru"]
    role = proj["role_en"] if lang_ui == "en" else proj["role_ru"]
    year = repo_info.get("pushed_at", "")[:4] or "2026"
    top_line = f'<line x1="0" y1="0.6" x2="1200" y2="0.6" stroke="{t["rule_strong"]}" stroke-width="1.2"/>' if proj["num"] == "01" else ""

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 76" width="100%" role="img" aria-label="{esc(proj['title'])}">
  <rect x="0" y="0" width="1200" height="76" fill="{t['bg']}"/>
  {top_line}
  <text x="0" y="34" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{t['ink3']}">{esc(proj['num'])}</text>
  <text x="48" y="35" font-family="{FONT_SANS}" font-size="19.5" font-weight="600" letter-spacing="-0.25" fill="{t['ink']}">{esc(proj['title'])}</text>
  <text x="48" y="57" font-family="{FONT_SANS}" font-size="13.5" fill="{t['ink2']}">{esc(desc)}</text>
  <text x="1084" y="35" text-anchor="end" font-family="{FONT_MONO}" font-size="11.5" fill="{t['ink2']}">{esc(role)}</text>
  <text x="1156" y="35" text-anchor="end" font-family="{FONT_MONO}" font-size="11.5" fill="{t['ink3']}">{esc(year)}</text>
  <text x="1200" y="36" text-anchor="end" font-family="{FONT_SANS}" font-size="18.5" fill="{t['ink2']}">↗</text>
  <line x1="0" y1="75" x2="1200" y2="75" stroke="{t['rule']}" stroke-width="1"/>
</svg>'''


def build_contrib_matrix(stats: dict, theme_name: str, lang_ui: str = "en") -> str:
    """Custom Swiss 52-week monochrome + single-vermilion contribution matrix SVG."""
    t = THEMES[theme_name]
    weeks = stats.get("weeks") or []
    if not weeks:
        # Fallback placeholder grid if offline without cache
        weeks = [[{"date": "", "count": 0} for _ in range(7)] for _ in range(52)]
    weeks = weeks[-53:]
    n_weeks = len(weeks)
    max_c = max((d["count"] for w in weeks for d in w), default=0)

    # Fit seamlessly across x=0..1200 with generous crisp cells
    gap = 4.0
    cell = (1200.0 - gap * (n_weeks - 1)) / n_weeks
    ox, oy = 0.0, 68.0
    grid_h = cell * 7 + gap * 6

    def color_for(c: int) -> str:
        if c <= 0:
            return t["c0"]
        if max_c >= 4 and c == max_c:
            return t["c4"]
        ratio = c / max(1, max_c)
        if ratio < 0.25:
            return t["c1"]
        if ratio < 0.55:
            return t["c2"]
        return t["c3"]

    rects = []
    month_marks = []
    prev_m = ""
    last_lbl_x = -999.0
    active_days = 0
    for wi, w in enumerate(weeks):
        x = ox + wi * (cell + gap)
        if w and w[0].get("date"):
            ym = w[0]["date"][:7]
            if ym != prev_m:
                prev_m = ym
                # Skip partial first-week month if the next week starts a new month (avoids "Dec Jan" collision)
                next_ym = weeks[wi + 1][0]["date"][:7] if (wi + 1 < n_weeks and weeks[wi + 1] and weeks[wi + 1][0].get("date")) else ym
                if (x - last_lbl_x >= 46.0) and not (wi == 0 and next_ym != ym) and (wi < n_weeks - 1):
                    m_en = dt.datetime.strptime(ym, "%Y-%m").strftime("%b")
                    month_marks.append(f'<text x="{x:.1f}" y="{oy - 10:.1f}" font-family="{FONT_MONO}" font-size="10.2" fill="{t["ink3"]}">{esc(loc_month(m_en, lang_ui))}</text>')
                    last_lbl_x = x
        for di, d in enumerate(w):
            y = oy + di * (cell + gap)
            c = d["count"]
            if c > 0:
                active_days += 1
            rects.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.1f}" height="{cell:.1f}" fill="{color_for(c)}"/>')

    total_h = int(oy + grid_h + 44)
    sec_lbl = "03  /  CONTRIBUTION FIELD" if lang_ui == "en" else "03  /  ПОЛЕ КОНТРИБУЦИЙ"
    summary_l = (
        f"{stats.get('total_contrib', 0)} contributions  ·  {active_days} active days  ·  peak day: {max_c}"
        if lang_ui == "en"
        else f"{stats.get('total_contrib', 0)} контрибуций  ·  {active_days} активных дней  ·  пик: {max_c}"
    )
    less_lbl = "LESS" if lang_ui == "en" else "МЕНЬШЕ"
    more_lbl = "PEAK" if lang_ui == "en" else "ПИК"

    swatches = [t["c0"], t["c1"], t["c2"], t["c3"], t["c4"]]
    leg_x = 1200 - (len(swatches) * 14) - 42
    sw_svg = [f'<text x="{leg_x - 8}" y="{oy + grid_h + 25:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="9.8" fill="{t["ink3"]}">{less_lbl}</text>']
    for i, col in enumerate(swatches):
        sw_svg.append(f'<rect x="{leg_x + i*14:.1f}" y="{oy + grid_h + 16:.1f}" width="10" height="10" fill="{col}"/>')
    sw_svg.append(f'<text x="1200" y="{oy + grid_h + 25:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="9.8" fill="{t["ink3"]}">{more_lbl}</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {total_h}" width="100%" role="img" aria-label="52-week contribution field">
  <rect x="0" y="0" width="1200" height="{total_h}" fill="{t['bg']}"/>

  <rect x="0" y="7" width="6" height="6" fill="{t['accent']}"/>
  <text x="16" y="14" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="{t['ink2']}" letter-spacing="1.4">{sec_lbl}</text>
  <line x1="0" y1="30" x2="1200" y2="30" stroke="{t['rule_strong']}" stroke-width="1.2"/>

  {''.join(month_marks)}
  {''.join(rects)}

  <line x1="0" y1="{oy + grid_h + 8:.1f}" x2="1200" y2="{oy + grid_h + 8:.1f}" stroke="{t['rule']}" stroke-width="1"/>
  <text x="0" y="{oy + grid_h + 26:.1f}" font-family="{FONT_MONO}" font-size="10.2" fill="{t['ink3']}">{esc(summary_l)}</text>
  {''.join(sw_svg)}
</svg>'''


def build_footer(theme_name: str, lang_ui: str = "en") -> str:
    t = THEMES[theme_name]
    right = "Updated daily via GitHub Actions" if lang_ui == "en" else "Обновляется ежедневно через GitHub Actions"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 44" width="100%">
  <rect x="0" y="0" width="1200" height="44" fill="{t['bg']}"/>
  <line x1="0" y1="1" x2="1200" y2="1" stroke="{t['rule_strong']}" stroke-width="1"/>
  <rect x="0" y="20" width="6" height="6" fill="{t['accent']}"/>
  <text x="16" y="27" font-family="{FONT_MONO}" font-size="10.8" fill="{t['ink2']}" letter-spacing="0.8">NOJATIJ  /  EGOR BALAKIN</text>
  <text x="1200" y="27" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" fill="{t['ink3']}">{right}</text>
</svg>'''


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)

    stats = fetch_public_stats()

    for theme_name in ("dark", "light"):
        for lang_ui in ("en", "ru"):
            sfx = "" if lang_ui == "en" else "-ru"
            (ASSETS / f"hero{sfx}-{theme_name}.svg").write_text(build_hero(theme_name, lang_ui), encoding="utf-8")
            (ASSETS / f"ledger{sfx}-{theme_name}.svg").write_text(build_ledger(stats, theme_name, lang_ui), encoding="utf-8")
            (ASSETS / f"contrib{sfx}-{theme_name}.svg").write_text(build_contrib_matrix(stats, theme_name, lang_ui), encoding="utf-8")
            (ASSETS / f"footer{sfx}-{theme_name}.svg").write_text(build_footer(theme_name, lang_ui), encoding="utf-8")
            (ASSETS / f"sec-work{sfx}-{theme_name}.svg").write_text(
                section_header("02", "SELECTED WORK" if lang_ui == "en" else "ИЗБРАННЫЕ ПРОЕКТЫ", theme_name, "CLICK ANY ROW" if lang_ui == "en" else "КЛИК ПО СТРОКЕ"),
                encoding="utf-8",
            )
            (ASSETS / f"sec-play{sfx}-{theme_name}.svg").write_text(
                section_header("04", "INTERACTIVE — PLAY" if lang_ui == "en" else "ИНТЕРАКТИВ — ИГРА", theme_name, "CLICK A SQUARE" if lang_ui == "en" else "КЛИК ПО КЛЕТКЕ"),
                encoding="utf-8",
            )
            (ASSETS / f"sec-appendix{sfx}-{theme_name}.svg").write_text(
                section_header("05", "APPENDIX" if lang_ui == "en" else "ПРИЛОЖЕНИЕ", theme_name),
                encoding="utf-8",
            )
            for proj in PROJECTS:
                rinfo = stats.get("repos", {}).get(proj["slug"], {})
                (ASSETS / f"row-{proj['slug']}{sfx}-{theme_name}.svg").write_text(
                    build_project_row(proj, rinfo, theme_name, lang_ui),
                    encoding="utf-8",
                )

    print(f"Generated Iter-2 Swiss editorial SVGs in {ASSETS} (public_repos={stats['public_repos']}, total_contrib={stats['total_contrib']})")


if __name__ == "__main__":
    main()
