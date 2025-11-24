#!/usr/bin/env python3
"""
SimpCity Fullscreen Media Viewer
A seamless fullscreen viewer for browsing media content on simpcity.cr
Features:
- Fullscreen media viewing (images and videos)
- Arrow key navigation between posts
- Auto-load next pages
- High-quality media loading
- Link collection and export
- Download manager
"""

import time
import sys
import os
import json
import re
from datetime import datetime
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
        preloadCount: 3,
        transitionSpeed: 150,
        autoLoadThreshold: 5,
    };

    // State management
    const state = {
        mediaItems: [],
        allLinks: [],
        currentIndex: 0,
        isViewerOpen: false,
        isLoading: false,
        currentPage: 1,
        hasNextPage: true,
        preloadedMedia: new Set(),
    };

    // Create viewer elements
    function createViewer() {
        const overlay = document.createElement('div');
        overlay.id = 'simp-viewer-overlay';
        overlay.innerHTML = `
            <div id="simp-viewer-backdrop"></div>
            <div id="simp-viewer-content">
                <img id="simp-viewer-image">
                <video id="simp-viewer-video" controls autoplay></video>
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
            <button id="simp-viewer-download" title="Download (D)">⬇</button>
            <button id="simp-viewer-save-links" title="Save All Links (S)">💾</button>
            <div id="simp-viewer-info"></div>
            <div id="simp-viewer-help">
                <kbd>F</kbd> Viewer | <kbd>←</kbd><kbd>→</kbd> Nav | <kbd>D</kbd> Download | <kbd>S</kbd> Save Links | <kbd>L</kbd> Copy Link | <kbd>Esc</kbd> Close
            </div>
            <div id="simp-toast"></div>
        `;
        document.body.appendChild(overlay);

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
                display: block;
            }

            #simp-viewer-backdrop {
                position: absolute;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                background: rgba(0, 0, 0, 0.97);
            }

            #simp-viewer-content {
                position: absolute;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
                width: 90vw;
                height: 85vh;
                display: flex;
                align-items: center;
                justify-content: center;
            }

            #simp-viewer-image {
                display: none;
                max-width: 100%;
                max-height: 100%;
                object-fit: contain;
            }

            #simp-viewer-video {
                display: none;
                max-width: 100%;
                max-height: 100%;
                background: #000;
            }

            #simp-viewer-loading {
                display: none;
                position: absolute;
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
                bottom: 20px;
                left: 50%;
                transform: translateX(-50%);
                display: flex;
                align-items: center;
                gap: 20px;
                background: rgba(0, 0, 0, 0.8);
                padding: 10px 20px;
                border-radius: 25px;
                z-index: 10;
            }

            #simp-viewer-controls button {
                background: none;
                border: none;
                color: white;
                font-size: 20px;
                cursor: pointer;
                padding: 8px 12px;
            }

            #simp-viewer-controls button:hover {
                background: rgba(255, 255, 255, 0.1);
                border-radius: 4px;
            }

            #simp-viewer-controls button:disabled {
                opacity: 0.3;
            }

            #simp-viewer-counter {
                color: white;
                font-size: 14px;
                min-width: 80px;
                text-align: center;
            }

            #simp-viewer-close {
                position: absolute;
                top: 15px;
                right: 15px;
                background: rgba(0, 0, 0, 0.6);
                border: none;
                color: white;
                font-size: 18px;
                cursor: pointer;
                padding: 10px 14px;
                border-radius: 50%;
                z-index: 10;
            }

            #simp-viewer-download {
                position: absolute;
                top: 15px;
                right: 70px;
                background: rgba(0, 0, 0, 0.6);
                border: none;
                color: white;
                font-size: 18px;
                cursor: pointer;
                padding: 10px 14px;
                border-radius: 50%;
                z-index: 10;
            }

            #simp-viewer-save-links {
                position: absolute;
                top: 15px;
                right: 125px;
                background: rgba(0, 0, 0, 0.6);
                border: none;
                color: white;
                font-size: 18px;
                cursor: pointer;
                padding: 10px 14px;
                border-radius: 50%;
                z-index: 10;
            }

            #simp-viewer-close:hover,
            #simp-viewer-download:hover,
            #simp-viewer-save-links:hover {
                background: rgba(255, 255, 255, 0.2);
            }

            #simp-viewer-info {
                position: absolute;
                top: 15px;
                left: 15px;
                color: white;
                font-size: 12px;
                background: rgba(0, 0, 0, 0.6);
                padding: 8px 12px;
                border-radius: 4px;
                max-width: 400px;
                word-break: break-all;
                z-index: 10;
            }

            #simp-viewer-help {
                position: fixed;
                bottom: 8px;
                right: 8px;
                background: rgba(0, 0, 0, 0.85);
                color: #888;
                padding: 6px 10px;
                border-radius: 4px;
                font-size: 10px;
                z-index: 999998;
            }

            #simp-viewer-help kbd {
                background: rgba(255, 255, 255, 0.15);
                padding: 1px 4px;
                border-radius: 2px;
                margin: 0 1px;
            }

            #simp-viewer-overlay.active ~ #simp-viewer-help {
                display: none;
            }

            #simp-toast {
                position: fixed;
                bottom: 80px;
                left: 50%;
                transform: translateX(-50%);
                background: rgba(0, 150, 255, 0.95);
                color: white;
                padding: 12px 24px;
                border-radius: 8px;
                font-size: 14px;
                z-index: 1000000;
                display: none;
                animation: simp-toast-in 0.3s ease;
            }

            #simp-toast.active {
                display: block;
            }

            @keyframes simp-toast-in {
                from { opacity: 0; transform: translate(-50%, 20px); }
                to { opacity: 1; transform: translate(-50%, 0); }
            }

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
                cursor: pointer;
            }

            .simp-media-wrapper:hover::after {
                content: '🔍';
                position: absolute;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
                font-size: 30px;
                opacity: 0.8;
            }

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

        const pageLoader = document.createElement('div');
        pageLoader.id = 'simp-page-loader';
        pageLoader.textContent = 'Loading next page...';
        document.body.appendChild(pageLoader);

        return overlay;
    }

    // Show toast notification
    function showToast(message, duration = 2000) {
        const toast = document.getElementById('simp-toast');
        toast.textContent = message;
        toast.classList.add('active');
        setTimeout(() => toast.classList.remove('active'), duration);
    }

    // Extract all links from the page
    function extractAllLinks() {
        const links = new Set();

        // External host patterns
        const hostPatterns = [
            'bunkr', 'cyberdrop', 'pixeldrain', 'gofile', 'anonfiles',
            'imgur', 'ibb.co', 'postimg', 'jpg.church', 'saint.to',
            'sendvid', 'streamtape', 'doodstream', 'mixdrop'
        ];

        // Find all links in post content
        document.querySelectorAll('.message-body a, .bbWrapper a').forEach(link => {
            const href = link.href;
            if (!href) return;

            // Check if it's a media or host link
            const isMedia = /\\.(jpg|jpeg|png|gif|webp|mp4|webm|mov|avi|mkv)/i.test(href);
            const isHost = hostPatterns.some(h => href.includes(h));

            if (isMedia || isHost) {
                links.add(href);
            }
        });

        return Array.from(links);
    }

    // Extract media items from the page
    function extractMediaItems() {
        const items = [];
        const seen = new Set();

        // Find images
        document.querySelectorAll('.message-body img, .bbWrapper img, .lbContainer img').forEach(img => {
            let src = img.src || img.dataset.src;
            if (!src || seen.has(src)) return;
            if (img.width < 100 && img.height < 100) return;
            if (src.includes('emoji') || src.includes('avatar') || src.includes('smilie')) return;

            const fullSrc = getHighQualityUrl(src, img);
            seen.add(src);
            seen.add(fullSrc);

            items.push({
                type: 'image',
                src: fullSrc,
                thumbnail: src,
                element: img
            });
        });

        // Find videos
        document.querySelectorAll('.message-body video, .bbWrapper video, video source').forEach(el => {
            const video = el.tagName === 'SOURCE' ? el.parentElement : el;
            let src = el.src || el.querySelector?.('source')?.src;
            if (!src || seen.has(src)) return;

            seen.add(src);
            items.push({
                type: 'video',
                src: src,
                element: video
            });
        });

        // Find media links
        document.querySelectorAll('.message-body a, .bbWrapper a').forEach(link => {
            const href = link.href;
            if (!href || seen.has(href)) return;

            if (/\\.(jpg|jpeg|png|gif|webp)/i.test(href)) {
                seen.add(href);
                items.push({ type: 'image', src: href, element: link });
            } else if (/\\.(mp4|webm|mov)/i.test(href)) {
                seen.add(href);
                items.push({ type: 'video', src: href, element: link });
            }
        });

        // Find lightbox links
        document.querySelectorAll('a[href*="/attachments/"]').forEach(link => {
            const href = link.href;
            if (seen.has(href)) return;
            if (!/\\.(jpg|jpeg|png|gif|webp|mp4|webm)/i.test(href)) return;

            const isVideo = /\\.(mp4|webm|mov)/i.test(href);
            seen.add(href);
            items.push({
                type: isVideo ? 'video' : 'image',
                src: href,
                element: link
            });
        });

        return items;
    }

    function getHighQualityUrl(src, img) {
        if (img) {
            const fullUrl = img.dataset.url || img.dataset.src || img.dataset.original || img.closest('a')?.href;
            if (fullUrl && /\\.(jpg|jpeg|png|gif|webp)/i.test(fullUrl)) {
                return fullUrl;
            }
        }
        return src.replace(/\\/thumb\\//, '/').replace(/_thumb\\./i, '.').replace(/-\\d+x\\d+\\./, '.');
    }

    function markMediaItems() {
        state.mediaItems.forEach((item, index) => {
            if (!item.element || item.element.closest('.simp-media-wrapper')) return;

            const wrapper = document.createElement('span');
            wrapper.className = 'simp-media-wrapper';

            const indicator = document.createElement('span');
            indicator.className = 'simp-media-indicator';
            indicator.textContent = index + 1;

            item.element.parentNode.insertBefore(wrapper, item.element);
            wrapper.appendChild(item.element);
            wrapper.appendChild(indicator);

            wrapper.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                openViewer(index);
            });
        });
    }

    function preloadMedia(startIndex) {
        for (let i = startIndex; i < Math.min(startIndex + CONFIG.preloadCount, state.mediaItems.length); i++) {
            const item = state.mediaItems[i];
            if (!item || state.preloadedMedia.has(item.src)) continue;

            if (item.type === 'image') {
                const img = new Image();
                img.src = item.src;
                state.preloadedMedia.add(item.src);
            }
        }
    }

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

        counterEl.textContent = `${state.currentIndex + 1} / ${state.mediaItems.length}`;
        prevBtn.disabled = state.currentIndex === 0;
        nextBtn.disabled = state.currentIndex >= state.mediaItems.length - 1 && !state.hasNextPage;

        loadingEl.classList.add('active');
        imageEl.style.display = 'none';
        videoEl.style.display = 'none';
        videoEl.pause();
        videoEl.src = '';

        const filename = item.src.split('/').pop().split('?')[0];
        infoEl.textContent = filename.length > 50 ? filename.substring(0, 50) + '...' : filename;

        if (item.type === 'image') {
            const img = new Image();
            img.onload = () => {
                imageEl.src = item.src;
                imageEl.style.display = 'block';
                loadingEl.classList.remove('active');
            };
            img.onerror = () => {
                if (item.thumbnail && item.thumbnail !== item.src) {
                    imageEl.src = item.thumbnail;
                    imageEl.style.display = 'block';
                }
                loadingEl.classList.remove('active');
            };
            img.src = item.src;
        } else {
            videoEl.src = item.src;
            videoEl.style.display = 'block';
            loadingEl.classList.remove('active');
            videoEl.play().catch(() => {});
        }

        preloadMedia(state.currentIndex + 1);

        if (state.mediaItems.length - state.currentIndex <= CONFIG.autoLoadThreshold && state.hasNextPage) {
            loadNextPage();
        }
    }

    function openViewer(index = 0) {
        if (state.mediaItems.length === 0) {
            showToast('No media found on this page');
            return;
        }

        state.currentIndex = index;
        state.isViewerOpen = true;
        document.getElementById('simp-viewer-overlay').classList.add('active');
        document.body.style.overflow = 'hidden';
        showCurrentMedia();
    }

    function closeViewer() {
        state.isViewerOpen = false;
        document.getElementById('simp-viewer-overlay').classList.remove('active');
        document.body.style.overflow = '';
        document.getElementById('simp-viewer-video').pause();
    }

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

    async function loadNextPage() {
        if (state.isLoading || !state.hasNextPage) return;

        state.isLoading = true;
        document.getElementById('simp-page-loader').classList.add('active');

        try {
            const nextLink = document.querySelector('a.pageNav-jump--next, a[rel="next"]');
            if (!nextLink) {
                state.hasNextPage = false;
                return;
            }

            const response = await fetch(nextLink.href);
            const html = await response.text();
            const parser = new DOMParser();
            const doc = parser.parseFromString(html, 'text/html');

            const hiddenDiv = document.createElement('div');
            hiddenDiv.style.display = 'none';
            hiddenDiv.innerHTML = doc.querySelector('.block-body')?.innerHTML || '';
            document.body.appendChild(hiddenDiv);

            const existingCount = state.mediaItems.length;
            const allMedia = extractMediaItems();
            state.mediaItems.push(...allMedia.slice(existingCount));

            document.body.removeChild(hiddenDiv);

            state.hasNextPage = !!doc.querySelector('a.pageNav-jump--next, a[rel="next"]');
            state.currentPage++;

            if (state.isViewerOpen) {
                document.getElementById('simp-viewer-counter').textContent =
                    `${state.currentIndex + 1} / ${state.mediaItems.length}`;
            }
        } catch (error) {
            console.error('Error loading next page:', error);
            state.hasNextPage = false;
        } finally {
            state.isLoading = false;
            document.getElementById('simp-page-loader').classList.remove('active');
        }
    }

    function downloadCurrentMedia() {
        const item = state.mediaItems[state.currentIndex];
        if (!item) return;

        const a = document.createElement('a');
        a.href = item.src;
        a.download = item.src.split('/').pop().split('?')[0] || 'media';
        a.target = '_blank';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        showToast('Download started...');
    }

    function copyCurrentLink() {
        const item = state.mediaItems[state.currentIndex];
        if (!item) return;

        navigator.clipboard.writeText(item.src).then(() => {
            showToast('Link copied to clipboard!');
        }).catch(() => {
            showToast('Failed to copy link');
        });
    }

    function saveAllLinks() {
        // Collect all links including external hosts
        const allLinks = extractAllLinks();
        const mediaLinks = state.mediaItems.map(item => item.src);
        const combined = [...new Set([...allLinks, ...mediaLinks])];

        if (combined.length === 0) {
            showToast('No links found');
            return;
        }

        // Create downloadable file
        const content = combined.join('\\n');
        const blob = new Blob([content], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);

        const a = document.createElement('a');
        a.href = url;
        const pageTitle = document.title.replace(/[^a-z0-9]/gi, '_').substring(0, 50);
        a.download = `${pageTitle}_links.txt`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        showToast(`Saved ${combined.length} links!`);

        // Also store in window for Python to access
        window.simpCityLinks = combined;
    }

    function handleKeyboard(e) {
        if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;

        // Global shortcuts
        if ((e.key === 'f' || e.key === 'F') && !state.isViewerOpen) {
            e.preventDefault();
            openViewer(0);
            return;
        }

        if ((e.key === 's' || e.key === 'S') && !state.isViewerOpen) {
            e.preventDefault();
            saveAllLinks();
            return;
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
                navigate(-10);
                break;
            case 'ArrowDown':
                e.preventDefault();
                navigate(10);
                break;
            case 'd':
            case 'D':
                e.preventDefault();
                downloadCurrentMedia();
                break;
            case 'l':
            case 'L':
                e.preventDefault();
                copyCurrentLink();
                break;
            case 's':
            case 'S':
                e.preventDefault();
                saveAllLinks();
                break;
        }
    }

    function init() {
        console.log('SimpCity Viewer: Initializing...');

        createViewer();

        state.mediaItems = extractMediaItems();
        state.allLinks = extractAllLinks();
        console.log(`SimpCity Viewer: Found ${state.mediaItems.length} media items, ${state.allLinks.length} links`);

        markMediaItems();
        preloadMedia(0);

        document.addEventListener('keydown', handleKeyboard);
        document.getElementById('simp-viewer-close').addEventListener('click', closeViewer);
        document.getElementById('simp-viewer-backdrop').addEventListener('click', closeViewer);
        document.getElementById('simp-prev-btn').addEventListener('click', () => navigate(-1));
        document.getElementById('simp-next-btn').addEventListener('click', () => navigate(1));
        document.getElementById('simp-viewer-download').addEventListener('click', downloadCurrentMedia);
        document.getElementById('simp-viewer-save-links').addEventListener('click', saveAllLinks);

        setInterval(() => {
            const newItems = extractMediaItems();
            if (newItems.length > state.mediaItems.length) {
                state.mediaItems = newItems;
                state.allLinks = extractAllLinks();
                markMediaItems();
            }
        }, 3000);

        // Store links for Python access
        window.simpCityLinks = state.allLinks;
        window.simpCityMedia = state.mediaItems.map(m => m.src);

        console.log('SimpCity Viewer: Ready! Press F to open viewer, S to save all links.');
    }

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


