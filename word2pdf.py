#!/usr/bin/env python3
"""Bulk convert Word files to PDF.

This utility scans a directory for `.doc` and `.docx` files and converts them to
PDF using `docx2pdf`.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Callable, Iterable, Sequence

SUPPORTED_EXTENSIONS = {".doc", ".docx"}


def discover_word_files(input_dir: Path, recursive: bool = False) -> list[Path]:
    """Return sorted Word files from `input_dir`.

    Args:
        input_dir: Folder to scan for files.
        recursive: If True, include files in subfolders.
    """
    globber = input_dir.rglob if recursive else input_dir.glob
    files = [
        path
        for path in globber("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    ]
    return sorted(files)


def output_path_for(input_file: Path, input_dir: Path, output_dir: Path) -> Path:
    """Build output PDF path preserving relative directory structure."""
    relative = input_file.relative_to(input_dir)
    return output_dir / relative.with_suffix(".pdf")


def get_converter() -> Callable[[str, str], None]:
    """Return `docx2pdf.convert` or raise a friendly import error."""
    try:
        from docx2pdf import convert
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "`docx2pdf` is required for conversion. Install it with: "
            "python -m pip install docx2pdf"
        ) from exc
    return convert


def convert_files(
    files: Sequence[Path],
    input_dir: Path,
    output_dir: Path,
    overwrite: bool = False,
    dry_run: bool = False,
) -> tuple[int, int]:
    """Convert files and return (converted_count, skipped_count)."""
    converted = 0
    skipped = 0
    converter = None

    for input_file in files:
        output_file = output_path_for(input_file, input_dir, output_dir)

        if output_file.exists() and not overwrite:
            print(f"[skip] {output_file} already exists (use --overwrite to replace).")
            skipped += 1
            continue

        print(f"[convert] {input_file} -> {output_file}")
        if not dry_run:
            if converter is None:
                converter = get_converter()
            output_file.parent.mkdir(parents=True, exist_ok=True)
            converter(str(input_file), str(output_file))
        converted += 1

    return converted, skipped


def parse_args(argv: Iterable[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Bulk convert .doc/.docx files to PDF.",
    )
    parser.add_argument(
        "-i",
        "--input",
        default="word",
        type=Path,
        help="Input directory containing Word files (default: %(default)s).",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="pdfs",
        type=Path,
        help="Output directory for generated PDFs (default: %(default)s).",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Scan input directory recursively.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite existing PDFs.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be converted without writing files.",
    )
    return parser.parse_args(argv)


def main(argv: Iterable[str] | None = None) -> int:
    args = parse_args(argv)
    input_dir = args.input
    output_dir = args.output

    if not input_dir.exists() or not input_dir.is_dir():
        print(f"Input directory not found: {input_dir}")
        return 1

    files = discover_word_files(input_dir, recursive=args.recursive)
    if not files:
        print(f"No .doc or .docx files found in {input_dir}")
        return 0

    try:
        converted, skipped = convert_files(
            files=files,
            input_dir=input_dir,
            output_dir=output_dir,
            overwrite=args.overwrite,
            dry_run=args.dry_run,
        )
    except RuntimeError as exc:
        print(exc)
        return 1

    print(
        "Done. "
        f"Converted: {converted}, Skipped: {skipped}, Total discovered: {len(files)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
