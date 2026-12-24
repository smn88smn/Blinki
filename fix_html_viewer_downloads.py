from pathlib import Path

p = Path("app/src/main/java/com/panko/htmlviewer/MainActivity.java")
if not p.exists():
    raise SystemExit("فایل MainActivity.java پیدا نشد. اسکریپت را در ریشه پروژه HTML_Viewer اجرا کن.")

s = p.read_text(encoding="utf-8")
if "HTMLViewerDownload" in s or "setDownloadListener" in s:
    raise SystemExit("اصلاح دانلود قبلاً اعمال شده؛ برای جلوگیری از تکرار متوقف شدم.")

s = s.replace(
    "import android.provider.OpenableColumns;",
    "import android.provider.OpenableColumns;\n"
    "import android.provider.MediaStore;\n"
    "import android.content.ContentValues;\n"
    "import android.webkit.URLUtil;\n"
    "import android.util.Base64;"
)

anchor = '''            @Override public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) status.setText("خطا در بارگذاری: " + error.getDescription());
            }
        });'''
replacement = '''            @Override public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
                if (request.isForMainFrame()) status.setText("خطا در بارگذاری: " + error.getDescription());
            }
            @Override public void onPageFinished(WebView view, String url) {
                super.onPageFinished(view, url);
                if (url != null && url.startsWith("https://appassets.androidplatform.net/projects/")) {
                    view.evaluateJavascript(DOWNLOAD_CAPTURE_SCRIPT, null);
                }
            }
        });
        web.addJavascriptInterface(new DownloadBridge(), "HTMLViewerDownload");
        web.setDownloadListener((url, userAgent, contentDisposition, mimeType, contentLength) -> {
            try {
                if (url == null || !(url.startsWith("https://") || url.startsWith("http://"))) {
                    Toast.makeText(this, "این نوع لینک دانلود پشتیبانی نمی‌شود.", Toast.LENGTH_LONG).show();
                    return;
                }
                String fileName = URLUtil.guessFileName(url, contentDisposition, mimeType);
                DownloadManager.Request request = new DownloadManager.Request(Uri.parse(url));
                request.setTitle(fileName);
                request.setDescription("دانلود توسط HTML Viewer");
                request.setMimeType(mimeType == null ? "application/octet-stream" : mimeType);
                if (userAgent != null && !userAgent.isEmpty()) request.addRequestHeader("User-Agent", userAgent);
                request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                request.setAllowedOverMetered(true);
                request.setAllowedOverRoaming(false);
                request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, "HTML Viewer/" + safeName(fileName));
                DownloadManager manager = (DownloadManager) getSystemService(DOWNLOAD_SERVICE);
                if (manager == null) throw new IOException("مدیر دانلود اندروید در دسترس نیست.");
                manager.enqueue(request);
                Toast.makeText(this, "دانلود شروع شد؛ نتیجه را از اعلان‌های گوشی ببین.", Toast.LENGTH_LONG).show();
            } catch (Exception e) {
                showError("شروع دانلود ناموفق بود", e);
            }
        });'''
if anchor not in s:
    raise SystemExit("محل اتصال DownloadListener در این نسخه پیدا نشد؛ تغییری اعمال نشد.")
s = s.replace(anchor, replacement, 1)

field = "    private long copiedBytes = 0;"
field_new = field + '''
    private static final String DOWNLOAD_CAPTURE_SCRIPT =
        "(function(){if(window.__htmlViewerDownloadHook)return;window.__htmlViewerDownloadHook=true;" +
        "document.addEventListener('click',function(e){var a=e.target&&e.target.closest?e.target.closest('a[download]'):null;" +
        "if(!a)return;var u=a.href||'';if(!(u.indexOf('blob:')===0||u.indexOf('data:')===0))return;" +
        "e.preventDefault();e.stopImmediatePropagation();var n=a.getAttribute('download')||'download.bin';" +
        "fetch(u).then(function(r){return r.blob()}).then(function(b){var fr=new FileReader();" +
        "fr.onload=function(){HTMLViewerDownload.saveDataUrl(String(fr.result),n)};fr.readAsDataURL(b);" +
        "}).catch(function(err){console.error('Download failed',err)});},true);})();";'''
