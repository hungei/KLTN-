# full_crawler.py - CRAWL TOÀN BỘ SẢN PHẨM + HÌNH ẢNH + THÔNG SỐ CHI TIẾT
import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
import time
import json
import pandas as pd
import os
import re
from urllib.parse import urljoin, urlparse
import random
from datetime import datetime
from pathlib import Path
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
from queue import Queue
import hashlib

print("=" * 80)
print("🚀 CRAWLER TOÀN DIỆN - THU THẬP TẤT CẢ DỮ LIỆU SẢN PHẨM")
print("=" * 80)

# ==================== CONFIG ====================
CONFIG = {
    'download_images': True,  # Tải ảnh về máy
    'max_workers': 3,  # Số luồng tải ảnh song song
    'delay_between_pages': 2,  # Delay giữa các trang
    'delay_between_products': 1,  # Delay giữa các sản phẩm
    'output_dir': 'crawled_data',  # Thư mục lưu dữ liệu
    'images_dir': 'images',  # Thư mục lưu ảnh
}

# Tạo thư mục
Path(CONFIG['output_dir']).mkdir(exist_ok=True)
Path(CONFIG['images_dir']).mkdir(exist_ok=True)

# Headers
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7',
    'Accept-Encoding': 'gzip, deflate, br',
}

# ==================== DATABASE CLASS ====================
class ProductDatabase:
    """Quản lý lưu trữ dữ liệu sản phẩm"""
    
    def __init__(self, site_name):
        self.site_name = site_name
        self.products = []
        self.lock = threading.Lock()
        
    def add_product(self, product):
        with self.lock:
            # Kiểm tra trùng lặp
            if not any(p['url'] == product['url'] for p in self.products):
                self.products.append(product)
                
    def save(self):
        site_dir = Path(CONFIG['output_dir']) / self.site_name
        site_dir.mkdir(exist_ok=True)
        
        # Lưu JSON
        json_path = site_dir / f'{self.site_name}_products.json'
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(self.products, f, ensure_ascii=False, indent=2)
        
        # Lưu CSV
        if self.products:
            # Flatten thông số kỹ thuật
            flat_products = []
            for p in self.products:
                flat_p = {
                    'name': p.get('name', ''),
                    'price': p.get('price', ''),
                    'url': p.get('url', ''),
                    'category': p.get('category', ''),
                    'description': p.get('description', '')[:500],  # Giới hạn độ dài
                    'image_count': len(p.get('images', [])),
                    'images': json.dumps(p.get('images', []), ensure_ascii=False),
                    'specifications': json.dumps(p.get('specifications', {}), ensure_ascii=False),
                }
                flat_products.append(flat_p)
            
            df = pd.DataFrame(flat_products)
            csv_path = site_dir / f'{self.site_name}_products.csv'
            df.to_csv(csv_path, index=False, encoding='utf-8-sig')
        
        print(f"✅ Đã lưu {len(self.products)} sản phẩm của {self.site_name}")
        return json_path
    
    def get_count(self):
        return len(self.products)

# ==================== IMAGE DOWNLOADER ====================
class ImageDownloader:
    """Tải ảnh sản phẩm"""
    
    def __init__(self, site_name):
        self.site_name = site_name
        self.image_dir = Path(CONFIG['images_dir']) / site_name
        self.image_dir.mkdir(parents=True, exist_ok=True)
        self.downloaded = set()
        
    def download_image(self, url, product_id):
        """Tải một ảnh"""
        try:
            # Tạo tên file từ URL hash
            url_hash = hashlib.md5(url.encode()).hexdigest()[:12]
            ext = url.split('?')[0].split('.')[-1][:4]
            if ext not in ['jpg', 'jpeg', 'png', 'webp', 'gif']:
                ext = 'jpg'
            
            filename = f"{product_id}_{url_hash}.{ext}"
            filepath = self.image_dir / filename
            
            if filepath.exists():
                return str(filepath)
            
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 200:
                with open(filepath, 'wb') as f:
                    f.write(response.content)
                return str(filepath)
        except:
            pass
        return None
    
    def download_all(self, images, product_id):
        """Tải tất cả ảnh của một sản phẩm"""
        downloaded = []
        for img_url in images[:10]:  # Giới hạn 10 ảnh/sản phẩm
            if img_url not in self.downloaded:
                path = self.download_image(img_url, product_id)
                if path:
                    downloaded.append(path)
                    self.downloaded.add(img_url)
        return downloaded

