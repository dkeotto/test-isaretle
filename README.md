# Test İşaretle

Çoktan seçmeli PDF testlerine düzenlenebilir kalem işaretleri ekleyen kişisel Codex becerisi. Mevcut notları korur ve çıktıyı ayrı bir PDF olarak üretir.

## Codex ile kullanım

Beceri klasörünü Codex’e tanıttıktan sonra kitabı ve gerekiyorsa ayrı cevap anahtarını ekle. Örnek istekler

> $test-isaretle İlk üç testi olduğu gibi bırak. Kalan soruları cevap anahtarına göre işaretle. Hepsi doğru olsun.

> $test-isaretle 285 soruda 25 yanlış simüle et. Çıkarım sorularına ağırlık ver. Doğru şıkları mavi harfle göster.

Kişisel tarzda doldurma için varsayılan yanlış oranı 25/285’tir. Yanlış sayısı simülasyon içindir ve gerçek sınav performansını göstermez.

## Komut satırı

Python ortamında bağımlılıkları kur. İlk komut sayfalardaki metin ve aday şık konumlarını çıkarır. [Plan biçimini](SKILL.md#uygulama) kullanarak her sorunun doğru cevabını ve koordinatlarını doğrula. İkinci komut doğrulanmış planı uygular.

```sh
python -m pip install -r requirements.txt
python scripts/mark.py kitap.pdf --scan 12 13 14
python scripts/mark.py kitap.pdf --plan plan.json --out Isaretli.pdf
```

Betik tek başına cevap anahtarını yorumlamaz. Zorluk puanları ve çeldiriciler planda yer alır. Komut satırında `errors` belirtilmezse tüm sorular doğru işaretlenir.

## Gizlilik

`scripts/strokes.json` kişisel kalem örnekleri içerir. Kitapları, cevap anahtarlarını ve çalışma planlarını yerel tut.
