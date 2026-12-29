"""Send test questions to the real agent and print a score."""

import json
import os
import tempfile
import time
from collections import defaultdict
from pathlib import Path

# Set these before importing the app, so shopease and Gmail are never used
os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/evaluation.db"
os.environ["SMTP_EMAIL"] = ""

from app.agents.support_agent import run_agent
from app.database import Base, engine
from scripts.load_seed_data import load

QUESTIONS_FILE = Path("data/processed/evaluation_questions.json")
CUSTOMER_ID = 5
WAIT_SECONDS = 10  # stay within Gemini's request limit


def get_tools_used(question: str) -> list[str]:
    messages = run_agent(CUSTOMER_ID, [{"role": "user", "content": question}])
    return [call["name"] for message in messages for call in getattr(message, "tool_calls", [])]


def evaluate():
    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    results = defaultdict(list)  # category -> True or False for each question
    errors = 0

    for number, item in enumerate(questions, start=1):
        if number > 1:
            time.sleep(WAIT_SECONDS)
        try:
            tools_used = get_tools_used(item["question"])
        except Exception as error:
            print(f"ERROR  {item['question']}\n       {error}")
            errors += 1
            continue

        if item["expected_tool"] is None:
            passed = not tools_used  # the agent should reply without using a tool
        else:
            passed = item["expected_tool"] in tools_used
        results[item["category"]].append(passed)
        print(f"{'PASS' if passed else 'FAIL'}   {item['question']}")
        print(f"       expected: {item['expected_tool']}, used: {tools_used}")

    print()
    for category, passes in results.items():
        print(f"{category}: {sum(passes)} / {len(passes)}")

    all_passes = [passed for passes in results.values() for passed in passes]
    print(f"\nScore: {sum(all_passes)} / {len(all_passes)}")
    if errors:
        print(f"Not scored because of errors: {errors}")


if __name__ == "__main__":
    Base.metadata.create_all(engine)
    load()
    evaluate()
