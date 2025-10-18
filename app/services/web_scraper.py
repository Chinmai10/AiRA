"""Web scraping service for extracting content from URLs."""

import requests
from bs4 import BeautifulSoup
from readability import Document
from urllib.parse import urljoin, urlparse
import structlog
from typing import Dict, Any, Optional
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from app.config import settings

logger = structlog.get_logger()


class WebScraper:
    """Web scraper for extracting clean content from URLs."""
    
    def __init__(self):
        self.session = self._create_session()
        self.headers = {
            'User-Agent': settings.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
    
    def _create_session(self) -> requests.Session:
        """Create a requests session with retry strategy."""
        session = requests.Session()
        
        retry_strategy = Retry(
            total=3,
            status_forcelist=[429, 500, 502, 503, 504],
            method_whitelist=["HEAD", "GET", "OPTIONS"],
            backoff_factor=1
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session
    
    def scrape_url(self, url: str) -> Optional[Dict[str, Any]]:
        """Scrape content from a URL."""
        try:
            logger.info("Scraping URL", url=url)
            
            # Validate URL
            if not self._is_valid_url(url):
                logger.error("Invalid URL", url=url)
                return None
            
            # Make request
            response = self.session.get(
                url,
                headers=self.headers,
                timeout=settings.request_timeout,
                allow_redirects=True
            )
            response.raise_for_status()
            
            # Check content length
            if len(response.content) > settings.max_content_length:
                logger.warning("Content too large", 
                             url=url, 
                             content_length=len(response.content))
                return None
            
            # Parse content
            content = self._extract_content(response.text, url)
            
            if not content:
                logger.warning("No content extracted", url=url)
                return None
            
            logger.info("Successfully scraped URL", 
                       url=url, 
                       content_length=len(content.get('content', '')),
                       title=content.get('title', ''))
            
            return content
            
        except requests.exceptions.RequestException as e:
            logger.error("Request failed", url=url, error=str(e))
            return None
        except Exception as e:
            logger.error("Scraping failed", url=url, error=str(e))
            return None
    
    def _is_valid_url(self, url: str) -> bool:
        """Validate URL format and scheme."""
        try:
            parsed = urlparse(url)
            return bool(parsed.scheme and parsed.netloc)
        except Exception:
            return False
    
    def _extract_content(self, html: str, url: str) -> Optional[Dict[str, Any]]:
        """Extract clean content from HTML."""
        try:
            # Use readability to extract main content
            doc = Document(html)
            
            # Extract title
            title = doc.title() or ""
            
            # Extract main content
            content = doc.summary()
            
            if not content:
                # Fallback to BeautifulSoup extraction
                soup = BeautifulSoup(html, 'html.parser')
                
                # Remove script and style elements
                for script in soup(["script", "style"]):
                    script.decompose()
                
                # Get title
                title_tag = soup.find('title')
                title = title_tag.get_text().strip() if title_tag else ""
                
                # Get main content
                main_content = soup.find('main') or soup.find('article') or soup.find('body')
                if main_content:
                    content = main_content.get_text()
                else:
                    content = soup.get_text()
            
            # Clean up content
            content = self._clean_text(content)
            
            if not content or len(content.strip()) < 100:
                logger.warning("Content too short", url=url, content_length=len(content))
                return None
            
            return {
                'title': title.strip(),
                'content': content.strip(),
                'url': url,
                'scraped_at': time.time()
            }
            
        except Exception as e:
            logger.error("Content extraction failed", url=url, error=str(e))
            return None
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text content."""
        if not text:
            return ""
        
        # Split into lines and clean
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            line = line.strip()
            if line and len(line) > 10:  # Filter out very short lines
                cleaned_lines.append(line)
        
        # Join lines with proper spacing
        return '\n\n'.join(cleaned_lines)
