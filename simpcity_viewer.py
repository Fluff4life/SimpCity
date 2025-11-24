#!/usr/bin/env python3
"""
SimpCity Fullscreen Media Viewer
A seamless fullscreen viewer for browsing media content on simpcity.cr
Features:
- Fullscreen media viewing (images and videos)
- Arrow key navigation between posts
- Auto-load next pages
- High-quality media loading
- Preloading for seamless experience
"""

import time
import sys
import undetected_chromedriver as uc
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.by import By
from selenium.common.exceptions import WebDriverException

# The JavaScript code that will be injected into the page
VIEWER_JS = '''
(function() {
    // Prevent multiple initializations
    if (window.simpCityViewerInitialized) return;
    window.simpCityViewerInitialized = true;

    // Configuration
    const CONFIG = {
        preloadCount: 3,  // Number of media items to preload ahead
        transitionSpeed: 150,  // ms for transitions
        autoLoadThreshold: 5,  // Load next page when this many items remain
    };

    // State management
    const state = {
        mediaItems: [],
        currentIndex: 0,
        isViewerOpen: false,
        isLoading: false,
        currentPage: 1,
        hasNextPage: true,
        preloadedMedia: new Set(),
    };

    // Create viewer elements
    function createViewer() {
        // Main overlay container
        const overlay = document.createElement('div');
        overlay.id = 'simp-viewer-overlay';
        overlay.innerHTML = `
            <div id="simp-viewer-backdrop"></div>
            <div id="simp-viewer-content">
                <div id="simp-viewer-media-container">
                    <img id="simp-viewer-image" style="display: none;">
                    <video id="simp-viewer-video" controls style="display: none;"></video>
                </div>
                <div id="simp-viewer-loading">
                    <div class="simp-spinner"></div>
                </div>
            </div>
            <div id="simp-viewer-controls">
                <button id="simp-prev-btn" title="Previous (←)">❮</button>
                <div id="simp-viewer-counter">0 / 0</div>
                <button id="simp-next-btn" title="Next (→)">❯</button>
            </div>
            <button id="simp-viewer-close" title="Close (Esc)">✕</button>
            <div id="simp-viewer-info"></div>
            <div id="simp-viewer-help">
                Press <kbd>F</kbd> to open viewer | <kbd>←</kbd><kbd>→</kbd> Navigate | <kbd>Esc</kbd> Close | <kbd>Space</kbd> Play/Pause
            </div>
        `;
        document.body.appendChild(overlay);

        // Add styles
        const style = document.createElement('style');
        style.textContent = `
            #simp-viewer-overlay {
                display: none;
                position: fixed;
                top: 0;
                left: 0;
                width: 100vw;
                height: 100vh;
                z-index: 999999;
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            }

            #simp-viewer-overlay.active {
                display: flex;
                align-items: center;
                justify-content: center;
            }

            #simp-viewer-backdrop {
                position: absolute;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                background: rgba(0, 0, 0, 0.95);
                backdrop-filter: blur(10px);
            }

            #simp-viewer-content {
                position: relative;
                max-width: 95vw;
                max-height: 90vh;
                display: flex;
                align-items: center;
                justify-content: center;
            }

            #simp-viewer-media-container {
                display: flex;
                align-items: center;
                justify-content: center;
                max-width: 95vw;
                max-height: 90vh;
            }

            #simp-viewer-image {
                max-width: 95vw;
                max-height: 90vh;
                object-fit: contain;
                border-radius: 4px;
                box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
                transition: opacity ${CONFIG.transitionSpeed}ms ease;
            }

            #simp-viewer-video {
                max-width: 95vw;
                max-height: 90vh;
                border-radius: 4px;
                box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
                background: #000;
            }

            #simp-viewer-loading {
                display: none;
                position: absolute;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
            }

            #simp-viewer-loading.active {
                display: block;
            }

            .simp-spinner {
                width: 50px;
                height: 50px;
                border: 3px solid rgba(255, 255, 255, 0.1);
                border-top-color: #fff;
                border-radius: 50%;
                animation: simp-spin 0.8s linear infinite;
            }

            @keyframes simp-spin {
                to { transform: rotate(360deg); }
            }

            #simp-viewer-controls {
                position: absolute;
                bottom: 30px;
                left: 50%;
                transform: translateX(-50%);
                display: flex;
                align-items: center;
                gap: 20px;
                background: rgba(0, 0, 0, 0.7);
                padding: 12px 24px;
                border-radius: 30px;
                backdrop-filter: blur(10px);
            }

            #simp-viewer-controls button {
                background: none;
                border: none;
                color: white;
                font-size: 24px;
                cursor: pointer;
                padding: 8px 16px;
                border-radius: 4px;
                transition: background 0.2s;
            }

            #simp-viewer-controls button:hover {
                background: rgba(255, 255, 255, 0.1);
            }

            #simp-viewer-controls button:disabled {
                opacity: 0.3;
                cursor: not-allowed;
            }

            #simp-viewer-counter {
                color: white;
                font-size: 14px;
                font-weight: 500;
                min-width: 80px;
                text-align: center;
            }

            #simp-viewer-close {
                position: absolute;
                top: 20px;
                right: 20px;
                background: rgba(0, 0, 0, 0.5);
                border: none;
                color: white;
                font-size: 20px;
                cursor: pointer;
                padding: 12px 16px;
                border-radius: 50%;
                transition: background 0.2s;
            }

            #simp-viewer-close:hover {
                background: rgba(255, 255, 255, 0.2);
            }

            #simp-viewer-info {
                position: absolute;
                top: 20px;
                left: 20px;
                color: white;
                font-size: 12px;
                background: rgba(0, 0, 0, 0.5);
                padding: 8px 12px;
                border-radius: 4px;
                max-width: 300px;
                word-break: break-all;
            }

            #simp-viewer-help {
                position: fixed;
                bottom: 10px;
                right: 10px;
                background: rgba(0, 0, 0, 0.8);
                color: #aaa;
                padding: 8px 12px;
                border-radius: 4px;
                font-size: 11px;
                z-index: 999998;
                transition: opacity 0.3s;
            }

            #simp-viewer-help kbd {
                background: rgba(255, 255, 255, 0.1);
                padding: 2px 6px;
                border-radius: 3px;
                margin: 0 2px;
            }

            #simp-viewer-overlay.active ~ #simp-viewer-help {
                display: none;
            }

            /* Thumbnail indicators on the page */
            .simp-media-indicator {
                position: absolute;
                top: 5px;
                left: 5px;
                background: rgba(0, 150, 255, 0.9);
                color: white;
                padding: 2px 6px;
                border-radius: 3px;
                font-size: 10px;
                font-weight: bold;
                z-index: 100;
                pointer-events: none;
            }

            .simp-media-wrapper {
                position: relative;
                display: inline-block;
            }

            .simp-media-wrapper:hover {
                cursor: pointer;
            }

            .simp-media-wrapper::after {
                content: '🔍';
                position: absolute;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
                font-size: 30px;
                opacity: 0;
                transition: opacity 0.2s;
                pointer-events: none;
            }

            .simp-media-wrapper:hover::after {
                opacity: 0.8;
            }

            /* Next page loading indicator */
            #simp-page-loader {
                position: fixed;
                bottom: 60px;
                left: 50%;
                transform: translateX(-50%);
                background: rgba(0, 150, 255, 0.9);
                color: white;
                padding: 10px 20px;
                border-radius: 20px;
                font-size: 12px;
                z-index: 999997;
                display: none;
            }

            #simp-page-loader.active {
                display: block;
            }
        `;
        document.head.appendChild(style);

        // Create page loader indicator
        const pageLoader = document.createElement('div');
        pageLoader.id = 'simp-page-loader';
        pageLoader.textContent = 'Loading next page...';
        document.body.appendChild(pageLoader);

        return overlay;
    }

    // Extract media items from the page
    function extractMediaItems() {
        const items = [];
        const seen = new Set();

        // Find all images in posts
        const postImages = document.querySelectorAll('.message-body img, .bbWrapper img, .attachment-image img, .lbContainer img');
        postImages.forEach((img, index) => {
            let src = img.src || img.dataset.src;
            if (!src || seen.has(src)) return;

            // Skip tiny images, emojis, avatars
            if (img.width < 100 && img.height < 100) return;
            if (src.includes('emoji') || src.includes('avatar') || src.includes('smilie')) return;

            // Try to get highest quality version
            const fullSrc = getHighQualityUrl(src, img);
            seen.add(src);
            seen.add(fullSrc);

            items.push({
                type: 'image',
                src: fullSrc,
                thumbnail: src,
                element: img,
                index: items.length
            });
        });

        // Find all videos
        const videos = document.querySelectorAll('.message-body video, .bbWrapper video, video[src], source[src*=".mp4"], source[src*=".webm"]');
        videos.forEach((video) => {
            let src = video.src || video.querySelector('source')?.src;
            if (!src || seen.has(src)) return;

            seen.add(src);
            items.push({
                type: 'video',
                src: src,
                element: video,
                index: items.length
            });
        });

        // Find links to media (including external hosts)
        const mediaLinks = document.querySelectorAll('.message-body a[href*=".jpg"], .message-body a[href*=".jpeg"], .message-body a[href*=".png"], .message-body a[href*=".gif"], .message-body a[href*=".webp"], .message-body a[href*=".mp4"], .message-body a[href*=".webm"], .bbWrapper a[href*="imgur"], .bbWrapper a[href*="ibb.co"], .bbWrapper a[href*="postimg"]');
        mediaLinks.forEach((link) => {
            const href = link.href;
            if (seen.has(href)) return;

            const isVideo = /\\.(mp4|webm|mov)(\\?|$)/i.test(href);
            seen.add(href);

            items.push({
                type: isVideo ? 'video' : 'image',
                src: href,
                element: link,
                index: items.length
            });
        });

        // Find lightbox links
        const lightboxLinks = document.querySelectorAll('a[data-lb-single-image], a.lbContainer-zoomer, a[href*="/attachments/"]');
        lightboxLinks.forEach((link) => {
            const href = link.href;
            if (seen.has(href)) return;
            if (!/\\.(jpg|jpeg|png|gif|webp|mp4|webm)/i.test(href)) return;

            const isVideo = /\\.(mp4|webm|mov)/i.test(href);
            seen.add(href);

            items.push({
                type: isVideo ? 'video' : 'image',
                src: href,
                element: link,
                index: items.length
            });
        });

        return items;
    }

    // Get highest quality URL for an image
    function getHighQualityUrl(src, img) {
        // Check for data attributes with full-size URL
        if (img) {
            const fullUrl = img.dataset.url || img.dataset.src || img.dataset.original ||
                           img.closest('a')?.href;
            if (fullUrl && /\\.(jpg|jpeg|png|gif|webp)/i.test(fullUrl)) {
                return fullUrl;
            }
        }

        // Remove thumbnail indicators from URL
        let highQuality = src
            .replace(/\\/thumb\\//, '/')
            .replace(/_thumb\\./i, '.')
            .replace(/\\?.*$/, '')  // Remove query params that might limit size
            .replace(/\\/s\\//, '/') // Common pattern for small versions
            .replace(/-\\d+x\\d+\\./, '.'); // WordPress thumbnail pattern

        return highQuality;
    }

    // Add visual indicators to media on page
    function markMediaItems() {
        state.mediaItems.forEach((item, index) => {
            if (!item.element) return;

            // Wrap element if not already wrapped
            if (!item.element.closest('.simp-media-wrapper')) {
                const wrapper = document.createElement('span');
                wrapper.className = 'simp-media-wrapper';
                wrapper.dataset.mediaIndex = index;

                const indicator = document.createElement('span');
                indicator.className = 'simp-media-indicator';
                indicator.textContent = index + 1;

                item.element.parentNode.insertBefore(wrapper, item.element);
                wrapper.appendChild(item.element);
                wrapper.appendChild(indicator);

                // Click to open viewer at this item
                wrapper.addEventListener('click', (e) => {
                    e.preventDefault();
                    e.stopPropagation();
                    openViewer(index);
                });
            }
        });
    }

    // Preload media for smooth navigation
    function preloadMedia(startIndex) {
        for (let i = startIndex; i < Math.min(startIndex + CONFIG.preloadCount, state.mediaItems.length); i++) {
            const item = state.mediaItems[i];
            if (!item || state.preloadedMedia.has(item.src)) continue;

            if (item.type === 'image') {
                const img = new Image();
                img.src = item.src;
                state.preloadedMedia.add(item.src);
            }
            // Videos will be loaded on demand
        }
    }

    // Display current media item
    function showCurrentMedia() {
        const item = state.mediaItems[state.currentIndex];
        if (!item) return;

        const imageEl = document.getElementById('simp-viewer-image');
        const videoEl = document.getElementById('simp-viewer-video');
        const loadingEl = document.getElementById('simp-viewer-loading');
        const counterEl = document.getElementById('simp-viewer-counter');
        const infoEl = document.getElementById('simp-viewer-info');
        const prevBtn = document.getElementById('simp-prev-btn');
        const nextBtn = document.getElementById('simp-next-btn');

        // Update counter
        counterEl.textContent = `${state.currentIndex + 1} / ${state.mediaItems.length}`;

        // Update navigation buttons
        prevBtn.disabled = state.currentIndex === 0;
        nextBtn.disabled = state.currentIndex >= state.mediaItems.length - 1 && !state.hasNextPage;

        // Show loading
        loadingEl.classList.add('active');
        imageEl.style.display = 'none';
        videoEl.style.display = 'none';
        videoEl.pause();

        // Update info
        const filename = item.src.split('/').pop().split('?')[0];
        infoEl.textContent = filename.length > 40 ? filename.substring(0, 40) + '...' : filename;

        if (item.type === 'image') {
            const img = new Image();
            img.onload = () => {
                imageEl.src = item.src;
                imageEl.style.display = 'block';
                loadingEl.classList.remove('active');
            };
            img.onerror = () => {
                // Try original thumbnail if high-quality fails
                if (item.thumbnail && item.thumbnail !== item.src) {
                    imageEl.src = item.thumbnail;
                    imageEl.style.display = 'block';
                }
                loadingEl.classList.remove('active');
            };
            img.src = item.src;
        } else if (item.type === 'video') {
            videoEl.src = item.src;
            videoEl.style.display = 'block';
            videoEl.load();
            loadingEl.classList.remove('active');
            // Auto-play video
            videoEl.play().catch(() => {});
        }

        // Preload upcoming media
        preloadMedia(state.currentIndex + 1);

        // Check if we need to load next page
        if (state.mediaItems.length - state.currentIndex <= CONFIG.autoLoadThreshold && state.hasNextPage) {
            loadNextPage();
        }
    }

    // Open the viewer
    function openViewer(index = 0) {
        if (state.mediaItems.length === 0) {
            alert('No media found on this page. Try scrolling down or navigating to a thread with images/videos.');
            return;
        }

        state.currentIndex = index;
        state.isViewerOpen = true;
        document.getElementById('simp-viewer-overlay').classList.add('active');
        document.body.style.overflow = 'hidden';
        showCurrentMedia();
    }

    // Close the viewer
    function closeViewer() {
        state.isViewerOpen = false;
        document.getElementById('simp-viewer-overlay').classList.remove('active');
        document.body.style.overflow = '';

        // Pause any playing video
        const videoEl = document.getElementById('simp-viewer-video');
        videoEl.pause();
    }

    // Navigate to next/previous media
    function navigate(direction) {
        const newIndex = state.currentIndex + direction;

        if (newIndex < 0) return;

        if (newIndex >= state.mediaItems.length) {
            if (state.hasNextPage) {
                loadNextPage().then(() => {
                    if (newIndex < state.mediaItems.length) {
                        state.currentIndex = newIndex;
                        showCurrentMedia();
                    }
                });
            }
            return;
        }

        state.currentIndex = newIndex;
        showCurrentMedia();
    }

    // Load next page of content
    async function loadNextPage() {
        if (state.isLoading || !state.hasNextPage) return;

        state.isLoading = true;
        document.getElementById('simp-page-loader').classList.add('active');

        try {
            // Find next page link
            const nextLink = document.querySelector('a.pageNav-jump--next, a[rel="next"], .pageNav-page--later a');

            if (!nextLink) {
                state.hasNextPage = false;
                return;
            }

            const response = await fetch(nextLink.href);
            const html = await response.text();

            // Parse the response
            const parser = new DOMParser();
            const doc = parser.parseFromString(html, 'text/html');

            // Extract media from next page
            const tempContainer = doc.querySelector('.message-body, .block-body') || doc.body;

            // Temporarily add to DOM for extraction
            const hiddenDiv = document.createElement('div');
            hiddenDiv.style.display = 'none';
            hiddenDiv.innerHTML = tempContainer.innerHTML;
            document.body.appendChild(hiddenDiv);

            const existingCount = state.mediaItems.length;

            // Re-extract all media (which now includes hidden div content)
            const allMedia = extractMediaItems();

            // Only add new items
            const newItems = allMedia.slice(existingCount);
            state.mediaItems.push(...newItems);

            // Clean up
            document.body.removeChild(hiddenDiv);

            // Check if there's another page
            const nextNextLink = doc.querySelector('a.pageNav-jump--next, a[rel="next"]');
            state.hasNextPage = !!nextNextLink;

            // Update page tracking
            state.currentPage++;

            // Update counter
            const counterEl = document.getElementById('simp-viewer-counter');
            if (counterEl && state.isViewerOpen) {
                counterEl.textContent = `${state.currentIndex + 1} / ${state.mediaItems.length}`;
            }

        } catch (error) {
            console.error('Error loading next page:', error);
            state.hasNextPage = false;
        } finally {
            state.isLoading = false;
            document.getElementById('simp-page-loader').classList.remove('active');
        }
    }

    // Keyboard event handler
    function handleKeyboard(e) {
        // Don't capture if typing in input
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;

        if (e.key === 'f' || e.key === 'F') {
            if (!state.isViewerOpen) {
                e.preventDefault();
                openViewer(0);
            }
        }

        if (!state.isViewerOpen) return;

        switch (e.key) {
            case 'Escape':
                closeViewer();
                break;
            case 'ArrowLeft':
                e.preventDefault();
                navigate(-1);
                break;
            case 'ArrowRight':
                e.preventDefault();
                navigate(1);
                break;
            case ' ':
                e.preventDefault();
                const video = document.getElementById('simp-viewer-video');
                if (video.style.display !== 'none') {
                    video.paused ? video.play() : video.pause();
                }
                break;
            case 'ArrowUp':
                e.preventDefault();
                navigate(-10); // Jump back 10
                break;
            case 'ArrowDown':
                e.preventDefault();
                navigate(10); // Jump forward 10
                break;
        }
    }

    // Initialize the viewer
    function init() {
        console.log('SimpCity Viewer: Initializing...');

        const overlay = createViewer();

        // Extract media
        state.mediaItems = extractMediaItems();
        console.log(`SimpCity Viewer: Found ${state.mediaItems.length} media items`);

        // Mark items on page
        markMediaItems();

        // Preload first few items
        preloadMedia(0);

        // Event listeners
        document.addEventListener('keydown', handleKeyboard);

        document.getElementById('simp-viewer-close').addEventListener('click', closeViewer);
        document.getElementById('simp-viewer-backdrop').addEventListener('click', closeViewer);
        document.getElementById('simp-prev-btn').addEventListener('click', () => navigate(-1));
        document.getElementById('simp-next-btn').addEventListener('click', () => navigate(1));

        // Re-scan for new media periodically (for infinite scroll pages)
        setInterval(() => {
            const newItems = extractMediaItems();
            if (newItems.length > state.mediaItems.length) {
                state.mediaItems = newItems;
                markMediaItems();
            }
        }, 3000);

        console.log('SimpCity Viewer: Ready! Press F to open viewer.');
    }

    // Start initialization when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
'''