# ==================== BASE CRAWLER ====================
class BaseCrawler:
    """Crawler cơ bản với Selenium"""
    
    def __init__(self, site_name, base_url):
        self.site_name = site_name
        self.base_url = base_url
        self.db = ProductDatabase(site_name)
        self.image_downloader = ImageDownloader(site_name) if CONFIG['download_images'] else None
        self.driver = None
        self.product_urls = set()
        
    def init_driver(self):
        """Khởi tạo Selenium driver"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument(f'user-agent={HEADERS["User-Agent"]}')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-logging"])
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.wait = WebDriverWait(self.driver, 10)
        
    def quit_driver(self):
        if self.driver:
            self.driver.quit()
    
    def scroll_page(self):
        """Cuộn trang để load lazy content"""
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        while True:
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
    
    def extract_product_urls_from_page(self, soup):
        """Trích xuất URLs sản phẩm từ trang - Cần override"""
        raise NotImplementedError
    
    def parse_product_detail(self, url):
        """Parse chi tiết sản phẩm - Cần override"""
        raise NotImplementedError
    
    def collect_all_product_urls(self):
        """Thu thập TẤT CẢ URLs sản phẩm"""
        print(f"\n📋 Đang thu thập danh sách sản phẩm từ {self.site_name}...")
        
        self.init_driver()
        
        # Bắt đầu từ trang chủ
        self.driver.get(self.base_url)
        time.sleep(3)
        self.scroll_page()
        
        soup = BeautifulSoup(self.driver.page_source, 'html.parser')
        urls = self.extract_product_urls_from_page(soup)
        self.product_urls.update(urls)
        
        print(f"  Đã tìm thấy {len(self.product_urls)} URLs sản phẩm")
        self.quit_driver()
        
        return list(self.product_urls)
    
    def crawl_all_products(self):
        """Crawl chi tiết tất cả sản phẩm"""
        urls = self.collect_all_product_urls()
        
        if not urls:
            print(f"  ⚠️ Không tìm thấy sản phẩm nào từ {self.site_name}")
            return
        
        print(f"\n🔍 Bắt đầu crawl chi tiết {len(urls)} sản phẩm từ {self.site_name}...")
        
        self.init_driver()
        
        for idx, url in enumerate(urls, 1):
            try:
                print(f"  [{idx}/{len(urls)}] Đang crawl: {url}")
                
                product = self.parse_product_detail(url)
                if product:
                    self.db.add_product(product)
                    
                    # Tải ảnh
                    if CONFIG['download_images'] and product.get('images'):
                        img_paths = self.image_downloader.download_all(
                            product['images'], 
                            product.get('id', str(idx))
                        )
                        product['local_images'] = img_paths
                
                time.sleep(random.uniform(CONFIG['delay_between_products'], 
                                         CONFIG['delay_between_products'] + 1))
                
            except Exception as e:
                print(f"    ❌ Lỗi: {e}")
                continue
        
        self.quit_driver()
        
        # Lưu dữ liệu
        self.db.save()
        print(f"\n✅ Hoàn thành crawl {self.site_name}: {self.db.get_count()} sản phẩm")

# ==================== CELLPHONES CRAWLER ====================
class CellphonesCrawler(BaseCrawler):
    def __init__(self):
        super().__init__('cellphones', 'https://cellphones.com.vn/')
        
    def extract_product_urls_from_page(self, soup):
        urls = set()
        # Tìm tất cả links sản phẩm
        for link in soup.find_all('a', href=True):
            href = link.get('href', '')
            # Pattern URLs sản phẩm của Cellphones
            if re.search(r'/mobile/|/laptop/|/tablet/|/phu-kien/|/dong-ho/', href):
                if not any(x in href for x in ['#', 'javascript:', 'tel:']):
                    full_url = urljoin(self.base_url, href)
                    if 'cellphones.com.vn' in full_url:
                        urls.add(full_url)
        return urls
    
    def parse_product_detail(self, url):
        """Parse chi tiết sản phẩm Cellphones"""
        self.driver.get(url)
        time.sleep(3)
        
        # Cuộn để load đầy đủ nội dung
        self.scroll_page()
        
        soup = BeautifulSoup(self.driver.page_source, 'html.parser')
        
        product = {
            'id': hashlib.md5(url.encode()).hexdigest()[:10],
            'url': url,
            'source': 'cellphones.com.vn',
            'timestamp': datetime.now().isoformat(),
        }
        
        try:
            # Tên sản phẩm
            name_elem = soup.find('h1')
            if not name_elem:
                name_elem = soup.find(['h1', 'h2'], class_=re.compile(r'product.*name|product.*title', re.I))
            product['name'] = name_elem.get_text(strip=True) if name_elem else ''
            
            # Giá
            price_elem = soup.find(['span', 'p', 'div'], class_=re.compile(r'price|product.*price', re.I))
            if price_elem:
                product['price'] = price_elem.get_text(strip=True)
            else:
                # Tìm trong meta
                meta_price = soup.find('meta', property='product:price:amount')
                product['price'] = meta_price.get('content', '') if meta_price else ''
            
            # Danh mục
            breadcrumb = soup.find(['nav', 'div'], class_=re.compile(r'breadcrumb', re.I))
            if breadcrumb:
                links = breadcrumb.find_all('a')
                product['category'] = ' > '.join([a.get_text(strip=True) for a in links])
            
            # Mô tả
            desc_elem = soup.find(['div', 'article'], class_=re.compile(r'description|product.*content|product.*detail', re.I))
            if desc_elem:
                product['description'] = desc_elem.get_text(strip=True, separator='\n')[:3000]
            
            # Hình ảnh
            images = set()
            # Từ thẻ img
            for img in soup.find_all('img'):
                src = img.get('src') or img.get('data-src') or img.get('data-original')
                if src and not any(x in src.lower() for x in ['icon', 'logo', 'banner', 'avatar', '64x64']):
                    full_src = urljoin(url, src)
                    if re.search(r'\.(jpg|jpeg|png|webp)', full_src, re.I):
                        images.add(full_src)
            
            # Từ gallery
            gallery = soup.find(['div', 'ul'], class_=re.compile(r'gallery|product.*image|slider', re.I))
            if gallery:
                for img in gallery.find_all('img'):
                    src = img.get('src') or img.get('data-src')
                    if src:
                        images.add(urljoin(url, src))
            
            product['images'] = list(images)
            
            # Thông số kỹ thuật
            specs = {}
            spec_table = soup.find(['table', 'div', 'ul'], class_=re.compile(r'specification|technical|parameter|specs', re.I))
            
            if spec_table:
                # Dạng table
                rows = spec_table.find_all('tr')
                for row in rows:
                    cols = row.find_all(['td', 'th'])
                    if len(cols) >= 2:
                        key = cols[0].get_text(strip=True)
                        value = cols[1].get_text(strip=True)
                        if key and value:
                            specs[key] = value
                
                # Dạng ul/li
                if not specs:
                    items = spec_table.find_all('li')
                    for item in items:
                        text = item.get_text(strip=True)
                        if ':' in text:
                            key, value = text.split(':', 1)
                            specs[key.strip()] = value.strip()
            
            product['specifications'] = specs
            
        except Exception as e:
            print(f"    ⚠️ Lỗi parse: {e}")
        
        return product

# ==================== PHONGVU CRAWLER ====================
class PhongvuCrawler(BaseCrawler):
    def __init__(self):
        super().__init__('phongvu', 'https://phongvu.vn/')
        
    def extract_product_urls_from_page(self, soup):
        urls = set()
        for link in soup.find_all('a', href=True):
            href = link.get('href', '')
            if '/product/' in href or '/products/' in href:
                if not any(x in href for x in ['#', 'javascript:', 'cart', 'checkout']):
                    full_url = urljoin(self.base_url, href)
                    if 'phongvu.vn' in full_url:
                        urls.add(full_url)
        return urls
    
    def parse_product_detail(self, url):
        self.driver.get(url)
        time.sleep(3)
        self.scroll_page()
        
        soup = BeautifulSoup(self.driver.page_source, 'html.parser')
        
        product = {
            'id': hashlib.md5(url.encode()).hexdigest()[:10],
            'url': url,
            'source': 'phongvu.vn',
            'timestamp': datetime.now().isoformat(),
        }
        
        try:
            # Tên
            name_elem = soup.find('h1') or soup.find(class_=re.compile(r'product.*name|product.*title', re.I))
            product['name'] = name_elem.get_text(strip=True) if name_elem else ''
            
            # Giá
            price_elem = soup.find(class_=re.compile(r'product.*price|price', re.I))
            if not price_elem:
                price_elem = soup.find('meta', property='product:price:amount')
            product['price'] = price_elem.get_text(strip=True) if hasattr(price_elem, 'get_text') else price_elem.get('content', '') if price_elem else ''
            
            # Mô tả
            desc = soup.find(class_=re.compile(r'description|product.*content', re.I))
            product['description'] = desc.get_text(strip=True, separator='\n')[:3000] if desc else ''
            
            # Hình ảnh
            images = set()
            for img in soup.find_all('img'):
                src = img.get('src') or img.get('data-src')
                if src and re.search(r'\.(jpg|jpeg|png|webp)', src, re.I):
                    images.add(urljoin(url, src))
            product['images'] = list(images)
            
            # Thông số
            specs = {}
            spec_rows = soup.find_all(['tr', 'li'], class_=re.compile(r'spec|attribute', re.I))
            for row in spec_rows:
                cols = row.find_all(['td', 'th', 'span', 'div'])
                if len(cols) >= 2:
                    key = cols[0].get_text(strip=True)
                    value = cols[1].get_text(strip=True)
                    if key and value:
                        specs[key] = value
            product['specifications'] = specs
            
        except Exception as e:
            print(f"    ⚠️ Lỗi parse: {e}")
        
        return product

# ==================== TTG SHOP CRAWLER ====================
class TTGShopCrawler(BaseCrawler):
    def __init__(self):
        super().__init__('ttgshop', 'https://ttgshop.vn/')
        
    def extract_product_urls_from_page(self, soup):
        urls = set()
        for link in soup.find_all('a', href=True):
            href = link.get('href', '')
            if '/products/' in href or '/product/' in href:
                full_url = urljoin(self.base_url, href)
                if 'ttgshop.vn' in full_url:
                    urls.add(full_url.split('?')[0])  # Bỏ query params
        return urls
    
    def parse_product_detail(self, url):
        self.driver.get(url)
        time.sleep(3)
        self.scroll_page()
        
        soup = BeautifulSoup(self.driver.page_source, 'html.parser')
        
        product = {
            'id': hashlib.md5(url.encode()).hexdigest()[:10],
            'url': url,
            'source': 'ttgshop.vn',
            'timestamp': datetime.now().isoformat(),
        }
        
        try:
            # Tên
            name_elem = soup.find('h1', class_=re.compile(r'product.*name|product.*title', re.I))
            if not name_elem:
                name_elem = soup.find('h1')
            product['name'] = name_elem.get_text(strip=True) if name_elem else ''
            
            # Giá
            price_elem = soup.find(class_=re.compile(r'price|product.*price', re.I))
            product['price'] = price_elem.get_text(strip=True) if price_elem else ''
            
            # Mô tả
            desc = soup.find(class_=re.compile(r'description|product.*content|tab.*content', re.I))
            product['description'] = desc.get_text(strip=True, separator='\n')[:3000] if desc else ''
            
            # Hình ảnh
            images = set()
            for img in soup.find_all('img'):
                src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
                if src and re.search(r'\.(jpg|jpeg|png|webp)', src, re.I):
                    if not any(x in src.lower() for x in ['icon', 'logo', 'avatar']):
                        images.add(urljoin(url, src))
            product['images'] = list(images)
            
            # Thông số
            specs = {}
            spec_table = soup.find(['table', 'div'], class_=re.compile(r'spec|attribute|parameter', re.I))
            if spec_table:
                for row in spec_table.find_all('tr'):
                    cols = row.find_all(['td', 'th'])
                    if len(cols) >= 2:
                        specs[cols[0].get_text(strip=True)] = cols[1].get_text(strip=True)
            product['specifications'] = specs
            
        except Exception as e:
            print(f"    ⚠️ Lỗi parse: {e}")
        
        return product

# ==================== XGEAR CRAWLER ====================
class XgearCrawler(BaseCrawler):
    def __init__(self):
        super().__init__('xgear', 'https://xgear.net/collections')
        
    def extract_product_urls_from_page(self, soup):
        urls = set()
        for link in soup.find_all('a', href=True):
            href = link.get('href', '')
            if '/products/' in href or '/product/' in href:
                full_url = urljoin('https://xgear.net', href)
                if 'xgear.net' in full_url:
                    urls.add(full_url.split('?')[0])
        return urls
    
    def parse_product_detail(self, url):
        self.driver.get(url)
        time.sleep(3)
        self.scroll_page()
        
        soup = BeautifulSoup(self.driver.page_source, 'html.parser')
        
        product = {
            'id': hashlib.md5(url.encode()).hexdigest()[:10],
            'url': url,
            'source': 'xgear.net',
            'timestamp': datetime.now().isoformat(),
        }
        
        try:
            # Tên
            name_elem = soup.find('h1', class_=re.compile(r'product.*name|product.*title', re.I))
            if not name_elem:
                name_elem = soup.find('h1')
            product['name'] = name_elem.get_text(strip=True) if name_elem else ''
            
            # Giá
            price_elem = soup.find(class_=re.compile(r'price|product.*price', re.I))
            product['price'] = price_elem.get_text(strip=True) if price_elem else ''
            
            # Mô tả
            desc = soup.find(class_=re.compile(r'description|product.*content', re.I))
            product['description'] = desc.get_text(strip=True, separator='\n')[:3000] if desc else ''
            
            # Hình ảnh
            images = set()
            for img in soup.find_all('img'):
                src = img.get('src') or img.get('data-src')
                if src and re.search(r'\.(jpg|jpeg|png|webp)', src, re.I):
                    images.add(urljoin(url, src))
            product['images'] = list(images)
            
            # Thông số
            specs = {}
            spec_rows = soup.find_all(['div', 'li'], class_=re.compile(r'spec|attribute|feature', re.I))
            for row in spec_rows:
                text = row.get_text(strip=True)
                if ':' in text:
                    key, value = text.split(':', 1)
                    specs[key.strip()] = value.strip()
            product['specifications'] = specs
            
        except Exception as e:
            print(f"    ⚠️ Lỗi parse: {e}")
        
        return product

# ==================== MAIN EXECUTION ====================
def main():
    print("\n" + "=" * 80)
    print("📋 BẮT ĐẦU THU THẬP TOÀN BỘ DỮ LIỆU SẢN PHẨM")
    print("=" * 80)
    
    # Danh sách các crawler
    crawlers = [
        CellphonesCrawler(),
        PhongvuCrawler(),
        TTGShopCrawler(),
        XgearCrawler(),
    ]
    
    all_stats = {}
    
    for crawler in crawlers:
        try:
            print(f"\n{'='*80}")
            print(f"🔍 ĐANG CRAWL: {crawler.site_name}")
            print(f"{'='*80}")
            
            crawler.crawl_all_products()
            all_stats[crawler.site_name] = crawler.db.get_count()
            
        except Exception as e:
            print(f"\n❌ LỖI CRAWL {crawler.site_name}: {e}")
            all_stats[crawler.site_name] = 0
    
    # Tổng kết
    print("\n" + "=" * 80)
    print("📊 TỔNG KẾT CUỐI CÙNG")
    print("=" * 80)
    
    total = 0
    for site, count in all_stats.items():
        print(f"  ✅ {site}: {count} sản phẩm")
        total += count
    
    print(f"\n  🎯 TỔNG CỘNG: {total} sản phẩm từ 4 websites")
    print(f"  📁 Dữ liệu đã lưu trong thư mục: {CONFIG['output_dir']}/")
    print(f"  🖼️  Ảnh đã lưu trong thư mục: {CONFIG['images_dir']}/")
    
    # Lưu thống kê
    stats_path = Path(CONFIG['output_dir']) / 'crawl_stats.json'
    with open(stats_path, 'w', encoding='utf-8') as f:
        json.dump({
            'timestamp': datetime.now().isoformat(),
            'total_products': total,
            'sites': all_stats
        }, f, ensure_ascii=False, indent=2)
    
    print(f"\n✅ HOÀN THÀNH! File thống kê: {stats_path}")

if __name__ == "__main__":
    main()