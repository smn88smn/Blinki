# HTML Viewer (Android)

اپ اندرویدی برای باز کردن فایل‌های HTML داخل برنامه با Android WebView.

## امکانات نسخه 1
- انتخاب فایل HTML از مدیر فایل اندروید
- باز شدن فایل با گزینه Open with / اشتراک‌گذاری به برنامه (در صورت ارائه توسط مدیر فایل)
- نمایش داخل WebView با امکان بزرگ‌نمایی و پیمایش
- نوار بالا با منوی فایل‌ها در سمت راست و تنظیمات در سمت چپ
- فهرست فایل‌های اخیر
- حذف فایل از فهرست برنامه (فایل اصلی دستگاه حذف نمی‌شود)
- ساخت APK با GitHub Actions

## ساخت APK با Termux و GitHub Actions
1. فایل ZIP را استخراج کنید.
2. پوشه پروژه را به مخزن GitHub خود منتقل کنید.
3. در Termux وارد پوشه پروژه شوید و اجرا کنید:

```bash
git init
git add .
git commit -m "Initial HTML Viewer app"
git branch -M main
git remote add origin https://github.com/USERNAME/REPOSITORY.git
git push -u origin main
```

اگر مخزن از قبل ساخته شده، آدرس remote را با آدرس مخزن خودتان جایگزین کنید.
4. در GitHub وارد تب **Actions** شوید و اجرای `Build Android APK` را باز کنید.
5. پس از موفقیت، از بخش Artifacts فایل `HTML-Viewer-debug` را دانلود کنید و APK داخل آن است.

## نکته فنی
نسخه فعلی محتوای HTML را می‌خواند و در WebView نمایش می‌دهد. بارگذاری فایل‌های جانبی با مسیر نسبی (CSS/JS/تصویر) به پشتیبانی Document Provider گوشی بستگی دارد؛ برای پشتیبانی کامل و مطمئن از پروژه‌های چندفایلی، مرحله بعد باید واردکردن یک پوشه کامل HTML و مدیریت دارایی‌های آن باشد.
