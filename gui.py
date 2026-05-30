import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import queue
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

# Import our core logic
from wallhaven_downloader import WallhavenScraper, WallpaperDownloader

class WallhavenGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Wallhaven Batch Downloader")
        self.root.geometry("700x600")
        self.root.minsize(600, 500)
        
        self.scraper = None
        self.downloader = WallpaperDownloader("downloads")
        self.collections = []
        self.msg_queue = queue.Queue()
        
        self._setup_styles()
        self._create_widgets()
        self._check_queue()

    def _setup_styles(self):
        style = ttk.Style()
        style.configure("TButton", padding=5)
        style.configure("Header.TLabel", font=("Helvetica", 16, "bold"))
        style.configure("Subheader.TLabel", font=("Helvetica", 10, "italic"))

    def _create_widgets(self):
        # Main Container
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Header
        header_label = ttk.Label(main_frame, text="Wallhaven Downloader", style="Header.TLabel")
        header_label.pack(pady=(0, 10))

        # Username Input Section
        user_frame = ttk.LabelFrame(main_frame, text=" User Account ", padding="10")
        user_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(user_frame, text="Username:").pack(side=tk.LEFT, padx=5)
        self.username_entry = ttk.Entry(user_frame)
        self.username_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        self.fetch_btn = ttk.Button(user_frame, text="Fetch Collections", command=self.fetch_collections)
        self.fetch_btn.pack(side=tk.LEFT, padx=5)

        # Collections Selection Section
        col_frame = ttk.LabelFrame(main_frame, text=" Collections & Options ", padding="10")
        col_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        options_frame = ttk.Frame(col_frame)
        options_frame.pack(fill=tk.X, pady=5)
        
        self.download_uploads_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="Include User Uploads", variable=self.download_uploads_var).pack(side=tk.LEFT, padx=5)
        
        self.download_favs_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(options_frame, text="Download All Favorites", variable=self.download_favs_var, command=self._toggle_listbox).pack(side=tk.LEFT, padx=5)

        self.scrape_tags_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(options_frame, text="Scrape Tags (Slower)", variable=self.scrape_tags_var).pack(side=tk.LEFT, padx=5)

        ttk.Label(col_frame, text="Or select specific collections:").pack(anchor=tk.W, pady=(10, 2))
        
        self.col_listbox = tk.Listbox(col_frame, selectmode=tk.MULTIPLE, height=6)
        self.col_listbox.pack(fill=tk.BOTH, expand=True, side=tk.LEFT)
        self.col_listbox.config(state=tk.DISABLED)
        
        scrollbar = ttk.Scrollbar(col_frame, orient=tk.VERTICAL, command=self.col_listbox.yview)
        scrollbar.pack(fill=tk.Y, side=tk.RIGHT)
        self.col_listbox.config(yscrollcommand=scrollbar.set)

        # Download Section
        dl_frame = ttk.Frame(main_frame)
        dl_frame.pack(fill=tk.X, pady=10)
        
        self.start_btn = ttk.Button(dl_frame, text="Start Batch Download", command=self.start_download, state=tk.DISABLED)
        self.start_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        self.gallery_btn = ttk.Button(dl_frame, text="Open Gallery (All Downloads)", command=self.generate_gallery)
        self.gallery_btn.pack(side=tk.LEFT, padx=5)

        # Progress Section
        progress_frame = ttk.Frame(main_frame)
        progress_frame.pack(fill=tk.X, pady=5)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=2)
        
        self.status_label = ttk.Label(progress_frame, text="Idle", style="Subheader.TLabel")
        self.status_label.pack(fill=tk.X)

        # Log Section
        log_frame = ttk.LabelFrame(main_frame, text=" Logs ", padding="5")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_area = scrolledtext.ScrolledText(log_frame, height=8, font=("Consolas", 9))
        self.log_area.pack(fill=tk.BOTH, expand=True)

    def _toggle_listbox(self):
        if self.download_favs_var.get():
            self.col_listbox.config(state=tk.DISABLED)
        else:
            self.col_listbox.config(state=tk.NORMAL)

    def log(self, message):
        self.msg_queue.put(("log", message))

    def update_status(self, text):
        self.msg_queue.put(("status", text))

    def update_progress(self, val):
        self.msg_queue.put(("progress", val))

    def _check_queue(self):
        while not self.msg_queue.empty():
            msg_type, content = self.msg_queue.get()
            if msg_type == "log":
                self.log_area.insert(tk.END, content + "\n")
                self.log_area.see(tk.END)
            elif msg_type == "status":
                self.status_label.config(text=content)
            elif msg_type == "progress":
                self.progress_var.set(content)
            elif msg_type == "enable_btn":
                self.start_btn.config(state=tk.NORMAL)
            elif msg_type == "done":
                self.start_btn.config(state=tk.NORMAL)
                self.fetch_btn.config(state=tk.NORMAL)
                messagebox.showinfo("Finished", "Batch download completed!")
        
        self.root.after(100, self._check_queue)

    def fetch_collections(self):
        username = self.username_entry.get().strip()
        if not username:
            messagebox.showwarning("Input Needed", "Please enter a username.")
            return
        
        self.scraper = WallhavenScraper(username)
        self.fetch_btn.config(state=tk.DISABLED)
        self.log(f"Fetching collections for user: {username}...")
        
        def run_fetch():
            try:
                self.collections = self.scraper.get_collections()
                self.root.after(0, self._populate_collections)
            except Exception as e:
                self.log(f"Error: {str(e)}")
                self.msg_queue.put(("done", None))
        
        threading.Thread(target=run_fetch, daemon=True).start()

    def _populate_collections(self):
        self.col_listbox.config(state=tk.NORMAL)
        self.col_listbox.delete(0, tk.END)
        for col in self.collections:
            self.col_listbox.insert(tk.END, f"{col['name']} ({col['id']})")
        
        self.log(f"Found {len(self.collections)} collection(s).")
        self.start_btn.config(state=tk.NORMAL)
        self.fetch_btn.config(state=tk.NORMAL)
        if self.download_favs_var.get():
             self.col_listbox.config(state=tk.DISABLED)

    def start_download(self):
        if not self.scraper:
            messagebox.showerror("Error", "Please fetch user collections first.")
            return
            
        self.start_btn.config(state=tk.DISABLED)
        self.fetch_btn.config(state=tk.DISABLED)
        self.log_area.delete(1.0, tk.END)
        self.progress_var.set(0)
        
        targets = []
        if self.download_uploads_var.get():
            targets.append(('uploads', f"{self.scraper.BASE_URL}/user/{self.scraper.username}/uploads"))
            
        if self.download_favs_var.get():
            for col in self.collections:
                targets.append(('favorites', col))
        else:
            selected_indices = self.col_listbox.curselection()
            for idx in selected_indices:
                targets.append(('favorites', self.collections[idx]))
        
        if not targets:
            messagebox.showwarning("No Selection", "Please select at least one item to download.")
            self.start_btn.config(state=tk.NORMAL)
            self.fetch_btn.config(state=tk.NORMAL)
            return

        threading.Thread(target=self._download_thread, args=(targets,), daemon=True).start()

    def _download_thread(self, targets):
        username = self.scraper.username
        scrape_tags = self.scrape_tags_var.get()
        
        for t_type, t_data in targets:
            if t_type == 'uploads':
                self.update_status(f"Scraping uploads for {username}...")
                wallpapers = self._scrape_all_pages(t_data)
                if wallpapers:
                    self._download_wallpapers(wallpapers, f"{username}/uploads", scrape_tags)
            else:
                col = t_data
                self.update_status(f"Scraping collection: {col['name']}...")
                wallpapers = self._scrape_all_pages(col['url'])
                if wallpapers:
                    self._download_wallpapers(wallpapers, f"{username}/favorites/{col['id']}_{col['name']}", scrape_tags)
        
        self.update_status("All downloads finished.")
        self.msg_queue.put(("done", None))

    def _scrape_all_pages(self, url):
        all_wps = []
        page = 1
        while True:
            self.log(f"  Scraping page {page}...")
            wps = self.scraper.scrape_gallery_page(url, page)
            if not wps:
                break
            all_wps.extend(wps)
            page += 1
            time.sleep(0.5)
        self.log(f"  Found {len(all_wps)} wallpapers.")
        return all_wps

    def _download_wallpapers(self, wallpapers, subpath, scrape_tags):
        dest = self.downloader.download_root / subpath
        dest.mkdir(exist_ok=True, parents=True)
        
        total = len(wallpapers)
        done = 0
        
        self.log(f"  Downloading {total} images to {subpath}...")
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            def download_task(wp):
                metadata = None
                if scrape_tags:
                    metadata = self.scraper.scrape_metadata(wp['id'])
                return self.downloader.download_wallpaper(wp, dest, metadata)

            futures = {executor.submit(download_task, wp): wp for wp in wallpapers}
            for future in as_completed(futures):
                res = future.result()
                done += 1
                self.update_progress((done / total) * 100)
                self.update_status(f"Downloading: {done}/{total}")
                
                if res['status'] == 'success':
                    self.log(f"    OK {res['filename']}")
                elif res['status'] == 'failed':
                    self.log(f"    FAIL {res['filename']} - Error: {res.get('error')}")

    def generate_gallery(self):
        """Single server that reads newly dropped images live - no HTML baking."""
        try:
            import gallery_generator
            url = gallery_generator.start_server(self.downloader.download_root, port=8765, open_browser=True)
            self.log(f"Gallery server running at {url} serving {self.downloader.download_root}")
            messagebox.showinfo("Gallery Server", f"Gallery running at:\n{url}\n\nSingle server reading live from {self.downloader.download_root}\nNewly dropped images appear on Refresh (auto-refresh every 15s). No regeneration needed.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to start gallery server: {str(e)}")

if __name__ == "__main__":
    root = tk.Tk()
    app = WallhavenGUI(root)
    root.mainloop()
