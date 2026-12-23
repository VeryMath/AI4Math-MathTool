import argparse
from collections import defaultdict
import json
from pathlib import Path

from pybtex.database import BibliographyData, parse_file, parse_string
from pybtex.database.output.bibtex import Writer


class SourceWriter(Writer):
    def _encode(self, text):
        # 输入已经是 BibTeX，保留原有 TeX 转义与网址字符。
        return text


def audit(paths, citations):
    keys, dois, titles = defaultdict(list), defaultdict(list), defaultdict(list)
    missing = []
    if not paths:
        raise ValueError("No bibliography supplied")
    for index, path in enumerate(paths, 1):
        data = parse_file(str(path), bib_format="bibtex", encoding="utf-8")
        for key, entry in data.entries.items():
            ref = f"{index}:{path.name}#{key}"
            keys[key].append(ref)
            fields = entry.fields
            doi = fields.get("doi", "").strip().casefold()
            for prefix in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "doi:"):
                doi = doi.removeprefix(prefix).strip()
            if doi:
                dois[doi].append(ref)
            title = " ".join(fields.get("title", "").casefold().split())
            year = fields.get("year", "").strip()
            if title and year:
                titles[title+" / "+year].append(ref)
            else:
                missing.append(ref)
    return dict(entries=sum(map(len, keys.values())), unresolved=sorted(set(citations)-keys.keys()),
                incomplete=missing, duplicate_keys={k:v for k,v in keys.items() if len(v)>1},
                duplicate_dois={k:v for k,v in dois.items() if len(v)>1},
                title_candidates={k:v for k,v in titles.items() if len(v)>1})


def merge_identical(paths, output, citations):
    # 仅合并引用键和全部记录均一致的条目，其他同名或同 DOI 冲突交给作者。
    report = audit(paths, citations)
    if not report["entries"] or report["unresolved"] or report["incomplete"]:
        raise ValueError("Empty or incomplete bibliography or unresolved citations")
    merged = BibliographyData()
    for path in paths:
        data = parse_file(str(path), bib_format="bibtex", encoding="utf-8")
        if data.preamble:
            raise ValueError("Review bibliography preambles before export")
        for key, entry in data.entries.items():
            if key in merged.entries:
                if merged.entries[key] != entry or merged.entries[key].key != key:
                    raise ValueError(f"Conflicting record for {key}")
            else:
                merged.add_entry(key, entry)
    for cluster in report["duplicate_dois"].values():
        if len({ref.rsplit("#", 1)[1] for ref in cluster}) > 1:
            raise ValueError("Select canonical citation keys before merging DOI aliases")
    for entry in merged.entries.values():
        if "crossref" in entry.fields and entry.fields["crossref"] not in merged.entries:
            raise ValueError("Unresolved cross-reference")
    text = SourceWriter(encoding="UTF-8").to_string(merged)
    if parse_string(text, "bibtex").entries != merged.entries:
        raise ValueError("Bibliography round trip changed records")
    with output.open("x", encoding="utf-8") as stream:
        stream.write(text)
    return len(merged.entries)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("libraries", type=Path, nargs="+")
    parser.add_argument("--cite", action="append", default=[])
    parser.add_argument("--merge-identical", type=Path, metavar="NEW_BIB")
    args = parser.parse_args()
    report = audit(args.libraries, args.cite)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.merge_identical:
        print("exported", merge_identical(args.libraries, args.merge_identical, args.cite))
    elif not report["entries"] or any(report[k] for k in ("unresolved", "duplicate_keys", "duplicate_dois")):
        raise SystemExit(1)
