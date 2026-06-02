from wallhaven_downloader import WallhavenScraper
import unittest

class TestScraper(unittest.TestCase):
    def setUp(self):
        # Using periwrinkles as the test subject
        self.scraper = WallhavenScraper("periwrinkles")

    def test_get_collections(self):
        collections = self.scraper.get_collections()
        self.assertIsInstance(collections, list)
        if collections:
            self.assertIn('id', collections[0])
            self.assertIn('name', collections[0])
            print(f"DEBUG: Found collections: {[c['name'] for c in collections]}")

    def test_metadata_scraping(self):
        # Test a known wallpaper ID
        wp_id = "zyo2xy" 
        metadata = self.scraper.scrape_metadata(wp_id)
        self.assertIsNotNone(metadata)
        self.assertEqual(metadata['id'], wp_id)
        self.assertIsInstance(metadata['tags'], list)
        self.assertTrue(len(metadata['tags']) > 0)
        print(f"DEBUG: Scraped tags for {wp_id}: {metadata['tags'][:5]}...")

    def test_gallery_scraping(self):
        # Test first page of uploads
        url = "https://wallhaven.cc/user/periwrinkles/uploads"
        wallpapers = self.scraper.scrape_gallery_page(url, page=1)
        self.assertIsInstance(wallpapers, list)
        if wallpapers:
            self.assertIn('id', wallpapers[0])
            self.assertIn('image_url', wallpapers[0])
            self.assertTrue(wallpapers[0]['image_url'].startswith("https://w.wallhaven.cc/full/"))
            print(f"DEBUG: Found {len(wallpapers)} wallpapers on first page.")

if __name__ == "__main__":
    unittest.main()
# Updated
# Updated
