---
name: test-isaretle
description: "Çoktan seçmeli PDF testlerini cevap anahtarına göre tamamla, önceki kalem izlerini ve kişisel işaretleme biçimini koru. Kullanıcı test kitabını benim tarzımda doldur, Reading 12 gibi işaretle, zor sorulara belirli sayıda yanlış dağıt, mavi tik ve soru işareti ekle veya işaretli PDF’yi güncelle dediğinde kullan."
---

# Test İşaretle

Kullanıcıya işaretlenmiş, kontrol edilmiş PDF teslim et. Mevcut notları koru. Kaynak kitabı değiştirmeden ayrı bir çıktı hazırla. Kullanıcı daha önce oluşturulan çıktıyı güncellemek istiyorsa o dosyanın doğrulanmış son sürümünü kullan.

## Kapsam ve varsayılanlar

1. Kitabın başından, ortasından ve sonundan sayfalar aç. PDF sayfa numarası, baskı sayfası, test ve soru numaralarını ayrı tut. Önceden çözülmüş soruları tek tek belirle. Yarım kalan testlerde yalnızca boşları tamamla. Anahtar, kaynakça, kapak ve boş sayfaları olduğu gibi bırak.
2. Kullanıcının son talebine öncelik ver. Bu beceriyle kişisel tarzda doldurma istendiğinde varsayılan yanlış oranını 25/285 al. Toplamı en yakın tam sayıya yuvarla. Örneğin 285 yeni soru için 260 doğru ve 25 yanlış planla. Kullanıcı sayı verdiyse tam o sayıyı uygula. Hepsi doğru istenirse sıfır yanlış yap. Sadece kontrol veya çözümlü anahtar istendiğinde yanlış üretme. Simüle edilen sonuçları kullanıcının gerçek başarısı gibi sunma.
3. Revizyonda hedefi nihai yanlış sayısı olarak yorumla. Önceki hatalar korunacaksa onları hedefe dahil et. İlk 5 yanlışın 25’e çıkarılması 20 yeni hata gerektirir. Önceden çözülmüş kişisel notları izin verilmedikçe hesaba katma veya değiştirme.
4. Cevap anahtarını hem metin hem görsel olarak denetle. Her testte soru sırası ve şık sayısını doğrula. Sütunlu anahtarlarda metin çıkarma sırası karışabilir. Anahtar yoksa soruları çöz, belirsiz cevapları açıkça bildir. Eksik eşleşmeleri tahmin ederek doldurma.

## Kalem tarzı

Önce örnek sayfalardaki siyah çizgileri, düzeltme harflerini ve tikleri incele. Yeni örnekler verilirse onlara öncelik ver. Örnek yoksa scripts/strokes.json içindeki önceki çalışmadan türetilen kalem profiliyle devam et. Kişisel kitap dosyalarını beceriye ekleme.

- Seçilen şıkkı hafif sağa yükselen dar, yer yer üst üste geçen siyah ovallerle çevrele. Bazı diğer seçenekleri çapraz tek çizgiyle ele. Satır aralıklarına göre ölçekle.
- Doğrulara yaklaşık yarı saydam, açık mavi, geniş tik koy. Yanlışlarda çeldiriciyi siyah oval içine al, doğru harfi açık mavi yaz ve siyah soru işareti ekle. İkinci oval koyma.
- Sorunun anlamını değiştiren olumsuzlukların, ana fikir ve çıkarım ifadelerinin, seçilmiş paragraflarda cevabı destekleyen sözcüklerin altını doğal çizgilerle çiz. Her sayfayı aynı yoğunlukta işaretleme. Karekodlardan, görsellerden ve komşu sütunlardan uzak dur.

## Yanlışların dağılımı

