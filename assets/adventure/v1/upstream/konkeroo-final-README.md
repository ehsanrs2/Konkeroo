# Konkeroo Design Asset Library v1.0.0

98 PNG assets (93 primary, 5 legacy); 97 have actual alpha transparency. The full-screen background is intentionally opaque. PNG previews in `previews/` are not assets and are excluded from these counts.

## Use
Extract the ZIP, open `catalog.html` in a browser to view every actual asset, and use `manifest.json` to find dimensions, alpha extrema, file hashes, and source notes. Place the asset folders in your application's static asset directory. Use `object-fit: contain` for mascots and badges; don't stretch their aspect ratio. Example:

```html
<img src="/assets/achievements/unlocked/badge-first-step.png" alt="First Step" width="96" height="96">
```

```css
.world { background: #080c30 url('/assets/backgrounds/world-background-16x9.png') center / cover no-repeat; }
.progress { height: 12px; border-radius: 999px; background: #22264c; overflow: hidden; }
.progress > span { display: block; height: 100%; width: var(--progress, 0%); border-radius: inherit; background: linear-gradient(#fff19c,#eaa318); }
```

Use actual HTML text, accessible buttons, dynamic progress, level and localization instead of baked-in UI. Some panel PNGs include static controls; use them as visual references or compose live controls separately. Source logo is low resolution; five reconstructed unlocked badges are approximately 430px native per slice, upscaled to 1024px canvas (not native 1024 detail). Legacy versions preserve the prior direct extraction. Background 16:9 is a composite of existing assets rather than a new full-scene illustration. Partial alpha and subtle glow are intentional; visual testing against light and dark surfaces is recommended. Exact pixel duplicates removed: 0. Semantically similar assets remain for different UI contexts.

## راهنمای فارسی
فایل ZIP را استخراج کنید و `catalog.html` را در مرورگر باز کنید. فایل `manifest.json` شامل مسیر، ابعاد، شفافیت و هش هر تصویر است. برای نشان‌ها و شخصیت‌ها نسبت طبیعی تصویر حفظ شود. متن‌ها، سطح کاربر و نوار پیشرفت را پویا پیاده‌سازی کنید. پوشه `legacy` نسخه‌های اولیه نشان‌ها را نگه می‌دارد. پس‌زمینه تمام‌صفحه عمداً مات است. لوگو وضوح محدود دارد و نشان‌های جدید از برش‌های حدود ۴۳۰ پیکسلی به بوم ۱۰۲۴ پیکسل رسیده‌اند.