def inject_viewer(driver):
    """Inject the viewer JavaScript into the current page."""
    try:
        driver.execute_script(VIEWER_JS)
    except Exception as e:
        print(f"Error injecting viewer: {e}")


def main():
    """Main function to run the SimpCity viewer."""
    print("=" * 60)
    print("  SimpCity Fullscreen Media Viewer")
    print("=" * 60)
    print()
    print("Controls:")
    print("  F          - Open fullscreen viewer")
    print("  ← →        - Navigate between media")
    print("  ↑ ↓        - Jump 10 items back/forward")
    print("  Space      - Play/Pause video")
    print("  Esc        - Close viewer")
    print()
    print("Features:")
    print("  • Automatic media detection (images & videos)")
    print("  • High-quality image loading")
    print("  • Auto-loads next pages")
    print("  • Preloads media for smooth navigation")
    print()

    # Configure Chrome options
    options = uc.ChromeOptions()
    options.add_argument('--start-maximized')
    options.add_argument('--disable-infobars')
    options.add_argument('--disable-extensions')
    options.add_argument('--disable-popup-blocking')
    options.add_argument('--disable-blink-features=AutomationControlled')

    # Initialize undetected Chrome driver
    print("Launching browser...")
    driver = uc.Chrome(options=options)

    # Track the last URL to detect navigation
    last_url = None

    try:
        # Navigate to SimpCity
        url = "https://simpcity.cr"
        print(f"Opening {url}...")
        print("(You may need to log in if required)")
        print()

        driver.get(url)

        # Wait for page to load
        time.sleep(2)

        # Initial injection
        inject_viewer(driver)
        last_url = driver.current_url

        print("Browser is ready!")
        print("Navigate to any thread and press F to start viewing.")
        print()
        print("Press Ctrl+C in terminal to exit.")

        # Main loop - keep checking for navigation and re-inject
        while True:
            try:
                current_url = driver.current_url

                # Re-inject viewer if URL changed (navigation occurred)
                if current_url != last_url:
                    time.sleep(1)  # Wait for page to load
                    inject_viewer(driver)
                    last_url = current_url
                    print(f"Viewer injected on: {current_url[:60]}...")

                time.sleep(0.5)

            except WebDriverException:
                # Browser was closed
                print("\nBrowser closed.")
                break

    except KeyboardInterrupt:
        print("\nClosing browser...")
    except Exception as e:
        print(f"\nError: {e}")
    finally:
        try:
            driver.quit()
        except:
            pass


if __name__ == '__main__':
    main()
