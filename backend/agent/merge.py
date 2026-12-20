from pipeline.cleaning import to_numbers
from pipeline.masking import normalise_id

HOW = {"inner": "only rows that match", "left": "every row of the first dataset", "outer": "every row of both"}
VALIDATE = {"one_to_one": "1:1", "one_to_many": "1:m", "many_to_one": "m:1", "many_to_many": "m:m"}


def _keys(df, column, side):
    keys = df[column].map(normalise_id)
    blanks = keys == ""
    keys[blanks] = [f"__blank_{side}{i}" for i in range(int(blanks.sum()))]   # blanks never match each other
    return keys, int(blanks.sum())


def _number_columns(df, exclude):
    cols = []
    for c in df.columns:
        if c in exclude or c.startswith("_"):
            continue
        s = df[c].astype(str).str.strip()
        s = s[s != ""]
        if len(s) and to_numbers(s).notna().mean() >= 0.95:
            cols.append(c)
    return cols[:4]


def _overlap(p1, p2):
    if not (p1[0] and p2[0]):
        return None
    return not (p1[1] < p2[0] or p2[1] < p1[0])


def check_merge(left, right, lk, rk, relationship, how, lname, rname, lperiod, rperiod):
    for df, k, name in ((left, lk, lname), (right, rk, rname)):
        if k not in df.columns:
            raise ValueError(f"{name} has no column '{k}'.")

    L, R = left.copy(), right.copy()
    L["_key"], l_blank = _keys(L, lk, "L")
    R["_key"], r_blank = _keys(R, rk, "R")
    Lk, Rk = L[~L["_key"].str.startswith("__blank_")], R[~R["_key"].str.startswith("__blank_")]
    problems = []
    lines = [f"Merge check: {lname} [{lk}] with {rname} [{rk}], keeping {HOW[how]}."]

    for df, name, blank in ((Lk, lname, l_blank), (Rk, rname, r_blank)):
        lines.append(f"- {name}: {len(df) + blank:,} rows, {blank:,} with an empty key, "
                     f"{int(df['_key'].duplicated().sum()):,} repeated keys.")

    lm, rm = Lk["_key"].isin(set(Rk["_key"])), Rk["_key"].isin(set(Lk["_key"]))
    l_rate = lm.mean() if len(Lk) else 0.0
    r_rate = rm.mean() if len(Rk) else 0.0
    lines.append(f"- Match rate: {int(lm.sum()):,} of {len(Lk):,} {lname} rows ({l_rate:.0%}) find a match; "
                 f"{int(rm.sum()):,} of {len(Rk):,} {rname} rows ({r_rate:.0%}) find a match.")
    if l_rate < 0.9:
        problems.append(f"Only {l_rate:.0%} of {lname} rows find a match.")

    actual_l = "many" if Lk["_key"].duplicated().any() else "one"
    actual_r = "many" if Rk["_key"].duplicated().any() else "one"
    exp_l, exp_r = relationship.split("_to_")
    lines.append(f"- Relationship: you expected {relationship.replace('_', ' ')}; the data is {actual_l} to {actual_r}.")
    if exp_l == "one" and actual_l == "many":
        problems.append(f"Keys repeat in {lname}, but you expected each key once.")
    if exp_r == "one" and actual_r == "many":
        problems.append(f"Keys repeat in {rname}, but you expected each key once. Rows will multiply.")

    merged = L.merge(R, on="_key", how=how, suffixes=(" [left]", " [right]"))
    lines.append(f"- Rows: {len(L):,} + {len(R):,} rows give {len(merged):,} rows after the merge.")

    for df, name, suffix in ((L, lname, " [left]"), (R, rname, " [right]")):
        for c in _number_columns(df, {lk, rk, "_key"}):
            col = c + suffix if c + suffix in merged.columns else c
            before, after = float(to_numbers(df[c]).sum()), float(to_numbers(merged[col]).sum())
            lines.append(f"- Total of {name} '{c}': {before:,.2f} before, {after:,.2f} after.")
            if after > before + 0.5:
                problems.append(f"The total of {name} '{c}' grew from {before:,.2f} to {after:,.2f}: rows multiplied.")

    overlap = _overlap(lperiod, rperiod)
    if overlap is False:
        problems.append(f"The periods do not overlap: {lname} covers {lperiod[0]} to {lperiod[1]}, "
                        f"{rname} covers {rperiod[0]} to {rperiod[1]}.")
    elif overlap:
        lines.append(f"- Periods overlap: {lperiod[0]} to {lperiod[1]} and {rperiod[0]} to {rperiod[1]}.")

    lines.append("Verdict: " + ("looks safe to use." if not problems else "PROBLEMS FOUND. Stop and tell the user:"))
    lines += [f"  - {p}" for p in problems]
    lines.append(f"In run_code, merge on the same keys (strip spaces first if the keys are not masked codes) "
                 f"and pass validate='{VALIDATE[relationship]}' so pandas stops if the relationship breaks.")
    return "\n".join(lines)