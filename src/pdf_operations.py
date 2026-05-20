"""Core PDF operations: split by page count, split by ranges, merge."""

import re
from pathlib import Path

from pypdf import PdfReader, PdfWriter


def split_by_page_count(input_path, pages_per_split, output_dir):
    """Split PDF into chunks of `pages_per_split` pages each.

    Returns list of output file paths.
    """
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    stem = input_path.stem

    reader = PdfReader(str(input_path))
    total = len(reader.pages)
    if total == 0:
        raise ValueError("PDF file has no pages.")

    output_files = []
    part = 1
    for start in range(0, total, pages_per_split):
        end = min(start + pages_per_split, total)
        writer = PdfWriter()
        for i in range(start, end):
            writer.add_page(reader.pages[i])

        out_path = output_dir / f"{stem}_part_{part:03d}.pdf"
        with open(out_path, "wb") as f:
            writer.write(f)
        output_files.append(str(out_path))
        part += 1

    return output_files


def _parse_range_str(range_str):
    """Parse a comma-separated range string like '3-5,7,11-12'.

    Returns a list of (start, end) 0-indexed, half-open tuples.
    Each tuple represents one output file's page range.
    """
    if not range_str or not range_str.strip():
        raise ValueError("Range input is empty.")

    result = []
    parts = re.split(r"[，,]", range_str)
    for part in parts:
        part = part.strip()
        if not part:
            continue
        match = re.fullmatch(r"(\d+)\s*-\s*(\d+)", part)
        if match:
            start = int(match.group(1))
            end = int(match.group(2))
            if start > end:
                raise ValueError(f"Invalid range: {start}-{end} (start > end).")
            if start < 1:
                raise ValueError(f"Page numbers must be >= 1, got: {start}.")
            result.append((start, end))
        elif re.fullmatch(r"\d+", part):
            page = int(part)
            if page < 1:
                raise ValueError(f"Page numbers must be >= 1, got: {page}.")
            result.append((page, page))
        else:
            raise ValueError(f"Unrecognized range part: '{part}'.")

    if not result:
        raise ValueError("No valid page ranges found.")

    return result


def split_by_ranges(input_path, range_str, output_dir):
    """Split PDF by extracting specific page ranges.

    `range_str` format: e.g. '3-5,7,11-12'
    - '3-5' extracts pages 3 through 5 as one file
    - '7' extracts page 7 as one file
    Each range produces one output PDF.

    Returns list of output file paths.
    """
    input_path = Path(input_path)
    output_dir = Path(output_dir)
    stem = input_path.stem

    reader = PdfReader(str(input_path))
    total = len(reader.pages)
    if total == 0:
        raise ValueError("PDF file has no pages.")

    ranges = _parse_range_str(range_str)

    output_files = []
    for part, (start_page, end_page) in enumerate(ranges, 1):
        if start_page > total:
            raise ValueError(
                f"Start page {start_page} exceeds document length ({total} pages)."
            )
        if end_page > total:
            raise ValueError(
                f"End page {end_page} exceeds document length ({total} pages)."
            )

        writer = PdfWriter()
        for i in range(start_page - 1, end_page):  # 0-indexed
            writer.add_page(reader.pages[i])

        out_path = output_dir / f"{stem}_part_{part:03d}.pdf"
        with open(out_path, "wb") as f:
            writer.write(f)
        output_files.append(str(out_path))

    return output_files


def merge_pdfs(input_paths, output_path):
    """Merge multiple PDFs into one in the given order.

    Returns the output file path.
    """
    if len(input_paths) < 2:
        raise ValueError("At least two PDF files are required to merge.")

    output_path = Path(output_path)
    writer = PdfWriter()
    for path in input_paths:
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        reader = PdfReader(str(path))
        for page in reader.pages:
            writer.add_page(page)

    with open(output_path, "wb") as f:
        writer.write(f)

    return str(output_path)
