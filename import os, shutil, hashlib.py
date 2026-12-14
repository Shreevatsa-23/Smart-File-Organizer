import os
import shutil
import hashlib
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# ---------------- FILE TYPES ---------------- #

FILE_TYPES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg"],
    "Documents": [".pdf", ".txt", ".docx", ".doc", ".xlsx", ".pptx", ".csv"],
    "Music": [".mp3", ".wav", ".flac", ".aac", ".m4a"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz"],
    "Code": [".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".json"]
}

# ---------------- COLOR THEME ---------------- #

BG_DARK = "#0f172a"
BG_PANEL = "#1e293b"
ACCENT = "#38bdf8"
ACCENT_GREEN = "#4ade80"
ACCENT_RED = "#f87171"
ACCENT_YELLOW = "#fbbf24"
TEXT_LIGHT = "#e2e8f0"
TEXT_MUTED = "#94a3b8"


# ---------------- HASH FUNCTION ---------------- #

def get_hash(file_path):
    md5 = hashlib.md5()
    with open(file_path, "rb") as file:
        while chunk := file.read(8192):
            md5.update(chunk)
    return md5.hexdigest()


# ---------------- APP CLASS ---------------- #

class FileOrganizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart File Organizer")
        self.root.geometry("880x640")
        self.root.configure(bg=BG_DARK)
        self.root.minsize(760, 560)

        self.remove_duplicates = tk.BooleanVar(value=True)
        self.dry_run = tk.BooleanVar(value=False)

        self.moved_count = 0
        self.duplicate_count = 0
        self.error_count = 0

        self._build_style()
        self._build_header()
        self._build_folder_row()
        self._build_options_row()
        self._build_stats_row()
        self._build_progress()
        self._build_output()

    # ---------- STYLE ---------- #

    def _build_style(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "TCheckbutton",
            background=BG_DARK,
            foreground=TEXT_LIGHT,
            font=("Segoe UI", 10)
        )
        style.map("TCheckbutton", background=[("active", BG_DARK)])

        style.configure(
            "Horizontal.TProgressbar",
            troughcolor=BG_PANEL,
            background=ACCENT,
            bordercolor=BG_DARK,
            lightcolor=ACCENT,
            darkcolor=ACCENT,
            thickness=14
        )

    # ---------- HEADER ---------- #

    def _build_header(self):
        header = tk.Frame(self.root, bg=BG_DARK)
        header.pack(fill=tk.X, pady=(24, 10), padx=30)

        title = tk.Label(
            header,
            text="📁  Smart File Organizer",
            font=("Segoe UI", 22, "bold"),
            bg=BG_DARK,
            fg=ACCENT
        )
        title.pack(anchor="w")

        subtitle = tk.Label(
            header,
            text="Sort files by type and clean up duplicates — automatically.",
            font=("Segoe UI", 10),
            bg=BG_DARK,
            fg=TEXT_MUTED
        )
        subtitle.pack(anchor="w", pady=(2, 0))

    # ---------- FOLDER SELECT ---------- #

    def _build_folder_row(self):
        card = tk.Frame(self.root, bg=BG_PANEL)
        card.pack(fill=tk.X, padx=30, pady=(10, 12))

        inner = tk.Frame(card, bg=BG_PANEL)
        inner.pack(fill=tk.X, padx=16, pady=16)

        label = tk.Label(
            inner, text="Target folder", font=("Segoe UI", 10, "bold"),
            bg=BG_PANEL, fg=TEXT_MUTED
        )
        label.grid(row=0, column=0, sticky="w", pady=(0, 6))

        self.folder_entry = tk.Entry(
            inner, font=("Segoe UI", 11), bg="#0b1220", fg=TEXT_LIGHT,
            insertbackground=TEXT_LIGHT, relief=tk.FLAT, bd=8
        )
        self.folder_entry.grid(row=1, column=0, sticky="ew", ipady=6)

        browse_btn = tk.Button(
            inner, text="Browse", font=("Segoe UI", 10, "bold"),
            bg=ACCENT, fg="#0b1220", activebackground="#0ea5e9",
            relief=tk.FLAT, padx=18, cursor="hand2",
            command=self.browse_folder
        )
        browse_btn.grid(row=1, column=1, padx=(10, 0))

        inner.grid_columnconfigure(0, weight=1)

    # ---------- OPTIONS ---------- #

    def _build_options_row(self):
        row = tk.Frame(self.root, bg=BG_DARK)
        row.pack(fill=tk.X, padx=30)

        dup_chk = ttk.Checkbutton(
            row, text="Remove duplicate files",
            variable=self.remove_duplicates, style="TCheckbutton"
        )
        dup_chk.pack(side=tk.LEFT)

        dry_chk = ttk.Checkbutton(
            row, text="Dry run (preview only, no changes)",
            variable=self.dry_run, style="TCheckbutton"
        )
        dry_chk.pack(side=tk.LEFT, padx=(20, 0))

        self.organize_btn = tk.Button(
            row, text="▶  Organize Files", font=("Segoe UI", 12, "bold"),
            bg=ACCENT_GREEN, fg="#0b1220", activebackground="#22c55e",
            relief=tk.FLAT, padx=24, pady=8, cursor="hand2",
            command=self.start_organize
        )
        self.organize_btn.pack(side=tk.RIGHT)

    # ---------- STATS ---------- #

    def _build_stats_row(self):
        stats = tk.Frame(self.root, bg=BG_DARK)
        stats.pack(fill=tk.X, padx=30, pady=16)

        self.moved_card = self._stat_card(stats, "Moved", "0", ACCENT_GREEN)
        self.dup_card = self._stat_card(stats, "Duplicates Removed", "0", ACCENT_RED)
        self.err_card = self._stat_card(stats, "Errors", "0", ACCENT_YELLOW)

        for i in range(3):
            stats.grid_columnconfigure(i, weight=1)

    def _stat_card(self, parent, label_text, value_text, color):
        idx = len(parent.winfo_children()) // 1
        card = tk.Frame(parent, bg=BG_PANEL)
        card.grid(row=0, column=idx, sticky="ew", padx=6, ipady=10)

        value = tk.Label(
            card, text=value_text, font=("Segoe UI", 20, "bold"),
            bg=BG_PANEL, fg=color
        )
        value.pack(pady=(6, 0))

        label = tk.Label(
            card, text=label_text, font=("Segoe UI", 9),
            bg=BG_PANEL, fg=TEXT_MUTED
        )
        label.pack(pady=(0, 6))

        card.value_label = value
        return card

    # ---------- PROGRESS ---------- #

    def _build_progress(self):
        self.progress = ttk.Progressbar(
            self.root, style="Horizontal.TProgressbar",
            orient="horizontal", mode="determinate"
        )
        self.progress.pack(fill=tk.X, padx=30, pady=(0, 12))

    # ---------- OUTPUT LOG ---------- #

    def _build_output(self):
        frame = tk.Frame(self.root, bg=BG_DARK)
        frame.pack(fill=tk.BOTH, expand=True, padx=30, pady=(0, 24))

        self.output_box = tk.Text(
            frame, bg="#0b1220", fg=TEXT_LIGHT, font=("Consolas", 10),
            relief=tk.FLAT, padx=12, pady=10, wrap="word"
        )
        self.output_box.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.output_box.tag_config("moved", foreground=ACCENT_GREEN)
        self.output_box.tag_config("dup", foreground=ACCENT_RED)
        self.output_box.tag_config("error", foreground=ACCENT_YELLOW)
        self.output_box.tag_config("header", foreground=ACCENT, font=("Consolas", 10, "bold"))
        self.output_box.tag_config("muted", foreground=TEXT_MUTED)

        scrollbar = ttk.Scrollbar(frame, command=self.output_box.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.output_box.config(yscrollcommand=scrollbar.set)

    # ---------- LOGIC ---------- #

    def browse_folder(self):
        folder_selected = filedialog.askdirectory()
        if folder_selected:
            self.folder_entry.delete(0, tk.END)
            self.folder_entry.insert(0, folder_selected)

    def log(self, text, tag=None):
        self.output_box.insert(tk.END, text + "\n", tag)
        self.output_box.see(tk.END)

    def update_stats(self):
        self.moved_card.value_label.config(text=str(self.moved_count))
        self.dup_card.value_label.config(text=str(self.duplicate_count))
        self.err_card.value_label.config(text=str(self.error_count))

    def start_organize(self):
        folder_path = self.folder_entry.get().strip()

        if not folder_path or not os.path.isdir(folder_path):
            messagebox.showerror("Error", "Please select a valid folder")
            return

        self.organize_btn.config(state=tk.DISABLED, text="Working...")
        self.output_box.delete(1.0, tk.END)
        self.moved_count = 0
        self.duplicate_count = 0
        self.error_count = 0
        self.update_stats()

        thread = threading.Thread(target=self.organize_files, args=(folder_path,), daemon=True)
        thread.start()

    def organize_files(self, folder_path):
        dry = self.dry_run.get()
        mode_label = "DRY RUN — no files will be changed" if dry else "LIVE RUN"

        self.log("========== SMART FILE ORGANIZER ==========", "header")
        self.log(f"Mode: {mode_label}\n", "muted")

        files = [f for f in os.listdir(folder_path)
                 if os.path.isfile(os.path.join(folder_path, f))]

        self.progress["maximum"] = max(len(files), 1)
        self.progress["value"] = 0

        hashes = {}

        for file in files:
            file_path = os.path.join(folder_path, file)

            try:
                if self.remove_duplicates.get():
                    file_hash = get_hash(file_path)

                    if file_hash in hashes:
                        if not dry:
                            os.remove(file_path)
                        self.duplicate_count += 1
                        self.log(f"[DUPLICATE REMOVED]  {file}", "dup")
                        self._tick()
                        continue
                    else:
                        hashes[file_hash] = file_path

                extension = os.path.splitext(file)[1].lower()
                destination_name = None

                for folder_name, extensions in FILE_TYPES.items():
                    if extension in extensions:
                        destination_name = folder_name
                        break

                if destination_name is None:
                    destination_name = "Others"

                if not dry:
                    destination_folder = os.path.join(folder_path, destination_name)
                    os.makedirs(destination_folder, exist_ok=True)
                    shutil.move(file_path, os.path.join(destination_folder, file))

                self.moved_count += 1
                self.log(f"[MOVED] {file}  --->  {destination_name}", "moved")

            except Exception as e:
                self.error_count += 1
                self.log(f"[ERROR] {file}: {e}", "error")

            self._tick()

        self.log("\n=========================================", "header")
        self.log(f"Files Organized     : {self.moved_count}")
        self.log(f"Duplicates Removed  : {self.duplicate_count}")
        self.log(f"Errors              : {self.error_count}")
        self.log("=========================================", "header")

        self.update_stats()
        self.organize_btn.config(state=tk.NORMAL, text="▶  Organize Files")

        messagebox.showinfo(
            "Completed",
            "Dry run finished — no files were changed." if dry else "Files organized successfully!"
        )

    def _tick(self):
        self.progress["value"] += 1
        self.update_stats()
        self.root.update_idletasks()


# ---------------- MAIN ---------------- #

if __name__ == "__main__":
    root = tk.Tk()
    app = FileOrganizerApp(root)
    root.mainloop()