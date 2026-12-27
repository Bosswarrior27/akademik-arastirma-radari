# Akademik Araştırma Radarı — Otomatik Literatür & Fikir Sistemi

Bu paket, Feminist Coğrafya, Ekonomi Coğrafyası, Çevre Psikolojisi ve Coğrafya Felsefesi ekseninde güncel makaleleri otomatik tarayıp kaynakçaya dönüştüren ücretsiz bir GitHub Pages + Actions kurulumudur.

## Kurulum (3 Adım)
1. GitHub'da yeni bir depo (repository) oluşturun ve bu klasörün tüm içeriğini (`.github` klasörü dahil) yükleyin.
2. **Settings → Actions → General → Workflow permissions** bölümünden **Read and write permissions** seçeneğini açın.
3. **Settings → Pages** bölümünden kaynağı **Deploy from a branch (`main` / root)** seçip kaydedin.

Her gün saat **08:00 TSİ**'de `scripts/fetch_literature.py` otomatik çalışır, OpenAlex API üzerinden yeni makaleleri `literatur.json` dosyasına ekler ve siteniz açıldığında güncel liste otomatik görünür.
