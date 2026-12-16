from pathlib import Path

# Project files that encountered merge conflicts during sync
TARGET_FILES = ("index.html", "render.yaml")

# Git conflict marker prefixes that must be removed
CONFLICT_PREFIXES = ("<<<<<<<", "=======", ">>>>>>>")


def clean_file(file_path: Path) -> int:
    """Remove any Git conflict marker lines from a file and return removed count."""
    if not file_path.exists():
        print(f"Skipped (not found): {file_path}")
        return 0

    raw_lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    cleaned_lines = []
    removed = 0

    for line in raw_lines:
        stripped_leading = line.lstrip()
        if any(stripped_leading.startswith(prefix) for prefix in CONFLICT_PREFIXES):
            removed += 1
        else:
            cleaned_lines.append(line)

    file_path.write_text("".join(cleaned_lines), encoding="utf-8")
    print(f"Cleaned {file_path.name}: removed {removed} conflict marker line(s).")
    return removed


def main() -> None:
    """Run conflict line cleanup across all target project files."""
    base_dir = Path(__file__).resolve().parent
    total_removed = 0

    try:
        for name in TARGET_FILES:
            total_removed += clean_file(base_dir / name)
        print(f"Done. Total conflict marker lines removed: {total_removed}")
    except Exception as exc:
        print(f"Error while cleaning conflict markers: {exc}")
        raise


if __name__ == "__main__":
    main()