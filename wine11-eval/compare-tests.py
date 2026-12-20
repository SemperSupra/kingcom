"""Compare upstream test failures by source location and category."""
from collections import Counter
import json
from pathlib import Path
import re
import sys

def read(path):
    log = Path(path).read_text(errors="replace")
    code = int(Path(path + ".exit").read_text())
    summary = re.findall(r"(\d+) tests executed \((\d+) marked as todo, (\d+) as flaky, (\d+) (?:failures?|skips?)\), (\d+) skipped", log)
    if not summary or code not in (0, 1, 2, 3):
        raise SystemExit("Upstream suite did not complete")
    failures = Counter()
    for line in log.splitlines():
        m = re.search(r"([\w./-]+\.c):(\d+):\s*(Test failed:|Test succeeded inside todo block:)", line)
        if m:
            failures[(m.group(1), m.group(2), m.group(3))] += 1
    counts = tuple(map(int, summary[-1]))
    if counts[3] and not failures:
        raise SystemExit("Unclassified upstream failures")
    return code, counts, failures

a, sa, fa = read(sys.argv[1])
b, sb, fb = read(sys.argv[2])
added = fb - fa
removed = fa - fb
print(json.dumps({"baselineExit": a, "candidateExit": b, "baselineSummary": sa,
                  "candidateSummary": sb, "newLocations": list(added.elements()),
                  "removedLocations": list(removed.elements()),
                  "status": "new-failures" if added else
                      "baseline-failures-remain" if b else "suite-passed"}))
if added or b:
    raise SystemExit(1)
