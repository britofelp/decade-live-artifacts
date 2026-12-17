# Deliverables

The four items the [brief](../docs/case/decade-ai-case.pdf) asks for, in its order.

| | Item | Where |
|---|---|---|
| 1 | The code and its README: how to run it, the approach, what was measured | [1-solution.md](1-solution.md); setup is in the [root README](../README.md) |
| 2 | One generated analysis per user, with example corrections | [2-analyses/](2-analyses/README.md) |
| 3 | The video, 5 to 10 minutes: the text to read aloud. The recording is not here yet | [3-video-script.md](3-video-script.md) |
| 4 | How to know that a run is right, that a re-run changed nothing in silence, and that a correction holds | [4-evaluation.md](4-evaluation.md) |

To see it running: `python3 -m cashflow.web.server` from the repo root, then open http://127.0.0.1:8765. It needs only Python 3.9 or later and calls no model.
