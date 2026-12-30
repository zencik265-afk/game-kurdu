# GAME KURDU

Flask tabanlı, neon temalı oyun ve sohbet platformu.

## Kurulum (Windows / VS Code)

1. Python 3.10 veya üstünü kur.
2. Bu klasörü VS Code ile aç.
3. Terminalde çalıştır:

```bash
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
py app.py
```

4. Tarayıcıdan `http://127.0.0.1:5000` adresini aç.
5. İlk kayıt olan kullanıcı otomatik yönetici olur. Sonraki kayıtlar normal üyedir.

## Özellikler
- Üyelik ve giriş, güvenli parola hashleme
- SQLite kullanıcı ve sohbet verisi
- Socket.IO ile anlık genel sohbet
- Profil biyografisi, XP ve liderlik tablosu
- Refleks, sayı tahmin ve XOX mini oyunları
- İlk kullanıcıya yönetici paneli

## İnternete yayınlama
Yerel bilgisayarındaki `127.0.0.1` adresi yalnızca kendi bilgisayarında çalışır. Herkese açmak için projeyi HTTPS destekleyen bir Python hosting/VPS servisine yükle. Hosting ortamında `SECRET_KEY` değerini uzun ve rastgele bir değer yap; `ADMIN_USERNAME` ile yönetici hesabını belirleyebilirsin. Socket.IO destekleyen bir servis kullan. Üretimde SQLite yerine PostgreSQL önerilir.

## Güvenlik notları
Bu proje çalışan bir başlangıç sürümüdür; herkese açmadan önce HTTPS, CSRF koruması, hız sınırı, moderasyon/şikâyet iş akışı, yedekleme ve gizlilik metni eklenmelidir. Admin ilk kayıt olan hesaptır; canlıya almadan önce kayıt sırasını kontrol et.


## Render yayını
Bu proje için Render Web Service ayarları:
- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn -w 1 --threads 100 app:app`
- `SECRET_KEY`: Render'da uzun, rastgele ve gizli bir değer olarak ayarla.

Not: Ücretsiz web servisleri 15 dakika etkinlik olmadığında uykuya geçebilir. Bu sürüm SQLite kullandığı için ücretsiz servisteki yerel veritabanı kalıcı depolama garantisi vermez; herkese açmadan önce kalıcı disk veya PostgreSQL'e geçiş yapılmalıdır. Ücretsiz PostgreSQL kaynaklarının süre sınırları olabilir.
