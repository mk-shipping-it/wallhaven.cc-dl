# Wallhaven.cc Batch Downloader

A Python-based batch downloader for Wallhaven.cc (wallhaven.cc) that allows you to download multiple wallpapers at once with various filtering and pagination options.

## Features

- **Batch Download**: Download multiple wallpapers in a single command
- **Pagination Support**: Navigate through multiple pages of results
- **Category Filtering**: Filter by categories (General, Anime, People, etc.)
- **Resolution Filtering**: Download wallpapers by specific resolutions
- **Sorting Options**: Sort by relevance, random, date added, views, favorites, or downloads
- **Search Support**: Search for wallpapers by tags or keywords
- **Local Gallery Generator**: Generate HTML galleries to browse your downloaded wallpapers
- **Desktop GUI**: Tkinter-based graphical interface for easy use

## Installation

### Prerequisites

- Python 3.7+
- pip (Python package manager)

### Setup

```bash
# Clone the repository
git clone https://github.com/mk-shipping-it/wallhaven.cc-dl.git
cd wallhaven.cc-dl

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Command Line Interface

```bash
# Basic usage - download wallpapers
python wallhaven_downloader.py --search "landscape" --count 20 --output ./wallpapers

# Download with specific category and resolution
python wallhaven_downloader.py --category "anime" --resolution "1920x1080" --count 10

# Download from a specific page
python wallhaven_downloader.py --search "nature" --page 2 --count 15

# Sort by popularity
python wallhaven_downloader.py --sorting "favorites" --count 10
```

### Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--search` | Search query/tags | None |
| `--category` | Category (general, anime, people) | general |
| `--resolution` | Resolution (e.g., 1920x1080) | All |
| `--count` | Number of wallpapers to download | 10 |
| `--page` | Starting page number | 1 |
| `--output` | Output directory | ./downloads |
| `--sorting` | Sort by (relevance, random, date_added, views, favorites, downloads) | relevance |
| `--purity` | Purity filter (sfw, sketchy, nsfw) | sfw |
| `--ratio` | Aspect ratio (e.g., 16x9, 4x3) | All |

### Graphical User Interface

Run the desktop GUI for a more user-friendly experience:

```bash
python gui.py
```

The GUI allows you to:
- Enter search terms
- Select categories and filters
- Choose download location
- View download progress
- Open the local gallery

### Generate Local Gallery

After downloading wallpapers, generate an HTML gallery to browse them:

```bash
python gallery_generator.py --input ./wallpapers --output ./gallery
```

Then open `gallery/index.html` in your web browser.

## Project Structure

```
wallhaven.cc-dl/
├── wallhaven_downloader.py  # Main downloader script
├── gallery_generator.py     # HTML gallery generator
├── gui.py                   # Tkinter GUI interface
├── test_logic.py            # Test suite
├── requirements.txt         # Python dependencies
└── README.md               # This file
```

## Running Tests

```bash
python test_logic.py
```

## Requirements

- `requests` - HTTP requests library
- `Pillow` - Image processing (optional, for thumbnail generation)
- `beautifulsoup4` - HTML parsing (if needed for gallery generation)

## License

Apache License 2.0 - See LICENSE file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Disclaimer

This tool is for personal use only. Please respect Wallhaven.cc's terms of service and only download wallpapers for personal, non-commercial use.