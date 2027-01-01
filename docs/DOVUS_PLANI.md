# Dövüş planı (30 Aralık 2026)

Boğaç'ın isteği: "vuruş hissini çok iyi bir hale getirip dövüş mekaniklerine odaklanmamız lazım."
**Durum: 1. adım (kusursuz kaçış) 0.21 ile yayında. 2., 3. ve 4. adım (denge kırma, bitirici, yüklenen ağır) 0.22 ile yayında. 5 kodda yok.**

## Bugünkü eksik
- Düşmanın yalnızca canı var. Ağır saldırı çoğunlukla "daha çok hasar" demek; ne zaman kullanılacağı bir karar değil.
- Sersemleyen düşmana yapılacak özel bir hamle yok.
- Ağır saldırıda basılı tutmanın anlamı yok.

## Sıra
1. **Kusursuz kaçış (yapıldı, `scripts/perfect_dodge.gd`).** Kızıl saldırı, atılma başladıktan sonraki 0,24 sn içinde vurursa ağır çekim (0,24 sn), bir atılma hakkı ve sonraki saldırıya 1,6 kat hasar (1,6 sn bekler).
   - İçinden geçmek de, işaretin içindeyken atılıp alandan çıkmak da sayılır. Altın saldırı, yerde kalan alan (sel, girdap) ve yansıyan hasar sayılmaz (`hero.soft_hit`).
   - Yeni bir kalıcı hasar alanı `take_damage` çağırıyorsa çevresinde `soft_hit` açılmalı, yoksa sınırsız atılma verir.
   - Oda kaydında sayaç: `kusursuz`.
