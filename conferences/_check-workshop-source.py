#!/usr/bin/env python3
"""Prepare or check workshop rows against a numbered workshop-description PDF."""

import argparse
import csv
from datetime import date, datetime
import re
import subprocess
import sys


COLUMNS = (
    "slug", "title", "subtitle", "date", "authors", "categories",
    "description", "objectives", "credits", "time",
)


def one_line(text):
    # Join layout wraps, including words with a hyphen at the end of a line.
    text = re.sub(r"(?<=\w)-[ \t]*\n[ \t]*(?=\w)", "-", text)
    return " ".join(text.split())


def read_source(pdf, workshop_date):
    text = subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", pdf, "-"],
        check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout
    pages = text.split("\f")
    # This format has a table of contents on page one and numbered detail
    # headings on later pages. Use both to detect missing or duplicate rows.
    toc = re.findall(r"^WORKSHOP \((\d+)\):", pages[0], re.M)
    if not toc or toc != [str(i) for i in range(1, len(toc) + 1)]:
        raise ValueError("Page 1 does not contain a consecutive workshop list.")
    for i, page in enumerate(pages[1:], start=1):
        pages[i] = re.sub(r"^[ \t]*Page \d+ of \d+[ \t]*$", "", page, flags=re.M).strip()
    details = "\n".join(page for page in pages[1:] if page)
    details = re.sub(
        r"^(?:Full-Day|Morning Half-Day|Afternoon Half-Day)[ \t]*$",
        "", details, flags=re.M,
    )
    sections = re.split(r"^Workshop \((\d+)\):[ \t]*", details, flags=re.M)
    if sections[0].strip() or sections[1::2] != toc:
        raise ValueError("Workshop headings in the details do not match page 1.")

    rows = []
    for number, section in zip(sections[1::2], sections[2::2]):
        fields = re.split(
            r"^(?:Presenters?|Level|Time / CE Hours|Description|Learning Objectives):[ \t]*",
            section, flags=re.M,
        )
        if len(fields) != 6:
            raise ValueError(f"Workshop {number} does not have all six source fields.")
        subtitle, presenters, level, schedule, description, objectives = fields
        match = re.fullmatch(
            r"(Full-Day|Half-Day): (\d{2}:\d{2} [AP]M) to (\d{2}:\d{2} [AP]M)"
            r" // (\d+(?:\.\d+)?) CE Hours", one_line(schedule),
        )
        if not match:
            raise ValueError(f"Workshop {number} has an unexpected time or CE format.")
        day, start, end, credits = match.groups()
        items = re.split(r"^\s*(\d+)\.[ \t]+", objectives, flags=re.M)
        if (items[0].strip() or len(items) < 3
                or items[1::2] != [str(i) for i in range(1, len(items) // 2 + 1)]):
            raise ValueError(f"Workshop {number} has missing or out-of-order objectives.")
        rows.append(dict(zip(COLUMNS, (
            f"workshop_{number}", f"Workshop {number}", one_line(subtitle),
            workshop_date.isoformat(), "; ".join(one_line(presenters).split(", & ")),
            f"{one_line(level)}; {day.replace('-', ' ')}",
            "\n\n".join(one_line(p) for p in re.split(r"\n[ \t]*\n", description.strip())),
            "; ".join(one_line(item).replace(";", r"\;") for item in items[2::2]),
            f"{credits} CE hours", f"{start.lstrip('0')} - {end.lstrip('0')}",
        ))))
    return rows


def check_rows(path, expected):
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != list(COLUMNS):
            raise ValueError("CSV headers do not match the workshops tab.")
        actual = list(reader)
    if len(actual) != len(expected):
        raise ValueError(f"Expected {len(expected)} workshop rows, found {len(actual)}.")

    differences = []
    for row_number, (found, wanted) in enumerate(zip(actual, expected), start=2):
        if None in found:
            differences.append(f"Sheet row {row_number} has extra cells.")
        try:
            # Sheets may display an actual date cell as M/D/YYYY on export.
            found["date"] = datetime.strptime(found["date"], "%m/%d/%Y").date().isoformat()
        except (TypeError, ValueError):
            pass
        for field in COLUMNS:
            if found[field] != wanted[field]:
                differences.append(f"Sheet row {row_number} ({wanted['title']}): {field}")
    if differences:
        raise ValueError("Workshop values differ from the source:\n" + "\n".join(differences))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", help="original workshop-description PDF")
    parser.add_argument("--date", type=date.fromisoformat, required=True,
                        help="published workshop date (YYYY-MM-DD)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", metavar="CSV", help="check the downloaded workshops CSV")
    mode.add_argument("--prepare", action="store_true",
                      help="print the data rows as tab-separated values for Sheets")
    args = parser.parse_args()
    try:
        expected = read_source(args.pdf, args.date)
        if args.prepare:
            csv.DictWriter(sys.stdout, COLUMNS, dialect="excel-tab",
                           lineterminator="\n").writerows(expected)
        else:
            check_rows(args.check, expected)
            print(f"Verified all {len(expected)} workshop rows against the PDF and supplied date.")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
