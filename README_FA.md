# EVOLVE 0.5.0

## ارتقا در Termux
سرور را با CTRL+C متوقف کن:
```bash
cd ~
cp -r EVOLVE EVOLVE_BACKUP_050
```
ZIP را در Downloads استخراج و فایل‌ها را روی پروژه کپی کن:
```bash
cd ~/storage/downloads
unzip -o EVOLVE_0.5.0.zip
cp -r EVOLVE_0.5.0/. ~/EVOLVE/
cd ~/EVOLVE
python -m unittest discover -s tests -v
python main.py
```
پوشه `data/` داخل ZIP نیست؛ دیتابیس و توکن قبلی حفظ می‌شوند.

## اتصال مدل محلی
پشتیبانی از سه آداپتور:
- llama.cpp Server: `http://127.0.0.1:8080`
- Ollama: `http://127.0.0.1:11434`
- OpenAI-compatible: ترجیحاً HTTPS

در پنل نوع سرویس و آدرس را انتخاب کن، «آزمایش اتصال و کشف مدل» را بزن و شناسه دقیق مدل برگشتی را وارد کن. سپس مدل را فعال و تنظیمات را ذخیره کن.

برای Termux، مستندات رسمی llama.cpp راهنمای ساخت و اجرای آن را دارند:
https://github.com/ggml-org/llama.cpp/blob/master/docs/android.md

## معماری عصبی هدف
Decoder-only Transformer با 12 لایه، hidden size 768، 12 attention heads، FFN=3072، واژگان 16384 و context=1024. شمار پارامترها محاسبه و گزارش می‌شود. در این نسخه وزن‌ها هنوز ساخته یا آموزش داده نشده‌اند؛ عدد پارامتر، هدف معماری است.

## امنیت
سرور EVOLVE روی 127.0.0.1 باقی می‌ماند. پورت مدل را عمومی نکن و کلیدها را در پیام یا تصویر ارسال نکن.
