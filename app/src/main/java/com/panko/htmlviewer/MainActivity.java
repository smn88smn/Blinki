package com.panko.htmlviewer;

import android.app.*;
import android.os.*;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.provider.OpenableColumns;
import android.graphics.Color;
import android.graphics.Typeface;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import java.io.*;
import java.util.*;

public class MainActivity extends Activity {
    private static final int PICK_HTML = 41;
    private WebView web;
    private LinearLayout root, toolbar;
    private TextView title;
    private SharedPreferences prefs;
    private final ArrayList<String> uris = new ArrayList<>();
    private final ArrayList<String> names = new ArrayList<>();
    private String currentUri = "";

    @Override public void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().setStatusBarColor(Color.rgb(13,15,20));
        getWindow().setNavigationBarColor(Color.rgb(13,15,20));
        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN);
        prefs = getSharedPreferences("html_viewer", MODE_PRIVATE);
        loadSaved();
        buildUi();
        handleIncoming(getIntent());
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        handleIncoming(intent);
    }

    private void buildUi() {
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.rgb(13,15,20));
        setContentView(root);

        toolbar = new LinearLayout(this);
        toolbar.setGravity(Gravity.CENTER_VERTICAL);
        toolbar.setPadding(dp(10), dp(28), dp(10), dp(8));
        toolbar.setBackgroundColor(Color.rgb(19,22,29));
        root.addView(toolbar, new LinearLayout.LayoutParams(-1, dp(76)));

        TextView more = button("⋮", 30);
        toolbar.addView(more, new LinearLayout.LayoutParams(dp(48), -1));
        more.setOnClickListener(v -> showSettings());

        title = new TextView(this);
        title.setText("HTML Viewer");
        title.setTextColor(Color.WHITE);
        title.setTextSize(16);
        title.setTypeface(null, Typeface.BOLD);
        title.setGravity(Gravity.CENTER);
        toolbar.addView(title, new LinearLayout.LayoutParams(0, -1, 1));

        TextView menu = button("☰", 27);
        toolbar.addView(menu, new LinearLayout.LayoutParams(dp(48), -1));
        menu.setOnClickListener(v -> showFiles());

        web = new WebView(this);
        web.setBackgroundColor(Color.rgb(13,15,20));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(true);
        s.setSupportZoom(true);
        s.setBuiltInZoomControls(true);
        s.setDisplayZoomControls(false);
        web.setWebViewClient(new WebViewClient());
        root.addView(web, new LinearLayout.LayoutParams(-1, 0, 1));

        TextView open = new TextView(this);
        open.setText("＋  باز کردن فایل HTML");
        open.setTextColor(Color.WHITE);
        open.setTextSize(15);
        open.setGravity(Gravity.CENTER);
        open.setBackgroundColor(Color.rgb(35,91,180));
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, dp(52));
        p.setMargins(dp(12), dp(8), dp(12), dp(12));
        root.addView(open, p);
        open.setOnClickListener(v -> pickHtml());
    }

    private TextView button(String text, int size) {
        TextView t = new TextView(this);
        t.setText(text); t.setTextSize(size); t.setTextColor(Color.WHITE);
        t.setGravity(Gravity.CENTER); return t;
    }

    private void pickHtml() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("text/html");
        i.putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"text/html","application/xhtml+xml","application/octet-stream"});
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);
        startActivityForResult(i, PICK_HTML);
    }

    @Override protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode == PICK_HTML && resultCode == RESULT_OK && data != null) {
            Uri u = data.getData();
            try { getContentResolver().takePersistableUriPermission(u, Intent.FLAG_GRANT_READ_URI_PERMISSION); } catch (Exception ignored) {}
            openUri(u.toString(), displayName(u));
        }
    }

    private void handleIncoming(Intent intent) {
        if (intent == null) return;
        Uri u = intent.getData();
        if (u == null && Intent.ACTION_SEND.equals(intent.getAction())) {
            Object stream = intent.getParcelableExtra(Intent.EXTRA_STREAM);
            if (stream instanceof Uri) u = (Uri) stream;
        }
        if (u != null) {
            final Uri file = u;
            openUri(file.toString(), displayName(file));
        }
    }

    private String displayName(Uri u) {
        String result = u.getLastPathSegment() == null ? "HTML file" : u.getLastPathSegment();
        Cursor c = null;
        try {
            c = getContentResolver().query(u, null, null, null, null);
            if (c != null && c.moveToFirst()) {
                int ix = c.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (ix >= 0) result = c.getString(ix);
            }
        } catch (Exception ignored) {} finally { if (c != null) c.close(); }
        return result;
    }

    private void openUri(String raw, String name) {
        try {
            Uri uri = Uri.parse(raw);
            InputStream in = getContentResolver().openInputStream(uri);
            if (in == null) throw new IOException("Cannot read file");
            ByteArrayOutputStream out = new ByteArrayOutputStream();
            byte[] buf = new byte[8192]; int n;
            while ((n = in.read(buf)) > 0) out.write(buf, 0, n);
            in.close();
            String html = out.toString("UTF-8");
            currentUri = raw;
            title.setText(name);
            remember(raw, name);
            // The selected document URI is used as the base URL for relative references when supported by its provider.
            web.loadDataWithBaseURL(raw, html, "text/html", "UTF-8", null);
        } catch (Exception e) {
            new AlertDialog.Builder(this).setTitle("خطا در باز کردن فایل")
                .setMessage("فایل قابل خواندن نیست یا دسترسی آن داده نشده است.\n" + e.getMessage())
                .setPositiveButton("باشه", null).show();
        }
    }

    private void remember(String uri, String name) {
        uris.remove(uri); names.remove(name);
        uris.add(0, uri); names.add(0, name);
        while (uris.size() > 40) { uris.remove(uris.size()-1); names.remove(names.size()-1); }
        saveSaved();
    }
    private void loadSaved() {
        String raw = prefs.getString("items", "");
        if (!raw.isEmpty()) for (String line : raw.split("\\n")) {
            int k = line.indexOf('|');
            if (k > 0) { uris.add(line.substring(0,k)); names.add(line.substring(k+1)); }
        }
    }
    private void saveSaved() {
        StringBuilder b = new StringBuilder();
        for (int i=0;i<uris.size();i++) b.append(uris.get(i)).append("|").append(names.get(i).replace("\n"," ")).append("\n");
        prefs.edit().putString("items", b.toString()).apply();
    }

    private void showFiles() {
        if (uris.isEmpty()) {
            new AlertDialog.Builder(this).setTitle("فایل‌های من").setMessage("هنوز فایلی اضافه نشده است.")
                .setPositiveButton("باز کردن فایل", (d,w)->pickHtml()).setNegativeButton("بستن",null).show();
            return;
        }
        String[] items = names.toArray(new String[0]);
        new AlertDialog.Builder(this).setTitle("فایل‌های ذخیره‌شده")
            .setItems(items, (d, which) -> openUri(uris.get(which), names.get(which)))
            .setPositiveButton("＋ افزودن فایل", (d,w)->pickHtml()).setNegativeButton("بستن",null).show();
    }

    private void showSettings() {
        String[] choices = {"مدیریت فایل‌ها","بازنشانی صفحه","درباره برنامه"};
        new AlertDialog.Builder(this).setTitle("تنظیمات")
            .setItems(choices, (d, which) -> {
                if (which == 0) manageFiles();
                else if (which == 1) { if (!currentUri.isEmpty()) openUri(currentUri, title.getText().toString()); else web.loadData("<html dir='rtl'><body style='background:#0d0f14;color:white;font-family:sans-serif;padding:24px'><h2>HTML Viewer</h2><p>یک فایل HTML باز کنید.</p></body></html>", "text/html", "UTF-8"); }
                else new AlertDialog.Builder(this).setTitle("HTML Viewer").setMessage("نسخه 1.0.0\nنمایشگر فایل‌های HTML با WebView اندروید").setPositiveButton("باشه",null).show();
            }).setNegativeButton("بستن",null).show();
    }

    private void manageFiles() {
        if (uris.isEmpty()) { new AlertDialog.Builder(this).setMessage("فایلی برای مدیریت وجود ندارد.").setPositiveButton("باشه",null).show(); return; }
        String[] items = new String[names.size()];
        for (int i=0;i<names.size();i++) items[i] = "حذف  •  " + names.get(i);
        new AlertDialog.Builder(this).setTitle("حذف از فهرست")
            .setItems(items, (d, which) -> new AlertDialog.Builder(this)
                .setTitle("حذف فایل؟").setMessage("فقط از فهرست برنامه حذف می‌شود؛ فایل اصلی پاک نخواهد شد.")
                .setNegativeButton("لغو",null).setPositiveButton("حذف", (dd,ww)->{
                    String gone = uris.remove(which); names.remove(which); saveSaved();
                    if (gone.equals(currentUri)) { currentUri=""; title.setText("HTML Viewer"); web.loadData("<html dir='rtl'><body style='background:#0d0f14;color:white;font-family:sans-serif;padding:24px'>یک فایل HTML باز کنید.</body></html>", "text/html", "UTF-8"); }
                }).show())
            .setNegativeButton("بستن",null).show();
    }
    private int dp(int v) { return (int)(v * getResources().getDisplayMetrics().density + 0.5f); }
    @Override public void onBackPressed() {
        if (web != null && web.canGoBack()) web.goBack(); else super.onBackPressed();
    }
}
