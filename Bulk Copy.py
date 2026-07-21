import os
import shutil
import sqlite3
import sys
from pathlib import Path
import pandas as pd
from tkinter import END, Scrollbar, Text, Tk, filedialog
from tkinter import ttk


root = Tk()
root.title("Bulk Copy")
root.geometry("700x450")
root.minsize(600, 260)

status_text = Text(root, wrap="word", height=12)
status_text.pack(fill="both", expand=True, padx=10, pady=(10, 0))

scrollbar = Scrollbar(root, command=status_text.yview)
scrollbar.pack(side="right", fill="y")
status_text.configure(yscrollcommand=scrollbar.set)

progress_label = ttk.Label(root, text="Progress")
progress_label.pack(anchor="w", padx=10, pady=(8, 2))

progress_bar = ttk.Progressbar(root, orient="horizontal", mode="determinate")
progress_bar.pack(fill="x", padx=10, pady=(0, 6))

progress_status_label = ttk.Label(root, text="")
progress_status_label.pack(anchor="w", padx=10, pady=(0, 10))


def append_status(message: str) -> None:
    status_text.config(state="normal")
    status_text.insert(END, message + "\n")
    status_text.see(END)
    status_text.config(state="disabled")
    status_text.update_idletasks()
    root.update_idletasks()
    root.update()


def show_error_and_exit(message: str) -> None:
    append_status(f"Error: {message}")
    root.update_idletasks()
    root.destroy()
    sys.exit(1)


def update_progress_status(copied_count: int, total_files: int) -> None:
    if total_files <= 0:
        return
    if copied_count % 1000 == 0 or copied_count == total_files:
        progress_status_label.config(text=f"{copied_count} of {total_files} files copied")
        root.update_idletasks()


def on_close() -> None:
    root.destroy()


root.protocol("WM_DELETE_WINDOW", on_close)


def catalog_folder(root: Path) -> pd.DataFrame:
    """
    Recursively walk through `root` and return a DataFrame with
    columns: ['relative_path', 'absolute_path', 'size_bytes', 'mtime'].
    Hidden files and directories (names starting with '.') are skipped.
    """
    columns = ['relative_path', 'absolute_path', 'size_bytes', 'size_mb', 'mtime']
    if not root.exists() or not root.is_dir():
        return pd.DataFrame(columns=columns)

    records = []
    for path in root.rglob("*"):
        parts = path.relative_to(root).parts
        if any(part.startswith('.') for part in parts):
            continue
        if 'lost+found' in parts:
            continue
        if path.is_file():
            rel = path.relative_to(root)
            size_bytes = path.stat().st_size
            records.append({
                'relative_path': str(rel),
                'absolute_path': str(path.resolve()),
                'size_bytes': size_bytes,
                'size_mb': round(size_bytes / (1024 * 1024), 6),
                'mtime': path.stat().st_mtime
            })
    return pd.DataFrame(records, columns=columns)


def copy_diff_files(diff_df: pd.DataFrame, source_root: Path, destination_root: Path, progress: ttk.Progressbar | None = None) -> int:
    """Copy files listed in diff_df from source_root into destination_root using their relative paths."""
    copied_count = 0
    total_files = len(diff_df)
    if progress is not None:
        progress['maximum'] = total_files
        progress['value'] = 0
        root.update_idletasks()

    for _, row in diff_df.iterrows():
        source_path = row.get("absolute_path_orig")
        rel_path = row.get("relative_path")
        if pd.isna(source_path) or pd.isna(rel_path):
            continue

        source_file = Path(source_path)
        destination_file = destination_root / rel_path
        destination_file.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_file, destination_file)
        copied_count += 1

        if progress is not None:
            progress['value'] = copied_count
            root.update_idletasks()

        if copied_count % 1000 == 0 or copied_count == total_files:
            update_progress_status(copied_count, total_files)

    return copied_count


#  original = Path(input("Enter the path of the origin folder: ").strip())
#  destination = Path(input("Enter the path of the destination folder: ").strip())

try:
    append_status("Select the Origin Folder.")
    original_path = filedialog.askdirectory(title="Select the Origin Folder", parent=root)
    if not original_path:
        show_error_and_exit("No original folder selected.")

    append_status("Select the Destination Folder.")
    destination_path = filedialog.askdirectory(title="Select the Destination Folder", parent=root)
    if not destination_path:
        show_error_and_exit("No destination folder selected.")

    original = Path(original_path)
    destination = Path(destination_path)

    append_status("\nScanning the Origin Folder...")
    append_status(str(original))
    df_orig = catalog_folder(original)

    append_status("\nScanning the Destination Folder...")
    append_status(str(destination))
    df_dest = catalog_folder(destination)

    append_status("\nComparing the two folders...")
    merged = df_orig.merge(df_dest, on='relative_path', how='outer',
                        suffixes=('_orig', '_dest'), indicator=True)

    same_files = merged[merged['_merge'] == 'both']
    diff_files = merged[merged['_merge'] != 'both']

    copy_candidates = diff_files[diff_files['absolute_path_orig'].notna()].copy()

    total_files_to_copy = len(copy_candidates)
    total_size_bytes = copy_candidates['size_bytes_orig'].sum()
    total_size_mb = round(total_size_bytes / (1024 * 1024), 6)

    append_status(f"\nTotal files to copy: {total_files_to_copy}")
    append_status(f"Total size to copy: {total_size_mb} MB")

    script_dir = Path(__file__).resolve().parent
    db_path = script_dir / "bulk_copy_results.db"
    temp_db_path = script_dir / "bulk_copy_results.tmp.db"

    if temp_db_path.exists():
        temp_db_path.unlink()

    #  Create the SQLite3 db file if it doesn't exist.
    db_path = Path("Files Copied.db")
    #  db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        # write here
        conn.execute("CREATE TABLE IF NOT EXISTS test (id INTEGER)")
        conn.commit()
    finally:
        conn.close()

    # 1) Connect to the SQLite database
    conn = sqlite3.connect("Files Copied.db")
    df_orig.to_sql("01-orgin_files", conn, if_exists="replace", index=False)
    df_dest.to_sql("02-dest_files", conn, if_exists="replace", index=False)
    same_files.to_sql("03-same_files", conn, if_exists="replace", index=False)
    diff_files.to_sql("04-diff_files", conn, if_exists="replace", index=False)
    conn.close()

    progress_status_label.config(text="Copying from Origin to Destination")
    root.update_idletasks()
    append_status("\nCopying from Origin to Destination...")
    copied_count = copy_diff_files(copy_candidates, original, destination, progress_bar)
    append_status(f"\nCopied {copied_count} file(s) to the destination folder.")

    append_status("\nResults saved to:")
    append_status(f"- SQLite database: {db_path}")
    append_status("\nCompleted.")
except Exception as exc:
    show_error_and_exit(str(exc))

root.mainloop()

'''
print(f"Catalog of original folder saved to {original.parent / 'origin_catalog.csv'}")
print(f"Catalog of destination folder saved to {destination.parent / 'destination_catalog.csv'}")
print(f"Same files DataFrame saved to {same_file_path}")
print(f"Differing or missing files DataFrame saved to {diff_file_path}")
'''
