#!/usr/bin/env python3
"""
Wallhaven Batch Downloader Core Logic
"""

import requests
from bs4 import BeautifulSoup
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import time
import sys
from urllib.parse import urljoin

class WallhavenScraper:
    BASE_URL = "https://wallhaven.cc"
    IMAGE_BASE_URL = "https://w.wallhaven.cc/full"
    
    def __init__(self, username):
        self.username = username
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def get_collections(self):
        """Scrape all collections from user's favorites page"""
        url = f"{self.BASE_URL}/user/{self.username}/favorites"
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            return []
        
        soup = BeautifulSoup(response.text, 'html.parser')
        collections = []
        
        collection_links = soup.select('a.collection-inner')
        
        for link in collection_links:
            href = link.get('href')
            if href:
                collection_id = href.split('/')[-1]
                name_elem = link.select_one('.collection-content h3')
                collection_name = name_elem.text.strip() if name_elem else f"collection_{collection_id}"
                
                collections.append({
                    'id': collection_id,
                    'name': collection_name,
                    'url': urljoin(self.BASE_URL, href)
                })
        
        return collections
    
    def scrape_gallery_page(self, url, page=1):
        """Scrape wallpapers from a gallery page (collection or uploads)"""
        page_url = f"{url}?page={page}"
        
        try:
            response = self.session.get(page_url, timeout=10)
            response.raise_for_status()
        except requests.RequestException as e:
            return []
        
        soup = BeautifulSoup(response.text, 'html.parser')
        wallpapers = []
        
        preview_links = soup.select('a.preview')
        
        for link in preview_links:
            href = link.get('href')
            if href:
                wallpaper_id = href.split('/')[-1]
                parent_li = link.find_parent('li')
                is_png = parent_li.select_one('span.png') is not None if parent_li else False
                extension = 'png' if is_png else 'jpg'
                
                wallpapers.append({
                    'id': wallpaper_id,
                    'extension': extension,
                    'image_url': self._construct_image_url(wallpaper_id, extension)
                })
        
        return wallpapers
    
    def scrape_metadata(self, wallpaper_id):
        """Scrape tags and category info from wallpaper page"""
        url = f"{self.BASE_URL}/w/{wallpaper_id}"
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Resolution (usually in h3)
            res_h3 = soup.select_one('h3.showcase-resolution')
            resolution = res_h3.get_text(strip=True) if res_h3 else None

            # Tags
            tag_list = soup.find('ul', id='tags')
            tags = [t.get_text(strip=True) for t in tag_list.find_all('a', class_='tagname')] if tag_list else []

            # Info Sidebar
            sidebar = soup.select_one('aside#wallpaper-sidebar')
            metadata = {
                'id': wallpaper_id,
                'tags': tags,
                'category': None,
                'purity': None,
                'resolution': resolution,
                'ratio': None,
                'added_at': None,
                'views': None,
                'favorites': None
            }
            
            if sidebar:
                # Check for properties in dt/dd pairs
                items = sidebar.find_all(['dt', 'dd'])
                current_key = None
                for item in items:
                    if item.name == 'dt':
                        current_key = item.get_text(strip=True).lower()
                    elif item.name == 'dd' and current_key:
                        val = item.get_text(strip=True)
                        if 'category' in current_key: metadata['category'] = val
                        elif 'purity' in current_key: metadata['purity'] = val
                        elif 'resolution' in current_key and not metadata['resolution']: 
                            metadata['resolution'] = val
                        elif 'ratio' in current_key: metadata['ratio'] = val
                        elif 'views' in current_key: metadata['views'] = val
                        elif 'favorites' in current_key: metadata['favorites'] = val
                        elif 'added' in current_key: metadata['added_at'] = val
                        current_key = None
            
            return metadata
        except Exception:
            return None

    def _construct_image_url(self, wallpaper_id, extension):
        prefix = wallpaper_id[:2]
        return f"{self.IMAGE_BASE_URL}/{prefix}/wallhaven-{wallpaper_id}.{extension}"


class WallpaperDownloader:
    def __init__(self, download_root="downloads", max_workers=5):
        self.download_root = Path(download_root)
        self.download_root.mkdir(exist_ok=True, parents=True)
        self.max_workers = max_workers
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def download_wallpaper(self, wallpaper, folder, metadata=None):
        """Download a single wallpaper and optional metadata"""
        filename = f"wallhaven-{wallpaper['id']}.{wallpaper['extension']}"
        filepath = folder / filename
        json_path = folder / f"wallhaven-{wallpaper['id']}.json"
        
        # Skip if image already exists
        if filepath.exists():
            # If metadata provided, save it anyway if it doesn't exist
            if metadata and not json_path.exists():
                import json
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, indent=4)
            return {'status': 'skipped', 'filename': filename}
        
        url = wallpaper['image_url']
        
        try:
            response = self.session.get(url, timeout=30, stream=True)
            response.raise_for_status()
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            # Save metadata if available
            if metadata:
                import json
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(metadata, f, indent=4)
                    
            return {'status': 'success', 'filename': filename}
        except Exception as e:
            return {'status': 'failed', 'filename': filename, 'error': str(e)}

if __name__ == "__main__":
    print("This file is now a library. Please use gui.py or run it as a module.")