2. **Denge kırma (yapıldı, `scripts/poise.gd`).** İri düşman, seçkin, ikizler ve boss'ta can çubuğunun altında ince, soluk çizgi. Ağır saldırı (hamle süresi x 36), karşı vuruş (45) ve savuşturma (45) kırar; hafif vuruş az işler (süre x 12, kombo bitiricisi iki katı), kusursuz kaçıştan sonraki vuruş 1,5 kat. Yetenek, yanma ve yoldaş dengeye işlemez.
   - Denge: iri 90, seçkin 70, iri seçkin 120, ikiz 110, boss 150. Biterse düşman 2,0–3,0 sn diz çöker ve iki kat hasar alır; çizgi dolunca kalkar. Her çöküşten sonra dengesi 1,25 kat artar (en çok iki katı). 4 sn (boss ve ikizde 7 sn) vurulmazsa toparlanır.
   - İri düşmanda savuşturma + karşı vuruş tam bir çöküş eder.
   - Düşman hamlesinin ortasındaysa çökmek için hamlenin bitmesini bekler. Boss betiklerine dokunulmaz; kural dışarıdan `stun()` çağırır.
   - Çizgi düşmanda ilk denge hasarına kadar görünmez. Renkli halka, parlama, ok yok (Boğaç kırmızı/sarı efekt ve ok sevmiyor).
   - Ölçüm (bot): normal botta ölüm 12 → 11, geç kaçanda 11 → 11; Koç boss'u dövüşün %7'sinde dizde (yaklaşık 45 sn'de bir). Boss eşiği 220 iken 4 dakikada bir-iki çöküyordu, fazla seyrekti.
   - Denetim: 13 boss, 12 iri düşman ve seçkin (`work/denge/dene.gd`), evrim, odalar, hikâye, gizli: hata 0. İki oyunculu ve gerçek telefon denenmedi.
   - Oda kaydında sayaç: `diz`. İki oyunculuda ev sahibi hesaplar (`Net.send_poise`), iki taraf da aynı sürümde olmalı.
3. **Bitirici (yapıldı, `scripts/finisher.gd`).** Diz çökmüş düşman menzildeyken ağır saldırı tuşu silaha özel son darbeyi indirir; düğmenin adı "BİTİRİCİ" olur. Bekleme süresi aranmaz, kombo sürerken basılırsa sıraya girer.
   - Kılıç: içinden geçip arkada patlayan kesik. Orak: dönerek yükselen biçiş. Gürz: sıçrayıp çakılma. Mızrak: sapla, tut, yukarı sök. Zincir: başın üstünde hızlanan turlar, sonra meteor. Yay: uzun geriliş, delip geçen tek ok.
   - Hasar: dizdeki iki katla birlikte ağır saldırının 4,4–8,4 katı; normal iri düşmanı çoğunlukla bitirir, boss'un canının %3–14'ü (ikizlerden birinde %20). Hepsi son darbede iner. Bir çöküşte bir bitirici; darbe diz çöküşü bitirir, yani önce kombo yapmak da bir seçimdir.
   - Bu sırada kahraman dokunulmaz. Düşmanın arkasında kalıyorsa kameranın gördüğü yana kayar.
   - Efekt: silah renginde iz, düşmanın kendi kırıntısı, gürz ve zincirde zemin kırığı. Halka, ok, kırmızı/sarı parlama yok.
   - Denetim: altı silah iri düşmanda, 13 boss (`work/denge/fin.gd`, `finboss.gd`), evrim, odalar, hikâye, gizli: hata 0. Her fırsatta bitirici yapan botta (12 çöküşte 11 bitirici) ölüm normalde 11, geç kaçanda 11 (0.21: 12 ve 11); botlar boss'a ulaşmadığı için boss dövüşünün süresi bu ölçümde yok. İki oyunculu, gerçek telefon ve insan eli denenmedi.
   - Oda kaydında sayaç: `bitirici`. İki oyunculuda diğer oyuncu hareketi değil yalnız sonucu görür.
4. **Yüklenen ağır saldırı (yapıldı, `scripts/charged.gd`).** Ağır tuşu basılı tutulursa kahraman hamlenin en gergin anında bekler; silah 0,5 sn'de bembeyaz parlar ve 0,25 sn parlak kalır. O an bırakılırsa iki kat hasar, iki kat denge ve %15 uzun menzil. Erken ya da geç bırakan normal vurur; 1,15 sn'de kendiliğinden vurur.
   - Kısa basış gecikmesiz, eskisi gibi. Yalnız `heavy` ve `combo_heavy`; atılma ağırı yüklenmez. Öğle Güneşi evriminin kendi dolumu olduğu için onda kapalı.
   - Beklerken yavaş yürünür ve nişan döner. Atılma iptal eder, darbe yiyen yükü kaybeder. Ağır bekleme süresi bırakınca başlar.
   - Görüntü: ay beyazı silah parlaması, uçta tek ışıltı, tok tık sesi. Parladığı an iri düşmanın arkasından da görünür. Halka, kırmızı/sarı parlama yok; vuruşta zemin kırığı.
   - Oda kaydında sayaç: `yuklenen`. İpucu dördüncü ağır vuruştan sonra bir kez çıkar.
   - Denetim: `work/denge/yuk.gd` (altı silah; kısa, erken, tam, geç, hep basılı, darbe ve atılmayla iptal): hata 0.
   - Ölçüm: fırsat buldukça yükleyen botta (denemelerin yaklaşık yarısı dolu) ölüm normalde 10, geç kaçanda 12 (0.21: 12 ve 11). Ölümsüz bot 180 sn'de Aslan'ın canını yükleyerek 1427'ye, yüklemeden 1511'e indirdi: boss dövüşü belirgin kısalmıyor. Evrim, odalar, hikâye, gizli: hata 0. Gerçek telefon, iki oyunculu ve insan eli denenmedi.
5. **Düşman ritmi.** Aynı düşmanın tek vuruş yerine ara sıra iki ya da üç vuruşluk dizi yapması; altın ve kızılın aynı dizide karışması. En son, çünkü oyuncu önce 1–4'ü öğrenmeli.

## Kurallar
- Yeni tuş yok: hepsi eldeki tuşlarla (atılma, ağır, parry).
- Her adımdan sonra zorluk bot koşularıyla ölçülür; bölüm zorluk eğrisi korunur.
- `aries_boss.gd` değişmez.
