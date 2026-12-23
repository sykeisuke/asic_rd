"""fig_o10_latch -- slide 10: the latch. Pictures: fig/sch_latch.png, fig/lay_dig.png (the standard-cell
block that holds the four latches). Numbers: claims.py, slide 10."""
import ok

ok.block(10, "latch", "Latch: turns the decision into one clean step on the clock", [
    "The comparator can switch at any moment,\nalso exactly at a clock edge.",
    "The latch samples it on the falling clock edge:\nits output falls once, half a period before\nthe digital part reads it.",
    "One flip-flop from the standard-cell library,\nunchanged.",
], "sch_latch", "lay_dig", "Left 30 % of the 175.9 × 28.3 µm cell block", [
    ["Output falls exactly once,\ncomparator within 1 fs\nof the clock edge", ("180 of 180", ok.OKC), "all"],
    ["Clock to output, 45 cases,\ndecision on the clock edge", "≤ 1.49 ns", "75 ns"],
    ["Clock to output in the\nmacro, after layout", "0.45 ns", "–"],
], "The digital part always sees\none clean fall per cell.",
    "More: block_report/latch/SLIDES.md", sch_crop=(0.0, 0.3, 0.62, 1.0), lay_crop=(0.0, 0.41, 0.3, 0.59),
    lay_note=("No layout of its own: the four latches sit in this\nblock, together with the sequencer.",), split=(0.32, 0.655), dy=0.095)
