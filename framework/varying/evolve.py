import subprocess
import sys
from pathlib import Path

from .forms import read_forms, write

ROOT = Path(__file__).resolve().parents[2]


def warn(words):
    print(words, file=sys.stderr)


class Evolve:
    def __init__(self, work, clock):
        self.work, self.clock = work, clock

    def run(self, words, text="", quiet=False):
        return subprocess.run(
            [ROOT / "evolve/evolve", *map(str, words)], input=text, text=True, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL if quiet else None, timeout=self.clock,
        ).stdout

    def answers(self, problem, questions, log=None, quiet=False):
        given = ["-l", log] if log else []
        said = read_forms(self.run(["session", "-p", problem, *given], "\n".join(map(write, questions)), quiet))
        if len(said) != len(questions):
            raise SystemExit(f"EVOLVE answered {len(said)} of {len(questions)} questions")
        return said

    def places(self, problem, depth, engines, log=None):
        said = self.answers(problem, [("ask", "parts", str(depth), engine) for engine in engines], log)
        wrong = [answer for answer in said if answer[0] != "parts"]
        if wrong:
            raise SystemExit("EVOLVE did not say what fits: " + write(wrong[0])[:300])
        return said

    def logs_for(self, problem, depth, engine, log=None):
        given = ["-l", log] if log else []
        said = self.run(["ask", "-p", problem, *given, "--budget", 1, "candidates", depth, write(engine)])
        return [term for answer in read_forms(said) for term in answer if term[0] == "log"]

    def a_log_for(self, problem, depth, engine, log=None):
        logs = self.logs_for(problem, depth, engine, log)
        if not logs:
            raise SystemExit("EVOLVE finds no log for the engine written out")
        return logs[0][1:]

    def standing(self, problem, logs):
        return set(self.answers(problem, [("ask", "standing", *logs)])[0][1:])

    def verdicts(self, problem, steps, *noes):
        return [self.verdict(answer, noes) for answer in self.answers(problem, [("do", step) for step in steps], quiet=True)]

    def verdict(self, answer, noes):
        if answer[0] == "done":
            return True
        return False if answer[0] == "refused" and answer[2][0] in noes else None

    def helper(self, *words, text=""):
        call = 'set -euo pipefail; root=$1 work=$2; source "$root/framework/tools/logs"; shift 2; "$@"'
        done = subprocess.run(["bash", "-c", call, "bash", ROOT, self.work, *map(str, words)],
                              input=text, text=True, stdout=subprocess.PIPE, timeout=self.clock)
        return done.stdout if done.returncode == 0 else ""

    def keep(self, name, text):
        path = self.work / name
        path.write_text(text)
        return path
