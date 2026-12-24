package com.panko.htmlviewer;

import android.app.*;
import android.os.*;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.provider.OpenableColumns;
import android.provider.MediaStore;
import android.content.ContentValues;
import android.webkit.URLUtil;
import android.util.Base64;
import android.graphics.Color;
import android.graphics.Typeface;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import android.text.TextUtils;
import androidx.documentfile.provider.DocumentFile;
import androidx.webkit.WebViewAssetLoader;
import java.io.*;
import java.util.*;
import java.util.zip.*;
import org.json.JSONObject;

public class MainActivity extends Activity {
    private static final int PICK_HTML = 41, PICK_ZIP = 42, PICK_FOLDER = 43;
    private static final int MAX_FILES = 3000;
    private static final long MAX_IMPORT_BYTES = 300L * 1024L * 1024L;
    private WebView web;
    private LinearLayout root, toolbar, initialFileBar;
    private TextView title, status;
    private SharedPreferences prefs;
    private WebViewAssetLoader assetLoader;
    private final ArrayList<String> paths = new ArrayList<>();
    private final ArrayList<String> names = new ArrayList<>();
    private String currentPath = "";
    private String lastConsole = "هنوز خطای JavaScript ثبت نشده است.";
    private int copiedFiles = 0;
    private long copiedBytes = 0;
    private static final String DOWNLOAD_CAPTURE_SCRIPT =
        "(function(){if(window.__htmlViewerDownloadHook)return;window.__htmlViewerDownloadHook=true;" +
        "document.addEventListener('click',function(e){var a=e.target&&e.target.closest?e.target.closest('a[download]'):null;" +
        "if(!a)return;var u=a.href||'';if(!(u.indexOf('blob:')===0||u.indexOf('data:')===0))return;" +
        "e.preventDefault();e.stopImmediatePropagation();var n=a.getAttribute('download')||'download.bin';" +
        "fetch(u).then(function(r){return r.blob()}).then(function(b){var fr=new FileReader();" +
        "fr.onload=function(){HTMLViewerDownload.saveDataUrl(String(fr.result),n)};fr.readAsDataURL(b);" +
        "}).catch(function(err){console.error('Download failed',err)});},true);})();";

