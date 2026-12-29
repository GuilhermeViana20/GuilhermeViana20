"""Gera assets/stats.svg a partir da API GraphQL do GitHub (sem serviços de terceiros).

Uso: GITHUB_TOKEN=... python scripts/stats.py <usuario> <saida.svg>
"""
import json
import os
import sys
import urllib.request

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      totalCount
      nodes { stargazerCount }
    }
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar { totalContributions }
    }
  }
}
"""


def fetch(login: str, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def render(login: str, u: dict) -> str:
    cc = u["contributionsCollection"]
    stars = sum(n["stargazerCount"] for n in u["repositories"]["nodes"])
    items = [
        ("Contribuições", cc["contributionCalendar"]["totalContributions"], "últimos 12 meses", "#00F0FF"),
        ("Commits", cc["totalCommitContributions"] + cc["restrictedContributionsCount"], "no ano", "#7B2FF7"),
        ("Pull requests", u["pullRequests"]["totalCount"], "no total", "#FF00E5"),
        ("Repositórios", u["repositories"]["totalCount"], f"{stars} estrelas · {u['followers']['totalCount']} seguidores", "#3FB950"),
    ]
    w, h, pad, gap = 920, 176, 24, 16
    cw = (w - 2 * pad - 3 * gap) / 4
    cells = []
    for i, (label, value, sub, color) in enumerate(items):
        x = pad + i * (cw + gap)
        cells.append(f"""
    <g transform="translate({x:.1f} {pad})">
      <rect width="{cw:.1f}" height="{h - 2 * pad}" rx="14" fill="#FFFFFF" fill-opacity="0.04" stroke="#FFFFFF" stroke-opacity="0.09"/>
      <rect x="16" y="16" width="26" height="4" rx="2" fill="{color}"/>
      <text x="16" y="48" class="l">{label}</text>
      <text x="16" y="84" class="v" fill="{color}">{value:,}</text>
      <text x="16" y="104" class="s">{sub}</text>
    </g>""".replace(",", "."))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Estatísticas de {login}">
  <style>
    .l {{ font: 600 13px 'Segoe UI', Arial, sans-serif; fill: #8B949E; text-transform: uppercase; letter-spacing: 1px; }}
    .v {{ font: 800 34px 'Segoe UI', Arial, sans-serif; letter-spacing: -1px; }}
    .s {{ font: 500 12px 'Segoe UI', Arial, sans-serif; fill: #8B949E; }}
  </style>
  <rect width="{w}" height="{h}" rx="20" fill="#0D1117"/>
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="19" fill="none" stroke="#FFFFFF" stroke-opacity="0.10" stroke-width="2"/>
  {''.join(cells)}
</svg>
"""


if __name__ == "__main__":
    login, out = sys.argv[1], sys.argv[2]
    svg = render(login, fetch(login, os.environ["GITHUB_TOKEN"]))
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(svg)
