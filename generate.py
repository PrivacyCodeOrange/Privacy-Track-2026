import json
import os
import subprocess
from datetime import datetime
from pathlib import Path


DATA_JSON_INPUT = "data.json"
TEMPLATE_PATH = "template.md"
README_PATH = "README.md"
README_MEATADA_PATH = Path(".github/readme-source.json")


def get_source_commit() -> str:
    # GitHub Actions provides the commit SHA through GITHUB_SHA.
    commit = os.getenv("GITHUB_SHA")

    if commit:
        return commit

    # Otherwise, use the current local Git commit.
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        text=True
    ).strip()


def update_source_metadata():
    metadata = {
        "commit": get_source_commit(),
        "generated_at": datetime.now().astimezone().isoformat()
    }

    README_MEATADA_PATH.parent.mkdir(parents=True, exist_ok=True)
    README_MEATADA_PATH.write_text(json.dumps(metadata, indent=4), encoding="utf-8")


def load_users(filepath: str) -> list:
    with open(filepath, "r", encoding="utf-8") as file:
        return json.load(file)


def calculate_scores(players: list) -> list:
    leaderboard = []

    for player in players:
        score = sum(
            event["points"]
            for event in player.get("events", [])
            if event["type"] in ("quiz", "pr", "review")
        )

        leaderboard.append({
            "name": player["name"],
            "score": score
        })

    leaderboard.sort(key=lambda player: player["score"], reverse=True)

    return leaderboard


def generate_leaderboard_markdown(leaderboard: list) -> str:
    rows = []

    for rank, player in enumerate(leaderboard, start=1):
        rows.append(
            f"| {rank} | {player['name']} | {player['score']} |"
        )

    return "\n".join(rows)


def generate_contributions_markdown(players: list) -> str:
    contributions = []

    for player in players:
        for event in filter(lambda e: e["type"] in ("pr", "review"), player["events"]):
            contribution_event = { "name": player["name"] }
            contribution_event.update(event)
            
            contributions.append(contribution_event)

    # Sort newest first.
    contributions.sort(
        key=lambda item: datetime.strptime(
            item["date"], "%d.%m.%Y"
        ),
        reverse=True
    )

    rows = []

    for contribution in contributions:
        contributor = f"@{contribution["github_username"]}"

        status = None
        if contribution["type"] == "pr":
            event_type = "PR"

            status = contribution["status"].capitalize()

            if contribution["status"] == "merged":
                merge_date = contribution["merge_date"]
                status += f" - {merge_date}"
        else:
            event_type = "Review"
            status = contribution["status"].capitalize()

        rows.append(
            f"| {contributor} "
            f"| {event_type} "
            f"| {contribution['date']} "
            f"| {status} "
            f"| [View]({contribution['url']}) |"
        )

    return "\n".join(rows)


def generate_markdown(players: list, template_path: str) -> str:
    leaderboard = calculate_scores(players)

    leaderboard_markdown = generate_leaderboard_markdown(
        leaderboard
    )

    contributions_markdown = generate_contributions_markdown(
        players
    )

    template = None
    with open(template_path, "r", encoding="utf-8") as file:
        template = file.read()

    replacements = {
        "{{ last_updated }}": datetime.now().strftime("%Y.%m.%d"),
        "{{ leaderboard }}": leaderboard_markdown,
        "{{ contributions }}": contributions_markdown
    }

    for placeholder, value in replacements.items():
        template = template.replace(placeholder, value)

    return template


def main():
    players = load_users(DATA_JSON_INPUT)

    markdown = generate_markdown(players, TEMPLATE_PATH)

    with open(README_PATH, "w", encoding="utf-8") as file:
        file.write(markdown)

    update_source_metadata()

    print(f"{README_PATH} generated successfully!")


if __name__ == "__main__":
    main()