def get_links_from_page(driver):
    """Get all collected links from the page."""
    try:
        links = driver.execute_script("return window.simpCityLinks || [];")
        media = driver.execute_script("return window.simpCityMedia || [];")
        return links, media
    except:
        return [], []


def save_links_to_file(links, filename):
    """Save links to a text file."""
    with open(filename, 'w') as f:
        for link in links:
            f.write(link + '\n')
    print(f"Saved {len(links)} links to {filename}")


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
    print("  D          - Download current media")
    print("  L          - Copy current link")
    print("  S          - Save all links to file")
    print("  Esc        - Close viewer")
    print()

    # Configure Chrome options
    options = uc.ChromeOptions()
    options.add_argument('--start-maximized')
    options.add_argument('--disable-infobars')
    options.add_argument('--disable-extensions')
    options.add_argument('--disable-popup-blocking')
    options.add_argument('--autoplay-policy=no-user-gesture-required')

    print("Launching browser...")
    driver = uc.Chrome(options=options)

    last_url = None

    try:
        url = "https://simpcity.cr"
        print(f"Opening {url}...")
        print()

        driver.get(url)
        time.sleep(2)

        inject_viewer(driver)
        last_url = driver.current_url

        print("Browser is ready!")
        print("Navigate to any thread and press F to start viewing.")
        print("Press S to save all links from the current page.")
        print()
        print("Press Ctrl+C in terminal to exit.")

        while True:
            try:
                current_url = driver.current_url

                if current_url != last_url:
                    time.sleep(1.5)
                    inject_viewer(driver)
                    last_url = current_url
                    print(f"Viewer injected: {current_url[:70]}...")

                time.sleep(0.5)

            except WebDriverException:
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
