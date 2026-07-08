# Bulk Copy

Bulk Copy is a very simple Python GUI utility that compares two folders and copies files from the origin folder into the destination folder when they are missing or different.

## What it does

- Prompts you to choose an origin folder and a destination folder
- Scans both folders recursively
- Ignores hidden files and hidden folders (names beginning with `.`)
- Skips any folder or path containing `lost+found`
- Builds a catalog of files with:
  - relative path
  - absolute path
  - size in bytes
  - size in MB
  - modification time
- Compares the two folder catalogs
- Saves the comparison results to a SQLite database in the same folder as the script:
  - `bulk_copy_results.db`
  - Table `same_files` for files that exist in both locations and match
  - Table `diff_files` for files that differ or are missing in the destination
- Displays a status log and a progress bar in the GUI while copying
- Reports the total number of files to copy and the total size in MB before copying
- Copies only actual origin files listed in the diff report, preserving relative paths in the destination

## Requirements

- Python 3
- pandas
- tkinter / python3-tk

Install pandas if needed:

```bash
pip install pandas
```

On Linux Mint or Debian/Ubuntu, install tkinter with:

```bash
sudo apt update
sudo apt install python3-tk
```

## Usage

1. Run the script:

```bash
python "Bulk Copy.py"
```

2. Select the origin folder when prompted.
3. Select the destination folder when prompted.
4. Watch the status log and progress bar as the scan and copy process runs.
5. Review the generated SQLite database in the same folder as the script.

## Output files

After the run completes, the script creates:

- `bulk_copy_results.db` - SQLite database containing two tables:
  - `same_files` - files that exist in both locations and match
  - `diff_files` - files that differ or are missing in the destination

## Notes

- The script skips hidden files and folders so they are not included in the comparison.
- The script also skips any folders or files under `lost+found`.
- The script preserves the original file structure by copying each differing file to the matching relative path under the destination folder.
