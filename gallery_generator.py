import json
import mimetypes
import threading
import webbrowser
import urllib.parse
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

EXTS = ('.jpg', '.png', '.jpeg', '.webp')

def scan_images(base_dir: Path, relative_to: Path = None):
    """
    Scan base_dir recursively for images and sidecar JSON.
    Returns list of image dicts with paths relative to `relative_to` (defaults to base_dir).
    This is the single source of truth - reads existing data from drive, no network.
    """
    if relative_to is None:
        relative_to = base_dir
    images_data = []
    if not base_dir.exists():
        return images_data
    for img_path in base_dir.rglob("*"):
        if img_path.suffix.lower() not in EXTS:
            continue
        if img_path.name == "gallery.html":
            continue
        if img_path.name == "data.json":
            continue
        if img_path.name == "data.js":
            continue
        json_path = img_path.with_suffix(".json")
        metadata = {}
        if json_path.exists():
            try:
                with open(json_path, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                    if metadata is None:
                        metadata = {}
            except:
                pass
        try:
            rel_path = img_path.relative_to(relative_to)
        except ValueError:
            rel_path = Path(img_path.name)
        parts = rel_path.parts
        username = parts[0] if len(parts) > 1 else "Unknown"
        collection = ""
        if "favorites" in parts:
            try:
                idx = parts.index("favorites")
                if idx + 1 < len(parts):
                    collection = parts[idx + 1]
            except ValueError:
                pass
        elif "uploads" in parts:
            collection = "uploads"
        raw_tags = metadata.get('tags') or []
        tags = [str(t).strip() for t in raw_tags if t]
        images_data.append({
            'path': str(rel_path).replace("\\", "/"),
            'id': str(metadata.get('id') or img_path.stem.replace("wallhaven-", "")),
            'tags': tags,
            'category': str(metadata.get('category') or 'Unknown'),
            'purity': str(metadata.get('purity') or 'Unknown'),
            'resolution': str(metadata.get('resolution') or 'Unknown'),
            'ratio': str(metadata.get('ratio') or 'Unknown'),
            'username': str(username),
            'collection': str(collection),
            '_abs_path': str(img_path),
        })
    return images_data


def get_images_data(download_root, username=None):
    """
    Public API: read existing data from drive without generating HTML.
    If username is given, scans only that user's folder.
    If None, scans entire download_root (global gallery).
    Returns list of dicts.
    """
    base = Path(download_root)
    if username:
        base = base / username
        if not base.exists():
            raise Exception(f"User directory not found: {base}")
        return scan_images(base, relative_to=base)
    else:
        return scan_images(base, relative_to=base)


# Single gallery app HTML - no baking, fetches /api/images live
GALLERY_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Wallhaven Library</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #09090b;
            --card-bg: #18181b;
            --accent: #3b82f6;
            --accent-glow: rgba(59, 130, 246, 0.5);
            --text-main: #f4f4f5;
            --text-muted: #a1a1aa;
            --border: #27272a;
            --glass: rgba(24, 24, 27, 0.8);
        }
        * { box-sizing: border-box; }
        body { background-color: var(--bg); color: var(--text-main); font-family: 'Outfit', sans-serif; margin: 0; padding: 0; min-height: 100vh; }
        header { padding: 60px 20px 40px; text-align: center; background: radial-gradient(circle at top, #1e1e2e 0%, transparent 70%); }
        h1 { font-size: 3rem; font-weight: 700; margin: 0; background: linear-gradient(to bottom, #ffffff, #a1a1aa); -webkit-background-clip: text; -webkit-text-fill-color: transparent; letter-spacing: -0.05em; }
        .stats { margin-top: 15px; font-size: 1rem; color: var(--text-muted); font-weight: 300; }
        #count { color: var(--text-main); font-weight: 600; }
        .container { max-width: 1400px; margin: 0 auto; padding: 0 40px 60px; }
        .controls { position: sticky; top: 20px; z-index: 100; background: var(--glass); backdrop-filter: blur(12px); border: 1px solid var(--border); border-radius: 20px; padding: 24px; margin-bottom: 40px; box-shadow: 0 10px 30px rgba(0,0,0,0.5); }
        .search-wrapper { position: relative; margin-bottom: 20px; display: flex; gap: 10px; }
        .search-box { flex: 1; background: #09090b; border: 1px solid var(--border); padding: 16px 20px; border-radius: 12px; color: white; font-size: 1.1rem; transition: all 0.3s ease; outline: none; }
        .search-box:focus { border-color: var(--accent); box-shadow: 0 0 0 4px var(--accent-glow); }
        .refresh-btn { background: var(--accent); color: white; border: none; padding: 0 20px; border-radius: 12px; cursor: pointer; font-weight: 600; white-space: nowrap; }
        .refresh-btn:hover { opacity: 0.9; }
        .filter-row { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin-bottom: 12px; }
        .filter-label { font-size: 0.8rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; margin-right: 6px; }
        .tag-cloud { display: flex; flex-wrap: wrap; gap: 8px; max-height: 120px; overflow-y: auto; padding-right: 10px; }
        .tag-cloud::-webkit-scrollbar { width: 4px; } .tag-cloud::-webkit-scrollbar-thumb { background: var(--border); border-radius: 10px; }
        .tag-pill { background: #27272a; border: 1px solid transparent; padding: 6px 14px; border-radius: 99px; font-size: 0.85rem; cursor: pointer; transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1); color: var(--text-muted); user-select: none; }
        .tag-pill:hover { background: #3f3f46; color: var(--text-main); }
        .tag-pill.active { background: var(--accent); color: white; box-shadow: 0 4px 12px var(--accent-glow); }
        .tag-pill.user-pill.active { background: #10b981; box-shadow: 0 4px 12px rgba(16, 185, 129, 0.5); }
        .gallery { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 30px; }
        .card { background: var(--card-bg); border: 1px solid var(--border); border-radius: 16px; overflow: hidden; transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1); display: flex; flex-direction: column; }
        .card:hover { transform: translateY(-8px); border-color: #3f3f46; box-shadow: 0 20px 40px rgba(0,0,0,0.4); }
        .img-container { width: 100%; aspect-ratio: 16/10; overflow: hidden; cursor: zoom-in; background: #09090b; }
        .card img { width: 100%; height: 100%; object-fit: cover; transition: transform 0.6s ease; }
        .card:hover img { transform: scale(1.05); }
        .card-body { padding: 20px; flex-grow: 1; display: flex; flex-direction: column; }
        .card-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
        .card-id { font-weight: 700; color: var(--accent); font-size: 0.9rem; }
        .resolution { font-size: 0.8rem; color: var(--text-muted); background: #27272a; padding: 2px 8px; border-radius: 4px; }
        .meta-row { display: flex; gap: 15px; font-size: 0.85rem; color: var(--text-muted); margin-bottom: 15px; }
        .meta-item b { color: var(--text-main); font-weight: 500; }
        .card-tags { display: flex; flex-wrap: wrap; gap: 6px; margin-top: auto; }
        .mini-tag { font-size: 0.75rem; color: var(--text-muted); background: rgba(255,255,255,0.03); padding: 3px 8px; border-radius: 6px; border: 1px solid var(--border); }
        .modal { display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%; background: rgba(9, 9, 11, 0.98); z-index: 1000; justify-content: center; align-items: center; padding: 40px; cursor: zoom-out; animation: fadeIn 0.3s ease; }
        @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
        .modal img { max-width: 100%; max-height: 100%; object-fit: contain; border-radius: 8px; box-shadow: 0 30px 60px rgba(0,0,0,0.8); }
        [hidden] { display: none !important; }
        .empty { text-align: center; padding: 60px; color: var(--text-muted); grid-column: 1 / -1; }
    </style>
</head>
<body>
    <header>
        <h1>Wallhaven Library</h1>
        <div class="stats"><span id="count">0</span> Wallpapers &bull; <span id="userCount">0</span> users &bull; <span id="tagCount">0</span> tags &bull; live from drive</div>
    </header>
    <div class="container">
        <section class="controls">
            <div class="search-wrapper">
                <input type="text" class="search-box" id="search" placeholder="Search IDs, tags, categories, users...">
                <button class="refresh-btn" onclick="loadData()">Refresh</button>
            </div>
            <div class="filter-row" id="userRow" hidden><span class="filter-label">Users:</span><div id="userCloud" style="display:flex; flex-wrap:wrap; gap:8px;"></div></div>
            <div class="tag-cloud" id="tagCloud"></div>
        </section>
        <main class="gallery" id="gallery"></main>
    </div>
    <div class="modal" id="modal" onclick="closeModal()"><img id="modalImg" src=""></div>
    <script>
        let allImages = [];
        let activeTags = new Set();
        let activeUsers = new Set();
        const galleryEl = document.getElementById('gallery');
        const countEl = document.getElementById('count');
        const userCountEl = document.getElementById('userCount');
        const tagCountEl = document.getElementById('tagCount');
        const tagCloud = document.getElementById('tagCloud');
        const userCloud = document.getElementById('userCloud');
        const userRow = document.getElementById('userRow');
        const searchInput = document.getElementById('search');

        function esc(s){ return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }

        async function loadData(){
            try{
                const res = await fetch('/api/images', {cache: 'no-store'});
                if(!res.ok) throw new Error(res.statusText);
                allImages = await res.json();
                buildFilters();
                render();
            }catch(e){
                galleryEl.innerHTML = '<div class="empty">Failed to load images. Is the server running?<br>'+esc(e.message)+'</div>';
                console.error(e);
            }
        }

        function buildFilters(){
            const tags = new Set();
            const users = new Set();
            allImages.forEach(img => {
                (img.tags||[]).forEach(t=>tags.add(t));
                if(img.username) users.add(img.username);
            });
            const sortedTags = Array.from(tags).sort();
            const sortedUsers = Array.from(users).sort();
            tagCountEl.textContent = sortedTags.length;
            userCountEl.textContent = sortedUsers.length;
            tagCloud.innerHTML = sortedTags.map(t => `<span class="tag-pill" data-tag="${esc(t)}">${esc(t)}</span>`).join('');
            if(sortedUsers.length){
                userRow.hidden = false;
                userCloud.innerHTML = sortedUsers.map(u => `<span class="tag-pill user-pill" data-user="${esc(u)}">${esc(u)}</span>`).join('');
            } else {
                userRow.hidden = true;
            }
            tagCloud.querySelectorAll('.tag-pill').forEach(pill=>{
                pill.addEventListener('click', ()=>{
                    const tag = pill.dataset.tag;
                    if(activeTags.has(tag)){ activeTags.delete(tag); pill.classList.remove('active'); } else { activeTags.add(tag); pill.classList.add('active'); }
                    render();
                });
            });
            userCloud.querySelectorAll('.user-pill').forEach(pill=>{
                pill.addEventListener('click', ()=>{
                    const u = pill.dataset.user;
                    if(activeUsers.has(u)){ activeUsers.delete(u); pill.classList.remove('active'); } else { activeUsers.add(u); pill.classList.add('active'); }
                    render();
                });
            });
        }

        function render(){
            const query = searchInput.value.toLowerCase().trim();
            let visible = 0;
            const html = allImages.map(img=>{
                const tags = img.tags||[];
                const allText = [img.id, img.category, img.purity, img.username, img.collection, ...tags].join(' ').toLowerCase();
                const matchesSearch = !query || allText.includes(query);
                const matchesTags = activeTags.size===0 || Array.from(activeTags).every(t=>tags.includes(t));
                const matchesUser = activeUsers.size===0 || activeUsers.has(img.username);
                if(!(matchesSearch && matchesTags && matchesUser)) return '';
                visible++;
                const mini = tags.slice(0,6).map(t=>`<span class="mini-tag">${esc(t)}</span>`).join('') + (tags.length>6?`<span class="mini-tag">+${tags.length-6}</span>`:'');
                // image src is /<path> served from download_root
                const src = '/' + img.path;
                return `
                <div class="card" data-id="${esc(img.id)}">
                    <div class="img-container" onclick="openModal('${esc(src)}')">
                        <img src="${esc(src)}" loading="lazy" alt="Wallhaven ${esc(img.id)}">
                    </div>
                    <div class="card-body">
                        <div class="card-header">
                            <span class="card-id">#${esc(img.id)}</span>
                            <span class="resolution">${esc(img.resolution)}</span>
                        </div>
                        <div class="meta-row">
                            <span class="meta-item"><b>${esc(img.category)}</b></span>
                            <span class="meta-item">${esc(img.purity)}</span>
                            <span class="meta-item" style="margin-left:auto; color: var(--accent);">${esc(img.username||'')}</span>
                        </div>
                        <div class="card-tags">${mini}</div>
                    </div>
                </div>`;
            }).join('');
            galleryEl.innerHTML = html || '<div class="empty">No wallpapers found. Download some and click Refresh.</div>';
            countEl.textContent = visible;
        }

        searchInput.addEventListener('input', render);
        function openModal(src){ const m=document.getElementById('modal'); document.getElementById('modalImg').src=src; m.style.display='flex'; document.body.style.overflow='hidden'; }
        function closeModal(){ document.getElementById('modal').style.display='none'; document.body.style.overflow='auto'; }
        document.addEventListener('keydown', e=>{ if(e.key==='Escape') closeModal(); });
        // auto-refresh every 15s for newly dropped images
        setInterval(loadData, 15000);
        loadData();
    </script>
</body>
</html>
"""

class GalleryHandler(BaseHTTPRequestHandler):
    download_root = Path("downloads")
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        # gallery app
        if path in ("/", "/index.html", "/gallery", "/gallery.html"):
            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(GALLERY_HTML.encode("utf-8"))
            return
        # live API - scans drive on every request, no baking
        if path in ("/api/images", "/api/data", "/data.json"):
            try:
                data = get_images_data(str(self.download_root))
                clean = [{k: v for k, v in d.items() if not k.startswith("_")} for d in data]
                body = json.dumps(clean).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(body)
            except Exception as e:
                self.send_error(500, str(e))
            return
        # serve image/files from download_root
        # strip leading / and URL decode
        rel = urllib.parse.unquote(path.lstrip("/"))
        # prevent directory traversal
        target = (self.download_root / rel).resolve()
        try:
            root_resolved = self.download_root.resolve()
            if not str(target).startswith(str(root_resolved)):
                self.send_error(403, "Forbidden")
                return
        except:
            pass
        if target.is_file():
            ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            self.send_response(200)
            self.send_header("Content-type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(target.stat().st_size))
            self.end_headers()
            with open(target, "rb") as f:
                while True:
                    chunk = f.read(8192)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
            return
        self.send_error(404, "Not found: " + esc_path(path))

    def log_message(self, format, *args):
        # quiet or print to console
        print("%s - - [%s] %s" % (self.client_address[0], self.log_date_time_string(), format%args))

def esc_path(s):
    import html
    return html.escape(s)

_server = None
_server_thread = None
_server_port = None

def start_server(download_root="downloads", port=8765, open_browser=False):
    """Start single gallery server that reads newly dropped images live. Returns URL."""
    global _server, _server_thread, _server_port
    download_root = Path(download_root)
    download_root.mkdir(parents=True, exist_ok=True)
    # if already running on same port and root, reuse
    if _server and _server_thread and _server_thread.is_alive() and _server_port == port:
        url = f"http://localhost:{port}"
        if open_browser:
            try:
                webbrowser.open(url)
            except:
                pass
        return url
    # stop old if port changed
    if _server:
        try:
            _server.shutdown()
            _server.server_close()
        except:
            pass
        _server = None
        _server_thread = None
    # find free port if requested port in use
    import socket
    def is_free(p):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            s.bind(("localhost", p))
            s.close()
            return True
        except:
            return False
    orig_port = port
    for _ in range(10):
        if is_free(port):
            break
        port += 1
    GalleryHandler.download_root = download_root
    try:
        _server = ThreadingHTTPServer(("127.0.0.1", port), GalleryHandler)
        _server_port = port
        _server_thread = threading.Thread(target=_server.serve_forever, daemon=True)
        _server_thread.start()
        url = f"http://localhost:{port}"
        print(f"Gallery server running at {url} serving {download_root.resolve()}")
        if open_browser:
            try:
                webbrowser.open(url)
            except:
                pass
        return url
    except Exception as e:
        raise Exception(f"Failed to start server on port {orig_port}: {e}")

def stop_server():
    global _server, _server_thread
    if _server:
        try:
            _server.shutdown()
            _server.server_close()
        except:
            pass
        _server = None
        _server_thread = None

# Deprecated wrappers - kept for backwards compat, now they just ensure server/data without baking
def generate_data_json(download_root, username=None):
    """Deprecated: server now reads live, but kept to write data.json if needed."""
    images_data = get_images_data(download_root, username)
    clean = [{k: v for k, v in img.items() if not k.startswith('_')} for img in images_data]
    base = Path(download_root) / (username if username else "")
    out = base / "data.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(clean, f, indent=2)
    # also write data.js for file:// fallback
    out_js = base / "data.js"
    with open(out_js, 'w', encoding='utf-8') as f:
        f.write("window.GALLERY_DATA = " + json.dumps(clean) + ";")
    return str(out)

def generate_global_gallery(download_root):
    """Deprecated - previously baked HTML per generation. Now just starts live server and writes data.json for compat."""
    # For compat, write data.json but HTML is now served live, not baked
    generate_data_json(download_root)
    # also ensure a static gallery.html exists for file:// opening without server (optional)
    p = Path(download_root) / "gallery.html"
    # write static app HTML so file:// open still works if user double clicks
    try:
        with open(p, 'w', encoding='utf-8') as f:
            f.write(GALLERY_HTML)
    except:
        pass
    return str(p)

def generate_for_user(username, download_root):
    """Deprecated per-user baking. Now just writes per-user data.json."""
    return generate_data_json(download_root, username)

if __name__ == "__main__":
    import sys
    import argparse
    parser = argparse.ArgumentParser(description="Wallhaven Gallery Server - reads newly dropped images live from drive")
    parser.add_argument("download_root", nargs="?", default="downloads", help="download root to serve")
    parser.add_argument("--port", type=int, default=8765, help="port")
    parser.add_argument("--no-browser", action="store_true", help="do not open browser")
    args = parser.parse_args()
    url = start_server(args.download_root, args.port, open_browser=not args.no_browser)
    print(f"Serving {Path(args.download_root).resolve()} at {url}")
    print("Press Ctrl+C to stop")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        stop_server()
        print("Stopped")
