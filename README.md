# HTML Viewer Cyberpunk 2.1

Android app based on Chromium WebView.

## Features
- Dark cyberpunk glass-inspired native shell and launcher icon.
- Hamburger menu: New Project, Recent Projects, Home.
- New Project: import a folder, ZIP archive, or standalone HTML file.
- Bottom initial HTML selector is visible only on the welcome screen and hidden while a project is open.
- Project files are copied into app-private storage and served with AndroidX WebViewAssetLoader.
- JavaScript, DOM storage, WebGL-capable WebView settings, and JavaScript console error capture.

## Build
GitHub Actions workflow builds `:app:assembleDebug` using JDK 17 and Gradle 8.9.

Note: WebGL availability depends on the Android System WebView version, GPU drivers, and device capabilities. Remote CDN dependencies still require a network connection unless bundled in the project.
