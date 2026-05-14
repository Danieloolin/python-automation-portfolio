#!/usr/bin/env python3
"""
File Automator
Batch renames, organizes, and categorizes files by extension or date.
Can archive old files and generate directory reports.

Usage:
    python file_automator.py ./my_folder --organize
    python file_automator.py ./my_folder --rename "prefix_"
    python file_automator.py ./my_folder --report
    python file_automator.py ./my_folder --archive --days 90
"""

import os
import sys
import shutil
import argparse
from datetime import datetime, timedelta
from pathlib import Path
from collections import defaultdict


EXTENSION_CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".svg", ".webp", ".ico"],
    "Videos": [".mp4", ".avi", ".mkv", ".mov", ".wmv", ".flv", ".webm"],
    "Documents": [".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt", ".xls", ".xlsx"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"],
    "Code": [".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".rb", ".php"],
    "Audio": [".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"],
}


def get_category(filename: str) -> str:
    """Return the category for a file based on its extension."""
    ext = Path(filename).suffix.lower()
    for category, extensions in EXTENSION_CATEGORIES.items():
        if ext in extensions:
            return category
    return "Other"


def organize_by_type(folder: Path, dry_run: bool = True):
    """Move files into category subfolders."""
    actions = []

    for item in folder.iterdir():
        if item.is_file() and not item.name.startswith("."):
            category = get_category(item.name)
            target = folder / category
            dest = target / item.name

            if dry_run:
                actions.append(f"  [DRY-RUN] {item.name} → {category}/")
            else:
                target.mkdir(exist_ok=True)
                if dest.exists():
                    base = dest.stem
                    ext = dest.suffix
                    counter = 1
                    while dest.exists():
                        dest = target / f"{base}_{counter}{ext}"
                        counter += 1
                shutil.move(str(item), str(dest))
                actions.append(f"  [MOVED] {item.name} → {category}/")

    return actions


def rename_with_prefix(folder: Path, prefix: str, dry_run: bool = True):
    """Add a prefix to all files in the folder."""
    actions = []

    for item in folder.iterdir():
        if item.is_file() and not item.name.startswith("."):
            new_name = prefix + item.name
            dest = item.parent / new_name

            if dry_run:
                actions.append(f"  [DRY-RUN] {item.name} → {new_name}")
            else:
                shutil.move(str(item), str(dest))
                actions.append(f"  [RENAMED] {item.name} → {new_name}")

    return actions


def archive_old_files(folder: Path, days: int, dry_run: bool = True):
    """Archive files older than N days into an 'archive' subfolder."""
    cutoff = datetime.now() - timedelta(days=days)
    archive_folder = folder / "archive"
    actions = []

    for item in folder.iterdir():
        if item.is_file() and not item.name.startswith("."):
            mtime = datetime.fromtimestamp(item.stat().st_mtime)
            if mtime < cutoff:
                if dry_run:
                    age_days = (datetime.now() - mtime).days
                    actions.append(f"  [DRY-RUN] {item.name} ({age_days} days old) → archive/")
                else:
                    archive_folder.mkdir(exist_ok=True)
                    dest = archive_folder / item.name
                    shutil.move(str(item), str(dest))
                    actions.append(f"  [ARCHIVED] {item.name}")

    return actions


def generate_report(folder: Path) -> dict:
    """Generate a directory report: file count, size, categories."""
    report = {
        "total_files": 0,
        "total_size_mb": 0,
        "by_category": defaultdict(lambda: {"count": 0, "size_mb": 0}),
        "by_extension": defaultdict(int),
        "recent_files": [],
    }

    for item in folder.iterdir():
        if item.is_file() and not item.name.startswith("."):
            size_mb = item.stat().st_size / (1024 * 1024)
            report["total_files"] += 1
            report["total_size_mb"] += size_mb
            report["by_category"][get_category(item.name)]["count"] += 1
            report["by_category"][get_category(item.name)]["size_mb"] += size_mb
            ext = Path(item.name).suffix.lower()
            report["by_extension"][ext] += 1

            mtime = datetime.fromtimestamp(item.stat().st_mtime)
            if mtime > datetime.now() - timedelta(days=7):
                report["recent_files"].append({
                    "name": item.name,
                    "days_ago": (datetime.now() - mtime).days,
                })

    report["recent_files"].sort(key=lambda x: x["days_ago"])
    return report


def print_report(report: dict):
    """Print a formatted directory report."""
    print(f"\n{'='*50}")
    print(f"  Directory Report — {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"{'='*50}")
    print(f"  Total files:     {report['total_files']}")
    print(f"  Total size:      {report['total_size_mb']:.2f} MB")
    print(f"\n  By Category:")
    for cat, info in sorted(report["by_category"].items()):
        if info["count"] > 0:
            print(f"    {cat:<15} {info['count']:>4} files  {info['size_mb']:>8.2f} MB")

    print(f"\n  By Extension:")
    for ext, count in sorted(report["by_extension"].items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"    {ext:<10} {count:>4} files")

    if report["recent_files"]:
        print(f"\n  Recent files (last 7 days):")
        for f in report["recent_files"][:10]:
            print(f"    {f['name']:<30} {f['days_ago']} day(s) ago")

    print(f"{'='*50}\n")


def main():
    parser = argparse.ArgumentParser(description="File Automator")
    parser.add_argument("folder", help="Target folder path")
    parser.add_argument("--organize", action="store_true",
                        help="Organize files into category subfolders")
    parser.add_argument("--rename", metavar="PREFIX",
                        help="Rename files by adding a prefix")
    parser.add_argument("--archive", action="store_true",
                        help="Archive files older than --days")
    parser.add_argument("--days", type=int, default=90,
                        help="Age threshold for archiving (default: 90 days)")
    parser.add_argument("--report", action="store_true",
                        help="Generate a directory report")
    parser.add_argument("--execute", action="store_true",
                        help="Actually execute the actions (default is dry-run)")

    args = parser.parse_args()

    folder = Path(args.folder).resolve()
    if not folder.exists() or not folder.is_dir():
        print(f"[ERROR] Folder not found: {folder}")
        sys.exit(1)

    dry_run = not args.execute
    mode = "[DRY-RUN]" if dry_run else "[EXECUTING]"

    print(f"\n[INFO] Folder: {folder}")
    print(f"[INFO] Mode:   {mode}")
    if dry_run:
        print("[INFO] Add --execute to apply changes for real.\n")

    actions = []

    if args.report:
        report = generate_report(folder)
        print_report(report)
        return

    if args.organize:
        actions.extend(organize_by_type(folder, dry_run=dry_run))

    if args.rename:
        actions.extend(rename_with_prefix(folder, args.rename, dry_run=dry_run))

    if args.archive:
        actions.extend(archive_old_files(folder, args.days, dry_run=dry_run))

    if not actions:
        print("[INFO] No action specified. Use --report, --organize, --rename, or --archive.")
        print("[INFO] Or run with --report to see directory stats.")
    else:
        print(f"\n{'-'*50}")
        for a in actions:
            print(a)
        print(f"{'-'*50}")


if __name__ == "__main__":
    main()