if field not in s:
    raise SystemExit("محل افزودن تنظیمات دانلود پیدا نشد.")
s = s.replace(field, field_new, 1)

method_anchor = "    private void showError(String titleText,Exception e){"
methods = '''    private class DownloadBridge {
        @JavascriptInterface public void saveDataUrl(String dataUrl, String fileName) {
            runOnUiThread(() -> {
                try {
                    String page = web == null ? "" : web.getUrl();
                    if (page == null || !page.startsWith("https://appassets.androidplatform.net/projects/")) {
                        throw new IOException("درخواست دانلود از صفحه مجاز نیست.");
                    }
                    if (dataUrl == null || !dataUrl.startsWith("data:") || dataUrl.length() > 56 * 1024 * 1024) {
                        throw new IOException("فایل خالی یا بزرگ‌تر از حد مجاز است (حداکثر حدود ۴۰ مگابایت).");
                    }
                    int comma = dataUrl.indexOf(',');
                    if (comma < 0) throw new IOException("ساختار فایل قابل‌شناسایی نیست.");
                    String meta = dataUrl.substring(0, comma);
                    String mime = "application/octet-stream";
                    int colon = meta.indexOf(':');
                    int semi = meta.indexOf(';');
                    if (colon >= 0 && semi > colon) mime = meta.substring(colon + 1, semi);
                    byte[] bytes = Base64.decode(dataUrl.substring(comma + 1), Base64.DEFAULT);
                    if (bytes.length > 40 * 1024 * 1024) throw new IOException("حجم فایل از ۴۰ مگابایت بیشتر است.");
                    String name = safeName(fileName == null || fileName.trim().isEmpty() ? "download" : fileName);
                    if (Build.VERSION.SDK_INT >= 29) {
                        ContentValues values = new ContentValues();
                        values.put(MediaStore.Downloads.DISPLAY_NAME, name);
                        values.put(MediaStore.Downloads.MIME_TYPE, mime);
                        values.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/HTML Viewer");
                        values.put(MediaStore.Downloads.IS_PENDING, 1);
                        Uri uri = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                        if (uri == null) throw new IOException("ساخت فایل در پوشه دانلود ناموفق بود.");
                        try (OutputStream out = getContentResolver().openOutputStream(uri)) {
                            if (out == null) throw new IOException("فایل مقصد باز نشد.");
                            out.write(bytes);
                        }
                        ContentValues done = new ContentValues();
                        done.put(MediaStore.Downloads.IS_PENDING, 0);
                        getContentResolver().update(uri, done, null, null);
                    } else {
                        File dir = new File(getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS), "HTML Viewer");
                        if (!dir.exists() && !dir.mkdirs()) throw new IOException("ساخت پوشه دانلود ناموفق بود.");
                        try (FileOutputStream out = new FileOutputStream(new File(dir, name))) { out.write(bytes); }
                    }
                    Toast.makeText(MainActivity.this, "فایل در پوشه Downloads/HTML Viewer ذخیره شد.", Toast.LENGTH_LONG).show();
                } catch (Exception ex) {
                    showError("ذخیره فایل ناموفق بود", ex);
                }
            });
        }
    }

'''
if method_anchor not in s:
    raise SystemExit("محل افزودن کلاس دانلود پیدا نشد.")
s = s.replace(method_anchor, methods + method_anchor, 1)

backup = p.with_suffix(".java.before_download_fix")
backup.write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
p.write_text(s, encoding="utf-8")
print("اصلاح دانلود اعمال شد.")
print("نسخه پشتیبان:", backup.name)
