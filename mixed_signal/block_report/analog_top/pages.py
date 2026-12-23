"""pages.py -- the page order of the deck and the page number of a slide, from the fig_*.py files present.

A slide's tag is its script's name up to the second underscore: fig_o09b_comparator_waves.py -> "o09b",
fig_f05_xxx.py -> "f05". No page number is typed anywhere:  import pages; pages.page("f05").
A link to a page inside the PDF is the uri "page:f05" (make_pdf.py)."""
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FIRST = 16                                     # o01 .. o16c: overview and the blocks, in name order
THEN = ["o31", "o32", "o23", "o33", "o34", "o35",      # macro: sampling, power, 45 conditions, noise
        "o17", "o18", "o19", "o20", "o21", "o22",      # layout and post-layout simulation
        "o24", "o25", "o26", "o27",                    # chip and digital part
        "o28", "o29", "f*", "o30"]                     # what failed and what is open; where to find more


def scripts():
    """{tag: script stem} of every slide script."""
    out = {}
    for f in glob.glob(os.path.join(HERE, "fig_[of][0-9]*.py")):
        stem = os.path.basename(f)[:-3]
        tag = stem.split("_")[1]
        assert tag not in out, "two scripts with the tag %s: %s, %s" % (tag, out[tag], stem)
        out[tag] = stem
    return out


def tags():
    s = scripts()
    out = sorted(t for t in s if t[0] == "o" and int(t[1:3]) <= FIRST)
    for t in THEN:
        out += sorted(x for x in s if x[0] == "f") if t == "f*" else [t] if t in s else []
    assert len(out) == len(set(out)) == len(s), "not in the page order: %s" % sorted(set(s) - set(out))
    return out


def order():
    """The script stems in page order."""
    s = scripts()
    return [s[t] for t in tags()]


def page(tag):
    return tags().index(tag) + 1


def failures():
    """Tags of the detailed failure slides."""
    return [t for t in tags() if t[0] == "f"]


def png(tag):
    """The rendered slide of a tag (None if it was not drawn yet)."""
    pat = "overview_slide%s_*.png" % tag[1:] if tag[0] == "o" else "%s_*.png" % tag
    hit = glob.glob(os.path.join(HERE, "fig", pat))
    assert len(hit) < 2, hit
    return hit[0] if hit else None


def title(tag):
    return json.load(open(png(tag)[:-4] + ".json"))["title"]


if __name__ == "__main__":
    for i, t in enumerate(tags()):
        print(i + 1, t, scripts()[t])
