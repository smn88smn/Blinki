from pathlib import Path

p = Path("app/src/main/java/com/panko/htmlviewer/MainActivity.java")
s = p.read_text(encoding="utf-8")

def replace(old, new, label):
    global s
    if old not in s:
        raise SystemExit("خطا: بخش موردنظر پیدا نشد: " + label)
    s = s.replace(old, new, 1)
    print("OK:", label)

replace(
"    private LinearLayout root, toolbar;\n    private TextView title, status;",
"    private LinearLayout root, toolbar, initialFileBar;\n    private TextView title, status;",
"فیلدهای رابط کاربری"
)

replace(
'TextView menu = button("☰", 27); toolbar.addView(menu, new LinearLayout.LayoutParams(dp(48), -1)); menu.setOnClickListener(v -> showFiles());',
'TextView menu = button("☰", 27); toolbar.addView(menu, new LinearLayout.LayoutParams(dp(48), -1)); menu.setOnClickListener(v -> showProjectMenu());',
"منوی سه‌خط"
)

old = """        LinearLayout actions = new LinearLayout(this); actions.setPadding(dp(10), dp(6), dp(10), dp(10)); actions.setOrientation(LinearLayout.VERTICAL); actions.setBackgroundColor(Color.rgb(19,22,29));
        TextView folder = actionButton("📁  واردکردن پوشه پروژه"); actions.addView(folder, new LinearLayout.LayoutParams(-1, dp(46))); folder.setOnClickListener(v -> pickFolder());
        LinearLayout row = new LinearLayout(this); actions.addView(row, new LinearLayout.LayoutParams(-1, dp(44)));
        TextView zip = actionButton("ZIP پروژه"); TextView html = actionButton("فایل HTML");
        row.addView(zip, new LinearLayout.LayoutParams(0, -1, 1)); row.addView(html, new LinearLayout.LayoutParams(0, -1, 1));
        zip.setOnClickListener(v -> pickZip()); html.setOnClickListener(v -> pickHtml()); root.addView(actions);"""

new = """        initialFileBar = new LinearLayout(this);
        initialFileBar.setPadding(dp(14), dp(8), dp(14), dp(10));
        initialFileBar.setBackgroundColor(Color.rgb(19,22,29));
        TextView initialFile = actionButton("📄  انتخاب فایل اولیه HTML");
        initialFile.setTextSize(15);
        initialFileBar.addView(initialFile, new LinearLayout.LayoutParams(-1, dp(54)));
        initialFile.setOnClickListener(v -> pickHtml());
        root.addView(initialFileBar);"""

replace(old, new, "نوار پایین جدید")

replace(
'private void openRelative(String rel,String name){currentPath=rel;title.setText(name);remember(rel,name);String url="https://appassets.androidplatform.net/projects/"+encodePath(rel);web.loadUrl(url);status.setText("در حال اجرای پروژه • Chromium WebView");}',
'private void openRelative(String rel,String name){currentPath=rel;if(initialFileBar!=null)initialFileBar.setVisibility(View.GONE);title.setText(name);remember(rel,name);String url="https://appassets.androidplatform.net/projects/"+encodePath(rel);web.loadUrl(url);status.setText("در حال اجرای پروژه • Chromium WebView");}',
"مخفی‌کردن نوار هنگام اجرای پروژه"
)

replace(
'private void showWelcome(){String html=',
'private void showWelcome(){if(initialFileBar!=null)initialFileBar.setVisibility(View.VISIBLE);String html=',
"نمایش نوار در صفحه شروع"
)

old = """    private void showFiles(){if(paths.isEmpty()){new AlertDialog.Builder(this).setTitle("پروژه‌های اخیر").setMessage("هنوز پروژه‌ای وارد نشده است.").setPositiveButton("باشه",null).show();return;}new AlertDialog.Builder(this).setTitle("پروژه‌های اخیر").setItems(names.toArray(new String[0]),(d,w)->{File f=new File(getFilesDir(),"projects/"+paths.get(w));if(f.exists())openRelative(paths.get(w),names.get(w));else new AlertDialog.Builder(this).setMessage("فایل پروژه پیدا نشد؛ دوباره واردش کن.").setPositiveButton("باشه",null).show();}).setNegativeButton("بستن",null).show();}"""

new = """    private void showProjectMenu(){
        String[] items={"✦  پروژه جدید","🗂  پروژه‌های اخیر"};
        new AlertDialog.Builder(this).setTitle("مدیریت پروژه‌ها").setItems(items,(d,w)->{
            if(w==0)showNewProjectDialog(); else showRecentProjects();
        }).setNegativeButton("بستن",null).show();
    }

    private void showNewProjectDialog(){
        String[] items={"📁  واردکردن پوشه پروژه","🗜  واردکردن پروژه ZIP","📄  واردکردن فایل HTML"};
        new AlertDialog.Builder(this).setTitle("ساخت / افزودن پروژه").setItems(items,(d,w)->{
            if(w==0)pickFolder(); else if(w==1)pickZip(); else pickHtml();
        }).setNegativeButton("انصراف",null).show();
    }

    private void showRecentProjects(){
        if(paths.isEmpty()){
            new AlertDialog.Builder(this).setTitle("پروژه‌های اخیر")
                .setMessage("هنوز پروژه‌ای وارد نشده است. برای شروع، «پروژه جدید» را انتخاب کن.")
                .setPositiveButton("باشه",null).show();
            return;
        }
        new AlertDialog.Builder(this).setTitle("پروژه‌های اخیر")
            .setItems(names.toArray(new String[0]),(d,w)->{
                File f=new File(getFilesDir(),"projects/"+paths.get(w));
                if(f.exists())openRelative(paths.get(w),names.get(w));
                else new AlertDialog.Builder(this).setMessage("فایل پروژه پیدا نشد؛ دوباره واردش کن.")
                    .setPositiveButton("باشه",null).show();
            }).setNegativeButton("بستن",null).show();
    }"""

replace(old, new, "منوی پروژه‌ها")

backup = p.with_suffix(".java.backup")
backup.write_text(p.read_text(encoding="utf-8"), encoding="utf-8")
p.write_text(s, encoding="utf-8")
print("\\nانجام شد. نسخه پشتیبان:", backup)
print("فایل MainActivity.java اصلاح شد.")
