import json
import os
import sys
import traceback
from pathlib import Path

import numpy as np
import pandas as pd

pd.set_option("display.max_columns", 50)
pd.set_option("display.width", 200)

JOB = os.path.realpath(".")


def _inside(path):
    """Files may only be saved inside this job's own folder."""
    full = os.path.realpath(os.path.join(JOB, os.fspath(path)))
    if full != JOB and not full.startswith(JOB + os.sep):
        raise PermissionError(f"Files can only be saved in the job folder. Use a plain file name, not '{path}'.")


def _guard(cls, name):
    if not hasattr(cls, name):
        return
    original = getattr(cls, name)

    def wrapper(self, path=None, *args, **kwargs):
        if isinstance(path, (str, os.PathLike)):
            _inside(path)
        return original(self, path, *args, **kwargs)

    setattr(cls, name, wrapper)


for _name in ("to_csv", "to_excel", "to_parquet", "to_json"):
    _guard(pd.DataFrame, _name)
for _name in ("to_csv", "to_json"):
    _guard(pd.Series, _name)

_ExcelWriter = pd.ExcelWriter


def _excel_writer(path=None, *args, **kwargs):
    if isinstance(path, (str, os.PathLike)):
        _inside(path)
    return _ExcelWriter(path, *args, **kwargs)


pd.ExcelWriter = _excel_writer


def _plain(v):
    if isinstance(v, np.generic):
        v = v.item()
    if isinstance(v, float) and v != v:   # NaN
        return None
    if isinstance(v, (int, float, str, bool)) or v is None:
        return v
    return str(v)


def export(value):
    """Turn `result` into JSON the app can show: a table, a dict of KPIs, or one value."""
    if isinstance(value, pd.Series):
        value = value.rename(value.name or "value").reset_index()
    if isinstance(value, pd.DataFrame):
        df = value if isinstance(value.index, pd.RangeIndex) else value.reset_index()
        df = df.head(500)
        return {"type": "table", "columns": [str(c) for c in df.columns],
                "rows": json.loads(df.to_json(orient="values", date_format="iso"))}
    if isinstance(value, dict):
        return {"type": "dict", "items": {str(k): _plain(v) if not isinstance(v, (list, tuple))
                                          else [_plain(x) for x in v] for k, v in value.items()}}
    return {"type": "value", "value": _plain(value)}


def main():
    codes = {}
    if Path("_codes.json").exists():
        codes = json.loads(Path("_codes.json").read_text(encoding="utf-8"))

    def real(code):
        """Look up the real value behind a code like ID-3fa9c2d1e0."""
        return codes.get(str(code), code)

    scope = {"__name__": "__main__", "pd": pd, "np": np, "real": real}
    files = sorted(Path(".").glob("*.parquet"))
    for f in files:
        scope[f.stem] = pd.read_parquet(f)
    if len(files) == 1:
        scope.setdefault("df", scope[files[0].stem])
    with open("code.py", encoding="utf-8") as fh:
        code = fh.read()
    try:
        exec(compile(code, "code.py", "exec"), scope)
    except Exception:
        traceback.print_exc(limit=-3)
        sys.exit(1)
    if "result" in scope:
        try:
            Path("result.json").write_text(json.dumps(export(scope["result"])), encoding="utf-8")
        except Exception as e:
            print(f"Could not export result: {e}", file=sys.stderr)
            sys.exit(1)


main()