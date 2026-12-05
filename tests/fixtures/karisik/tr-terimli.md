# Sürüm notu

Bu sprintte deploy pipeline'ını sadeleştirdik. Artık her merge request için staging ortamında smoke test çalışıyor, sonuç Slack kanalına düşüyor. Cache katmanında TTL değerini on beş dakikaya indirdik, çünkü eski değer feature flag değişikliklerini geç gösteriyordu. Rollback adımı hâlâ elle yapılıyor. Onu da bir sonraki sprintte script'e bağlayacağız. And the rest.
