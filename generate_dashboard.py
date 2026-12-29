import os
import json
import math
import urllib.request
from datetime import datetime, timedelta, timezone

USERNAME = "vishaljaganathan"
TOKEN = os.environ["METRICS_TOKEN"]
IST = timezone(timedelta(hours=5, minutes=30))

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    followers { totalCount }
    repositories(ownerAffiliations: [OWNER, COLLABORATOR], first: 100, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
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
  }
}
"""

def fetch_github_data():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}).encode(),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "Custom-GitHub-Dashboard",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())["data"]["user"]

def calc_streaks(days):
    today_str = datetime.now(IST).strftime("%Y-%m-%d")
    longest = current = run = 0
    for d in days:
        if d["contributionCount"] > 0:
            run += 1
            longest = max(longest, run)
        else