Metinle şıkları karşılaştır. İki yakın seçenek, örtük neden-sonuç, çıkarım, kapsam ayrımı, olumsuz kök, yazarın tutumu veya farklı cümleleri birleştirme gerektiren sorulara 4–5 puan ver. Doğrudan metinde bulunan bilgiye 1–2, orta zorluğa 3 ver. Salt soru uzunluğuna göre karar verme. Yüksek puanlı sorular için metinde kısmen desteklenen ancak önemli bir ayrıntıda hatalı olan çeldiriciyi belirle. Mümkünse hedeften fazla aday oluştur. Farklı testlere yay ve son seçimi gözden geçir.

## Uygulama

Python, numpy ve pypdf kullan. Sayfa taraması için pypdfium2 gerekir. Komutlarda betiğin bu beceriye göre tam yolunu kullan. Çalışma planını ve ara çıktıları geçici çalışma alanında tut.

```sh
python scripts/mark.py kitap.pdf --scan 12 13 14
python scripts/mark.py kitap.pdf --plan plan.json --out Isaretli.pdf
```

Tarama her PDF sayfası için bir JSON satırı verir. Metni ve aday merkezleri sayfa düzeniyle karşılaştır. Taranmış belgelerde OCR veya görsel konumlandırma kullan. Dönük sayfalarda önce koordinatları ve mevcut notları birlikte dönüştür. Dikey düzende aynı sütundaki şıkları yukarıdan aşağı diz. Yatay şıklarda merkezleri ve çizim alanını elle doğrula.

Örnek plan yalnızca veri biçimini gösterir. Her yeni kitap için gerçek değerleri çıkar.

```json
{
  "errors": 1,
  "seed": 285,
  "style": {"pen": 1.244, "marker": 9.95},
  "questions": [
    {
      "id": "T12-Q01",
      "test": 12,
      "page": 67,
      "key": "C",
      "labels": {"A":[59,381],"B":[59,350],"C":[59,319],"D":[59,288],"E":[59,257]},
      "box": [15,220,264,402],
      "review": [80,118,209,230],
      "lines": [[115,215,406]],
      "avoid": [[228,195,267,234]],
      "difficulty": 5,
      "distractor": "B"
    }
  ]
}
```

- Sayfayı 1’den başlat. Tüm koordinatları PDF noktası ve sol alt başlangıçla ver. Kutularda sıralama sol, alt, sağ, üst. Her soruya benzersiz, kalıcı bir id ver. id içinde eğik çizgi kullanma.
- labels her seçenek harfinin merkezidir. box şık alanını sınırlar. review tik veya harf ve soru işareti için ayrılan alandır. lines her satır için başlangıç x, bitiş x, çizgi y değerlerini içerir. avoid korunan dikdörtgenleri içerir. Ölçüleri, çizgi sınırlarını ve QR bölgelerini sayfaya göre değiştir.
- Yalnızca yanlış adayı olanlara difficulty ve distractor ekle. Korunacak hatalara keep_error değerini true ver. Betik yüksek puanlara öncelik tanır, aynı sayfa ve testte birikmeyi azaltır. Değişmez seed ve id değerleri kullan. Yeni plan önceki betik işaretlerini aynı id ile günceller. Etiketsiz eski işaretleri silme veya üst üste çizme. Gerekirse temiz kaynaktan doğrulanmış planı yeniden oluştur.
- Betik çalışmazsa hatayı gider veya aynı kontrolleri eşdeğer bir PDF yöntemiyle uygula. İlk denemede sorun varsa yeni çıktı yolu seç.

## Son kontrol

Dosyayı yeniden aç. Her soru için ovalin tek bir şıkkı çevrelediğini, anahtar ve düzeltme harfinin uyuştuğunu, istenen toplamı ve doğru/yanlış sayısını kontrol et. İlk ve son testleri, tüm düzeltmeleri ve sıkışık yerleşimleri görsel olarak incele. Önceden çözülmüş kısımların, bağlantıların ve karekodların korunduğunu kaynakla karşılaştır. Hatalı konumları düzelterek yeniden üret. Kullanıcıya PDF bağlantısını, müdahale edilen soru sayısını, dağılımı ve varsa belirsiz sonuçları kısa biçimde ilet.
