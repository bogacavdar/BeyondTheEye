# Dövüş planı (30 Aralık 2026)

Boğaç'ın isteği: "vuruş hissini çok iyi bir hale getirip dövüş mekaniklerine odaklanmamız lazım."
**Durum: 1. adım (kusursuz kaçış) 0.21 ile yayında. 2–5 kodda yok.**

## Bugünkü eksik
- Düşmanın yalnızca canı var. Ağır saldırı çoğunlukla "daha çok hasar" demek; ne zaman kullanılacağı bir karar değil.
- Sersemleyen düşmana yapılacak özel bir hamle yok.
- Ağır saldırıda basılı tutmanın anlamı yok.

## Sıra
1. **Kusursuz kaçış (yapıldı, `scripts/perfect_dodge.gd`).** Kızıl saldırı, atılma başladıktan sonraki 0,24 sn içinde vurursa ağır çekim (0,24 sn), bir atılma hakkı ve sonraki saldırıya 1,6 kat hasar (1,6 sn bekler).
   - İçinden geçmek de, işaretin içindeyken atılıp alandan çıkmak da sayılır. Altın saldırı, yerde kalan alan (sel, girdap) ve yansıyan hasar sayılmaz (`hero.soft_hit`).
   - Yeni bir kalıcı hasar alanı `take_damage` çağırıyorsa çevresinde `soft_hit` açılmalı, yoksa sınırsız atılma verir.
   - Oda kaydında sayaç: `kusursuz`.
2. **Denge kırma.** Büyük düşman ve boss'ta can çubuğunun altında ince denge çizgisi. Ağır saldırı, karşı vuruş ve parry kırar; hafif vuruş az işler. Biterse düşman diz çöker.
3. **Bitirici.** Diz çökmüş düşmana ağır saldırı tuşuyla silaha özel son darbe: altı silaha altı ayrı hamle.
4. **Yüklenen ağır saldırı.** Tuşu basılı tut, tam parladığı anda bırak: daha çok hasar ve denge kırma. Erken ya da geç bırakan normal ağır vurur.
5. **Düşman ritmi.** Aynı düşmanın tek vuruş yerine ara sıra iki ya da üç vuruşluk dizi yapması; altın ve kızılın aynı dizide karışması. En son, çünkü oyuncu önce 1–4'ü öğrenmeli.

## Kurallar
- Yeni tuş yok: hepsi eldeki tuşlarla (atılma, ağır, parry).
- Her adımdan sonra zorluk bot koşularıyla ölçülür; bölüm zorluk eğrisi korunur.
- `aries_boss.gd` değişmez.