    @Override public void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(Color.rgb(13,15,20));
        getWindow().setNavigationBarColor(Color.rgb(13,15,20));
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN);
        prefs = getSharedPreferences("html_viewer_v2", MODE_PRIVATE);
        File projects = new File(getFilesDir(), "projects");
        if (!projects.exists()) projects.mkdirs();
        assetLoader = new WebViewAssetLoader.Builder()
            .addPathHandler("/projects/", new WebViewAssetLoader.InternalStoragePathHandler(this, new File(getFilesDir(), "projects")))
            .build();
        loadSaved();
        buildUi();
        handleIncoming(getIntent());
        if (currentPath.isEmpty()) showWelcome();
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent); setIntent(intent); handleIncoming(intent);
    }

    private void buildUi() {
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(7, 9, 18));
        setContentView(root);

        toolbar = new LinearLayout(this);
        toolbar.setGravity(Gravity.CENTER_VERTICAL);
        toolbar.setPadding(dp(12), dp(26), dp(12), dp(8));
        toolbar.setBackground(glassBackground(20, Color.rgb(13, 17, 34), Color.rgb(91, 48, 190)));
        toolbar.setElevation(dp(8));
        root.addView(toolbar, new LinearLayout.LayoutParams(-1, dp(78)));

        TextView more = button("⋮", 28);
        more.setBackground(glassBackground(14, Color.rgb(22, 25, 45), Color.rgb(52, 89, 190)));
        toolbar.addView(more, new LinearLayout.LayoutParams(dp(42), dp(42)));
        more.setOnClickListener(v -> showSettings());

        LinearLayout brand = new LinearLayout(this);
        brand.setGravity(Gravity.CENTER);
        brand.setOrientation(LinearLayout.VERTICAL);
        title = new TextView(this);
        title.setText("HTML Viewer");
        title.setTextColor(Color.WHITE);
        title.setTextSize(18);
        title.setTypeface(null, Typeface.BOLD);
        title.setGravity(Gravity.CENTER);
        brand.addView(title);
        TextView subtitle = new TextView(this);
        subtitle.setText("3D  •  WEB  •  PROJECT");
        subtitle.setTextColor(Color.rgb(160, 153, 220));
        subtitle.setTextSize(9);
        subtitle.setGravity(Gravity.CENTER);
        brand.addView(subtitle);
        toolbar.addView(brand, new LinearLayout.LayoutParams(0, -1, 1));

        TextView menu = button("☰", 27);
        menu.setTextColor(Color.rgb(195, 139, 255));
        menu.setBackground(glassBackground(14, Color.rgb(24, 16, 48), Color.rgb(164, 54, 255)));
        toolbar.addView(menu, new LinearLayout.LayoutParams(dp(46), dp(42)));
        menu.setOnClickListener(v -> showProjectMenu());

        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(5, 7, 14));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportZoom(true);
        s.setBuiltInZoomControls(true);
        s.setDisplayZoomControls(false);
        s.setJavaScriptCanOpenWindowsAutomatically(false);
        s.setSupportMultipleWindows(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setLoadsImagesAutomatically(true);
        s.setBlockNetworkImage(false);
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        if (Build.VERSION.SDK_INT >= 26) s.setSafeBrowsingEnabled(true);
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                WebResourceResponse local = assetLoader.shouldInterceptRequest(request.getUrl());
                return local != null ? local : super.shouldInterceptRequest(view, request);
            }
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                String u = request.getUrl().toString();
                return !(u.startsWith("https://appassets.androidplatform.net/") || u.startsWith("https://") || u.startsWith("http://"));
            }
            @Override public void onReceivedError(WebView view, WebResourceRequest request, WebResourceError error) {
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
                if (url == null) throw new IOException("آدرس دانلود خالی است.");
                String fileName = safeName(URLUtil.guessFileName(url, contentDisposition, mimeType));
                if (url.startsWith("data:")) {
                    new DownloadBridge().saveDataUrl(url, fileName);
                    return;
                }
                if (url.startsWith("blob:")) {
                    captureBlobDownload(url, fileName);
                    return;
                }
                if (!(url.startsWith("https://") || url.startsWith("http://"))) {
                    String scheme = Uri.parse(url).getScheme();
                    Toast.makeText(this, "نوع لینک پشتیبانی نمی‌شود: " + scheme, Toast.LENGTH_LONG).show();
                    return;
                }
                DownloadManager.Request request = new DownloadManager.Request(Uri.parse(url));
                request.setTitle(fileName);
                request.setDescription("دانلود توسط HTML Viewer");
                request.setMimeType(mimeType == null ? "application/octet-stream" : mimeType);
                if (userAgent != null && !userAgent.isEmpty()) request.addRequestHeader("User-Agent", userAgent);
                request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                request.setAllowedOverMetered(true);
                request.setAllowedOverRoaming(false);
                request.setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, "HTML Viewer/" + fileName);
                DownloadManager manager = (DownloadManager) getSystemService(DOWNLOAD_SERVICE);
                if (manager == null) throw new IOException("مدیر دانلود اندروید در دسترس نیست.");
                manager.enqueue(request);
                Toast.makeText(this, "دانلود شروع شد؛ نتیجه را از اعلان‌های گوشی ببین.", Toast.LENGTH_LONG).show();
            } catch (Exception e) {
                showError("شروع دانلود ناموفق بود", e);
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onConsoleMessage(ConsoleMessage m) {
                lastConsole = m.message() + "\n" + m.sourceId() + ":" + m.lineNumber() + "\nنوع: " + m.messageLevel();
                return true;
            }
            @Override public boolean onJsAlert(WebView view, String url, String message, JsResult result) {
                new AlertDialog.Builder(MainActivity.this).setMessage(message)
                    .setPositiveButton("باشه", (d,w)->result.confirm())
                    .setOnCancelListener(d->result.cancel()).show();
                return true;
            }
        });
        root.addView(web, new LinearLayout.LayoutParams(-1, 0, 1));

        status = new TextView(this);
        status.setText("●  آماده اجرا");
        status.setTextColor(Color.rgb(148, 151, 185));
        status.setTextSize(10);
        status.setGravity(Gravity.CENTER_VERTICAL | Gravity.RIGHT);
        status.setPadding(dp(14), dp(4), dp(14), dp(4));
        status.setBackgroundColor(Color.rgb(10, 13, 25));
        root.addView(status, new LinearLayout.LayoutParams(-1, dp(25)));

        initialFileBar = new LinearLayout(this);
        initialFileBar.setPadding(dp(14), dp(9), dp(14), dp(12));
        initialFileBar.setBackground(glassBackground(18, Color.rgb(13, 17, 35), Color.rgb(50, 105, 235)));
        TextView initialFile = actionButton("⌘   انتخاب فایل اولیه HTML");
        initialFile.setTextSize(15);
        initialFile.setBackground(glassBackground(16, Color.rgb(28, 27, 73), Color.rgb(157, 56, 255)));
        initialFileBar.addView(initialFile, new LinearLayout.LayoutParams(-1, dp(54)));
        initialFile.setOnClickListener(v -> pickHtml());
        root.addView(initialFileBar);
    }

    private android.graphics.drawable.GradientDrawable glassBackground(int radius, int fill, int stroke) {
        android.graphics.drawable.GradientDrawable d = new android.graphics.drawable.GradientDrawable(
            android.graphics.drawable.GradientDrawable.Orientation.TL_BR,
            new int[]{fill, Color.rgb(11, 14, 29)});
        d.setCornerRadius(dp(radius));
        d.setStroke(dp(1), stroke);
        return d;
    }

    private TextView button(String t, int z) { TextView v=new TextView(this); v.setText(t); v.setTextSize(z); v.setTextColor(Color.WHITE); v.setGravity(Gravity.CENTER); return v; }
    private TextView actionButton(String t) { TextView v=button(t,14); v.setBackground(glassBackground(14,Color.rgb(25,31,66),Color.rgb(65,118,255))); v.setPadding(dp(8),0,dp(8),0); v.setTypeface(null,Typeface.BOLD); return v; }

    private void pickHtml() { Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT); i.addCategory(Intent.CATEGORY_OPENABLE); i.setType("text/html"); i.putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"text/html","application/xhtml+xml","application/octet-stream"}); i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION); startActivityForResult(i,PICK_HTML); }
    private void pickZip() { Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT); i.addCategory(Intent.CATEGORY_OPENABLE); i.setType("application/zip"); i.putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"application/zip","application/x-zip-compressed","application/octet-stream"}); i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION); startActivityForResult(i,PICK_ZIP); }
    private void pickFolder() { Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE); i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION); startActivityForResult(i,PICK_FOLDER); }

    @Override protected void onActivityResult(int requestCode,int resultCode,Intent data) {
        super.onActivityResult(requestCode,resultCode,data); if(resultCode!=RESULT_OK||data==null||data.getData()==null)return;
        Uri u=data.getData();
        try { if(requestCode==PICK_FOLDER) getContentResolver().takePersistableUriPermission(u,Intent.FLAG_GRANT_READ_URI_PERMISSION); } catch(Exception ignored){}
        if(requestCode==PICK_HTML) importSingleHtml(u);
        else if(requestCode==PICK_ZIP) importZip(u);
        else if(requestCode==PICK_FOLDER) importFolder(u);
    }

    private void importSingleHtml(Uri u) {
        try {
            String name=displayName(u); File dir=newProject("single"); File out=new File(dir,safeName(name));
            copyStream(getContentResolver().openInputStream(u),new FileOutputStream(out));
            openImported(out,name);
            status.setText("فایل HTML وارد شد؛ فایل‌های جانبی جداگانه باید همراه پروژه باشند.");
        } catch(Exception e){ showError("واردکردن HTML",e); }
    }

    private void importZip(Uri u) {
        try {
            File dir=newProject("zip"); copiedFiles=0; copiedBytes=0;
            InputStream raw=getContentResolver().openInputStream(u); if(raw==null)throw new IOException("فایل ZIP خوانده نشد");
            ZipInputStream zin=new ZipInputStream(new BufferedInputStream(raw)); ZipEntry entry;
            while((entry=zin.getNextEntry())!=null) {
                String n=entry.getName().replace('\\','/');
                if(n.startsWith("/")||n.contains("../")||n.equals("..")||n.contains("/..")) throw new IOException("مسیر نامعتبر داخل ZIP: "+n);
                File target=new File(dir,n); String base=dir.getCanonicalPath()+File.separator;
                if(!target.getCanonicalPath().startsWith(base)) throw new IOException("مسیر ZIP خارج از پوشه پروژه است.");
                if(entry.isDirectory()) target.mkdirs(); else {
                    File parent=target.getParentFile(); if(parent!=null)parent.mkdirs();
                    FileOutputStream out=new FileOutputStream(target); byte[] b=new byte[8192]; int len;
                    while((len=zin.read(b))!=-1){copiedBytes+=len; if(copiedBytes>MAX_IMPORT_BYTES)throw new IOException("حجم استخراج از ۳۰۰ مگابایت بیشتر شد.");out.write(b,0,len);}
                    out.close(); copiedFiles++; if(copiedFiles>MAX_FILES)throw new IOException("تعداد فایل‌های ZIP بیش از حد مجاز است.");
                }
                zin.closeEntry();
            }
            zin.close(); chooseHtmlFiles(dir,"فایل ZIP وارد شد");
        } catch(Exception e){ showError("استخراج ZIP",e); }
    }

    private void importFolder(Uri treeUri) {
        try {
            DocumentFile tree=DocumentFile.fromTreeUri(this,treeUri); if(tree==null||!tree.isDirectory())throw new IOException("پوشه قابل دسترسی نیست.");
            File dir=newProject("folder"); copiedFiles=0;copiedBytes=0; copyDocumentTree(tree,dir);
            chooseHtmlFiles(dir,"پوشه پروژه وارد شد");
        } catch(Exception e){showError("واردکردن پوشه",e);}
    }

    private void copyDocumentTree(DocumentFile source,File dest)throws IOException {
        if(!dest.exists()&&!dest.mkdirs())throw new IOException("ساخت پوشه ناموفق بود.");
        for(DocumentFile child:source.listFiles()) {
            String n=safeName(child.getName()==null?"file":child.getName()); File target=new File(dest,n);
            if(child.isDirectory()) copyDocumentTree(child,target);
            else if(child.isFile()) {
                if(++copiedFiles>MAX_FILES)throw new IOException("تعداد فایل‌ها بیش از ۳۰۰۰ است.");
                InputStream in=getContentResolver().openInputStream(child.getUri()); if(in==null)continue;
                FileOutputStream out=new FileOutputStream(target); byte[] b=new byte[8192];int len;
                while((len=in.read(b))!=-1){copiedBytes+=len;if(copiedBytes>MAX_IMPORT_BYTES)throw new IOException("حجم پوشه از ۳۰۰ مگابایت بیشتر شد.");out.write(b,0,len);} in.close();out.close();
            }
        }
    }

    private void chooseHtmlFiles(File dir,String message) throws IOException {
        ArrayList<File> htmls=new ArrayList<>(); collectHtml(dir,htmls);
        if(htmls.isEmpty())throw new IOException("هیچ فایل HTML یا HTM داخل پروژه پیدا نشد.");
        Collections.sort(htmls,(a,b)->a.getPath().compareToIgnoreCase(b.getPath()));
        final ArrayList<File> choices=htmls; String[] labels=new String[choices.size()];
        for(int i=0;i<labels.length;i++)labels[i]=relative(dir,choices.get(i));
        new AlertDialog.Builder(this).setTitle(message+"؛ فایل شروع را انتخاب کن").setItems(labels,(d,w)->{openImported(choices.get(w),choices.get(w).getName());status.setText("پروژه آماده اجرا • "+copiedFiles+" فایل");}).setNegativeButton("لغو",null).show();
    }
    private void collectHtml(File d,ArrayList<File> out){ File[] fs=d.listFiles();if(fs==null)return;for(File f:fs){if(f.isDirectory())collectHtml(f,out);else if(f.getName().toLowerCase(Locale.ROOT).endsWith(".html")||f.getName().toLowerCase(Locale.ROOT).endsWith(".htm"))out.add(f);} }

    private File newProject(String prefix) throws IOException { File d=new File(getFilesDir(),"projects/"+prefix+"_"+System.currentTimeMillis());if(!d.mkdirs())throw new IOException("ساخت پوشه پروژه ناموفق بود.");return d; }
    private void openImported(File f,String name){ try{String rel=f.getCanonicalPath().substring(new File(getFilesDir(),"projects").getCanonicalPath().length()+1).replace(File.separatorChar,'/');openRelative(rel,name);}catch(Exception e){showError("بازکردن پروژه",e);} }
    private void openRelative(String rel,String name){currentPath=rel;if(initialFileBar!=null)initialFileBar.setVisibility(View.GONE);title.setText(name);remember(rel,name);String url="https://appassets.androidplatform.net/projects/"+encodePath(rel);web.loadUrl(url);status.setText("در حال اجرای پروژه • Chromium WebView");}
    private String encodePath(String p){try{StringBuilder b=new StringBuilder();for(String part:p.split("/")){if(b.length()>0)b.append('/');b.append(java.net.URLEncoder.encode(part,"UTF-8").replace("+","%20"));}return b.toString();}catch(Exception e){return p;}}

    private void copyStream(InputStream in,OutputStream out)throws IOException{if(in==null)throw new IOException("فایل ورودی باز نشد.");try(InputStream a=in;OutputStream b=out){byte[] buf=new byte[8192];int n;while((n=a.read(buf))!=-1)b.write(buf,0,n);}}
    private String safeName(String n){return n.replace("/","_").replace("\\","_").replace("..","_");}
    private String relative(File root,File f){return root.toURI().relativize(f.toURI()).getPath();}
    private String displayName(Uri u){String r=u.getLastPathSegment()==null?"HTML":u.getLastPathSegment();Cursor c=null;try{c=getContentResolver().query(u,null,null,null,null);if(c!=null&&c.moveToFirst()){int ix=c.getColumnIndex(OpenableColumns.DISPLAY_NAME);if(ix>=0)r=c.getString(ix);}}catch(Exception ignored){}finally{if(c!=null)c.close();}return r;}

    private void handleIncoming(Intent intent){if(intent==null)return;Uri u=intent.getData();if(u==null&&Intent.ACTION_SEND.equals(intent.getAction())){Object x=intent.getParcelableExtra(Intent.EXTRA_STREAM);if(x instanceof Uri)u=(Uri)x;}if(u!=null)importSingleHtml(u);}
    private void remember(String p,String n){paths.remove(p);names.remove(n);paths.add(0,p);names.add(0,n);while(paths.size()>40){paths.remove(paths.size()-1);names.remove(names.size()-1);}saveSaved();}
    private void loadSaved(){String raw=prefs.getString("items","");if(!raw.isEmpty())for(String line:raw.split("\\n")){int k=line.indexOf('|');if(k>0){paths.add(line.substring(0,k));names.add(line.substring(k+1));}}}
    private void saveSaved(){StringBuilder b=new StringBuilder();for(int i=0;i<paths.size();i++)b.append(paths.get(i)).append('|').append(names.get(i).replace("\n"," ")).append('\n');prefs.edit().putString("items",b.toString()).apply();}
    private void showWelcome(){if(initialFileBar!=null)initialFileBar.setVisibility(View.VISIBLE);title.setText("HTML Viewer");String html="<html dir='rtl'><meta name='viewport' content='width=device-width,initial-scale=1'><body style='background:#0d0f14;color:#eee;font-family:sans-serif;padding:28px'><h2>HTML Viewer 2</h2><p>برای اجرای کامل پروژه، پوشه اصلی یا فایل ZIP آن را وارد کن.</p><p>فایل HTML تنها نیز قابل بازشدن است؛ اما برای اجرای صحیح کتابخانه‌ها و فایل‌های جانبی، پوشه یا ZIP کامل پیشنهاد می‌شود.</p></body></html>";web.loadDataWithBaseURL(null,html,"text/html","UTF-8",null);}
    private void showProjectMenu(){
        String[] items={"✦   پروژه جدید","◷   پروژه‌های اخیر","⌂   صفحه شروع"};
        new AlertDialog.Builder(this).setTitle("HTML Viewer  •  پروژه‌ها").setItems(items,(d,w)->{
            if(w==0)showNewProjectDialog();
            else if(w==1)showRecentProjects();
            else {currentPath="";showWelcome();}
        }).setNegativeButton("بستن",null).show();
    }
    private void showNewProjectDialog(){
        String[] items={"▣   واردکردن پوشه پروژه","▤   واردکردن پروژه ZIP","⌘   واردکردن فایل HTML"};
        new AlertDialog.Builder(this).setTitle("پروژه جدید").setItems(items,(d,w)->{
            if(w==0)pickFolder();else if(w==1)pickZip();else pickHtml();
        }).setNegativeButton("انصراف",null).show();
    }
    private void showRecentProjects(){
        if(paths.isEmpty()){
            new AlertDialog.Builder(this).setTitle("پروژه‌های اخیر").setMessage("هنوز پروژه‌ای اضافه نشده است. از بخش پروژه جدید شروع کن.").setPositiveButton("باشه",null).show();
            return;
        }
        new AlertDialog.Builder(this).setTitle("پروژه‌های اخیر").setItems(names.toArray(new String[0]),(d,w)->{
            File f=new File(getFilesDir(),"projects/"+paths.get(w));
            if(f.exists())openRelative(paths.get(w),names.get(w));
            else new AlertDialog.Builder(this).setMessage("فایل پروژه پیدا نشد؛ دوباره واردش کن.").setPositiveButton("باشه",null).show();
        }).setNegativeButton("بستن",null).show();
    }
    private void showSettings(){String[] a={"گزارش خطاهای JavaScript","مدیریت فهرست اخیر","پاک‌کردن کش مرورگر","درباره برنامه"};new AlertDialog.Builder(this).setTitle("تنظیمات").setItems(a,(d,w)->{if(w==0)new AlertDialog.Builder(this).setTitle("گزارش آخرین خطا").setMessage(lastConsole).setPositiveButton("باشه",null).show();else if(w==1)manageRecent();else if(w==2){web.clearCache(true);web.clearHistory();new AlertDialog.Builder(this).setMessage("کش پاک شد.").setPositiveButton("باشه",null).show();}else new AlertDialog.Builder(this).setTitle("HTML Viewer 2").setMessage("نسخه 2.0.0\nموتور Chromium WebView با واردکردن پوشه و ZIP پروژه.").setPositiveButton("باشه",null).show();}).setNegativeButton("بستن",null).show();}
    private void manageRecent(){if(paths.isEmpty())return;String[] a=new String[names.size()];for(int i=0;i<a.length;i++)a[i]="حذف از فهرست • "+names.get(i);new AlertDialog.Builder(this).setTitle("مدیریت فهرست").setItems(a,(d,w)->{paths.remove(w);names.remove(w);saveSaved();}).setNegativeButton("بستن",null).show();}
    private void captureBlobDownload(String blobUrl, String fileName) {
        try {
            String quotedUrl = JSONObject.quote(blobUrl);
            String quotedName = JSONObject.quote(fileName);
            String js = "(function(){fetch(" + quotedUrl + ").then(function(r){if(!r.ok)throw new Error('HTTP '+r.status);return r.blob();})" +
                ".then(function(blob){if(blob.size>40*1024*1024)throw new Error('فایل بزرگ‌تر از ۴۰ مگابایت است');" +
                "var reader=new FileReader();reader.onload=function(){HTMLViewerDownload.saveDataUrl(String(reader.result)," + quotedName + ");};" +
                "reader.onerror=function(){console.error('خواندن فایل دانلود ناموفق بود');};reader.readAsDataURL(blob);})" +
                ".catch(function(err){console.error('Blob download failed',err);alert('دانلود فایل ناموفق بود: '+err.message);});})();";
            web.evaluateJavascript(js, null);
            Toast.makeText(this, "در حال آماده‌سازی فایل برای ذخیره…", Toast.LENGTH_SHORT).show();
        } catch (Exception e) {
            showError("آماده‌سازی دانلود", e);
        }
    }

    private class DownloadBridge {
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

    private void showError(String titleText,Exception e){new AlertDialog.Builder(this).setTitle(titleText).setMessage(e.getMessage()==null?e.toString():e.getMessage()).setPositiveButton("باشه",null).show();}
    private int dp(int v){return (int)(v*getResources().getDisplayMetrics().density+0.5f);}
    @Override public void onBackPressed(){if(web!=null&&web.canGoBack())web.goBack();else super.onBackPressed();}
}
