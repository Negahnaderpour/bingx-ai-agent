# انیمیشن معرفی BingX AI Agent برای PowerPoint

فایل‌های آماده برای اسلاید معرفی:

| فایل | فرمت | پیشنهاد استفاده |
|------|------|------------------|
| `BingX_AI_Agent_Intro.mp4` | ویدیو 1920×1080، ۵ ثانیه | بهترین کیفیت در PowerPoint |
| `BingX_AI_Agent_Intro.gif` | GIF متحرک | درج سریع به‌عنوان تصویر |
| `preview.png` | فریم پایانی | تصویر ثابت / تامبنیل |

## نحوه قرار دادن در PowerPoint

### ویدیو (پیشنهادی)
1. اسلاید جدید بسازید (ترجیحاً Widescreen 16:9).
2. **Insert → Video → This Device** و فایل `BingX_AI_Agent_Intro.mp4` را انتخاب کنید.
3. ویدیو را Full Slide کنید (کشیدن تا لبه‌ها).
4. در تب **Playback**:
   - Start: **Automatically**
   - ✅ Loop until Stopped (اگر می‌خواهید لوپ شود)
   - ✅ Play Full Screen (اختیاری)

### GIF
1. **Insert → Pictures → This Device**
2. فایل `BingX_AI_Agent_Intro.gif` را انتخاب کنید.
3. در Slideshow به‌صورت خودکار پخش می‌شود.

## بازتولید انیمیشن

```bash
python3 powerpoint-animation/create_animation.py
```

نیازمندی‌ها: `Pillow`, `numpy`, `ffmpeg`
