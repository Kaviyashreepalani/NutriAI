"""Build src/locales/*.json from the flat translation tables in this folder.

Run from the frontend folder:  python3 scripts/i18n/build.py
Edit en.py / ta.py / hi.py / te.py / ml.py, then rerun. Every language must have
exactly the English keys and the same {{placeholders}}.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE.parent.parent / "src" / "locales"
PH = re.compile(r"{{\s*(\w+)\s*}}")


def nest(flat):
    root = {}
    for key in sorted(flat):
        node = root
        parts = key.split(".")
        for p in parts[:-1]:
            child = node.setdefault(p, {})
            if not isinstance(child, dict):
                raise SystemExit(f"Key conflict: '{key}' is under a text key")
            node = child
        if isinstance(node.get(parts[-1]), dict):
            raise SystemExit(f"Key conflict: '{key}' also has child keys")
        node[parts[-1]] = flat[key]
    return root


def main():
    from en import EN
    tables = {"en": EN}
    for lang in ("ta", "hi", "te", "ml"):
        tables[lang] = __import__(lang).T
    import experience
    import vitamin_d
    for module in (vitamin_d, experience):
        for lang in module.LANGS:
            tables[lang].update(module.rows_for(lang))

    ok = True
    for lang, table in tables.items():
        missing = [k for k in EN if k not in table]
        extra = [k for k in table if k not in EN]
        bad = [k for k in EN if k in table and set(PH.findall(EN[k])) != set(PH.findall(table[k]))]
        empty = [k for k, v in table.items() if not str(v).strip()]
        for label, keys in (("missing", missing), ("extra", extra), ("placeholder mismatch", bad), ("empty", empty)):
            if keys:
                ok = False
                print(f"{lang}: {label}: {', '.join(keys[:10])}{' ...' if len(keys) > 10 else ''}")
    if not ok:
        raise SystemExit(1)

    OUT.mkdir(parents=True, exist_ok=True)
    for lang, table in tables.items():
        (OUT / f"{lang}.json").write_text(json.dumps(nest(table), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(tables)} locale files with {len(EN)} keys each to {OUT}")


if __name__ == "__main__":
    main()
