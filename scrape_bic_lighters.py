#!/usr/bin/env python3
import requests
import json
import os
from urllib.parse import urljoin, urlparse
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

def setup_driver():
    """Setup Chrome driver with options"""
    options = Options()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    try:
        driver = webdriver.Chrome(options=options)
        return driver
    except Exception as e:
        print(f"Error setting up Chrome driver: {e}")
        return None

def download_image(url, filename, folder='images'):
    """Download image from URL"""
    if not os.path.exists(folder):
        os.makedirs(folder)
    
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        filepath = os.path.join(folder, filename)
        with open(filepath, 'wb') as f:
            f.write(response.content)
        print(f"Downloaded: {filename}")
        return filepath
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        return None

def scrape_product_page(driver, url, product_name):
    """Scrape a single product page"""
    print(f"Scraping: {url}")
    
    try:
        driver.get(url)
        wait = WebDriverWait(driver, 20)
        
        # Wait for page to load
        time.sleep(3)
        
        # Get product title
        try:
            title = driver.find_element(By.CSS_SELECTOR, "h1.productView-title, h1, .product-title").text
        except:
            title = product_name
        
        # Get product description
        description = ""
        try:
            desc_element = driver.find_element(By.CSS_SELECTOR, ".productView-description, .product-description, .description")
            description = desc_element.text
        except:
            try:
                desc_element = driver.find_element(By.CSS_SELECTOR, ".productView-info, .product-info")
                description = desc_element.text
            except:
                pass
        
        # Get product features
        features = []
        try:
            feature_elements = driver.find_elements(By.CSS_SELECTOR, ".productView-features li, .product-features li, ul li")
            for element in feature_elements:
                text = element.text.strip()
                if text and len(text) > 5:
                    features.append(text)
        except:
            pass
        
        # Get price
        price = ""
        try:
            price_element = driver.find_element(By.CSS_SELECTOR, ".price, .product-price, .productView-price")
            price = price_element.text
        except:
            pass
        
        # Get product images
        images = []
        try:
            img_elements = driver.find_elements(By.CSS_SELECTOR, ".productView-image img, .product-image img, .slick-slide img")
            for img in img_elements:
                src = img.get_attribute('src')
                if src and ('product' in src.lower() or 'bic' in src.lower() or 'lighter' in src.lower()):
                    if src.startswith('//'):
                        src = 'https:' + src
                    elif src.startswith('/'):
                        src = urljoin(url, src)
                    images.append(src)
        except:
            pass
        
        # Remove duplicates and limit images
        images = list(dict.fromkeys(images))[:6]
        
        # Download images
        downloaded_images = []
        for i, img_url in enumerate(images):
            if img_url:
                filename = f"{product_name.lower().replace(' ', '_')}_{i+1}.png"
                downloaded_path = download_image(img_url, filename)
                if downloaded_path:
                    downloaded_images.append(filename)
        
        return {
            'title': title,
            'description': description,
            'features': features,
            'price': price,
            'images': downloaded_images,
            'url': url
        }
        
    except Exception as e:
        print(f"Error scraping {url}: {e}")
        return None

def main():
    """Main scraping function"""
    urls = [
        ("https://munchmakers.com/product/official-bic-logo-lighters-full-color", "BIC Logo Lighters Full Color"),
        ("https://munchmakers.com/product/official-bic-logo-lighters-single-imprint", "BIC Logo Lighters Single Imprint"),
        ("https://munchmakers.com/product/official-bic-lighter-assorted-light-colors", "BIC Lighter Assorted Light Colors"),
        ("https://munchmakers.com/product/official-bic-dark-assorted-dark-colors", "BIC Lighter Assorted Dark Colors")
    ]
    
    driver = setup_driver()
    if not driver:
        print("Failed to setup driver")
        return
    
    all_products = []
    
    try:
        for url, product_name in urls:
            product_data = scrape_product_page(driver, url, product_name)
            if product_data:
                all_products.append(product_data)
            time.sleep(2)  # Be respectful
        
        # Save scraped content
        content = {
            'scraped_date': time.strftime('%Y-%m-%d %H:%M:%S'),
            'products': all_products,
            'category_url': 'https://munchmakers.com/product-category/bic-brand-lighters/'
        }
        
        with open('scraped_bic_content.json', 'w') as f:
            json.dump(content, f, indent=2, ensure_ascii=False)
        
        print(f"Scraping completed! Found {len(all_products)} products")
        print("Content saved to scraped_bic_content.json")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    main()