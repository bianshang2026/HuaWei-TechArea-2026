"""Per-month timeline from a runner events log: level, key stats, HR risk tier, review grade, promotion."""
import json, re, sys

# Literal HR small-talk lines printed by the game (Chinese in engine 1.0.5); keep them verbatim to match the feed.
TIERS = [("雷全要炸", "DETONATE"), ("自求多福", "critical"), ("积攒了不少风险", "high"),
         ("有点风险", "some"), ("干得还不错", "calm")]

def observations(path):
    for line in open(path):
        e = json.loads(line)
        if e.get("kind") != "tool_result":
            continue
        d = (e.get("payload") or {}).get("delta") or {}
        if not str(d.get("tool_name", "")).endswith("observe"):
            continue
        raw = (d.get("raw_output") or {}).get("result")
        try:
            yield json.loads(raw)
        except Exception:
            continue

def main(path):
    months = {}
    for o in observations(path):
        cs = o.get("current_state") or {}
        m = (cs.get("time") or {}).get("current_month")
        if m is None:
            continue
        rec = months.setdefault(m, {"status": None, "events": set()})
        rec["status"] = cs.get("status")
        ev = o.get("events") or ""
        if isinstance(ev, list):
            ev = " ".join(map(str, ev))
        rec["events"].add(str(ev))
    for m in sorted(months):
        s = months[m]["status"] or {}
        ev = " ".join(months[m]["events"])
        tier = next((t for k, t in TIERS if k in ev), "-")
        grade = ",".join(sorted(set(re.findall(r"bonus \(([SABCD])\)", ev)))) or ""
        promo = "PROMO" if "Promotion notice" in ev else ""
        print(f"m{m:>2} {s.get('level')} H{s.get('health')} D{s.get('dignity')} S{s.get('skill')} "
              f"N{s.get('network')} O{s.get('output')} W{s.get('wealth')} | {tier:8} {grade:3} {promo}")

if __name__ == "__main__":
    main(sys.argv[1])
