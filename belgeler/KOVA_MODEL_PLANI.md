# Kova model aşaması planı

Yalnız plan. Konsept onaylanmadan model yapılmayacak, oyun koduna dokunulmayacak.

## Değişmeyecekler
Yarıçap 1,3; can 5400; hasar çarpanı 1,30; bütün süreler, saldırılar, evre eşikleri, yer işaretleri ve uyarı renkleri. Her biri boss testinin temel değerinde kayıtlı.

## Kod sınırı
- Yeni model kodu yalnız `aquarius_boss.gd` içinde kalır. `aries_boss.gd` değişmez; öteki on boss ondan türüyor.
- `_build()` yalnız görünen parçaları değiştirir. Işık, parçacık ve yer işareti (`tele`) kurulumu kalır.
- `_animate()` yalnız görünüş açıları gerekiyorsa değişir.

## Korunacak düğümler
| Düğüm | Bugünkü görevi | Yeni modelde |
|---|---|---|
| `urn` | hazırlıkta −0,5'ten −1,7'ye, vuruşta −1,9 radyana eğilir; darbe ve su döküşünün habercisi | ayrı parça; dönüş noktası testinin omza oturduğu yer |
| `arm_r` | testiyi tutar, oynamaz | testi altındaki kol; adı ve yeri kalır |
| `arm_l` | fırtına, küre, sel ve yeni çağ saldırılarında kalkar | ayrı parça; dönüş noktası omuz |
| `head` | dönmez | ayrı düğüm; yüz ve şimşek saç bunun altında |
| `m_eye` | hazırlıkta parlaklığı 5'ten 19'a çıkar | yalnız gözler ve testi ağzındaki ince halka |
| `m_body` | vurulunca parlar | gövde gölgelendiricisinin `flash` değerine bağlanır |
| `m_spark` | saç ve kıvılcımlar | şimşek saç; parlaklığı düşürülür |
| `mane` | testiden akan su, evreyle artar | testi ağzına bağlanır |

`m_body` standart malzeme olarak kalmalı, çünkü `_animate()` her karede ona yazıyor. Yeni gölgelendirici aynı `_flash` değerini ayrıca alır.

## Tepenin can çubuğunun altından çıkması
- Bugün tepe 5,3 m, kükrerken 5,5 m. Can çubuğunun alt kenarı 1080p ekranda üstten 76 piksel.
- Aynı oyun kamerasıyla hesap (tepenin ekranda üstten yeri):

| Tepe | kahramana 3 m | 4,2 m | 6 m |
|---|---|---|---|
| 5,3 m (bugün) | 64 | 32 | −12 |
| 4,4 m | 139 | 106 | 59 |
| 4,2 m | 155 | 121 | 74 |

- **Hedef: tepe en çok 4,3 m.** Yakın ve orta uzaklıkta çubuktan tamamen çıkar. Boss 6 m'den uzaktayken ya da ekranın üst köşesindeyken yine yaklaşabilir; bunu yalnız kamera çözer ve kameraya dokunmuyoruz.
- Nasıl: testi başın üstünde değil yanında, omuz hizasında durur. Cübbenin yere uzaklığı 0,57 m'den 0,35 m'ye iner; süzülme hissi kalır.
- Heybet boydan değil enden gelir: testi ve açık kolla genişlik 2,6 m'den yaklaşık 3,2 m'ye çıkar. Vuruş yarıçapı aynı kaldığı için gövde 1,3 m yarıçapın içinde tutulur, yalnız testi ve kol dışarı taşar.

## Parlamanın kısılması
- Beyaz gövde ve beyaz baş kalkar; ten koyu arduvaz, cübbe mor.
- Işıyan alan yalnız göz, saç uçları, testi ağzı ve ikinci evrede çatlaklar. Hedef: duran karede beyaza patlayan alan model alanının %3'ünden az.
- Lacivert arenada kenarı ayıran açık mor kenar ışığı; şimşek uyarısıyla karışmaması için camgöbeği değil.

## İkinci evre
- İki testi yüzeyi: sağlam ve çatlak. `_enter_phase(2)` anında çatlak ışığı 0'dan 1'e açılır; geometri değişmez.
- Çatlaklardan kısa yıldırım kıvılcımları çıkar (en çok 3 küçük parça).
- Üçüncü evrede çatlak ışığı güçlenir, saç uzar. `_enter_phase` içindeki süreler ve çağrılar aynı kalır.
- Çatlak ışığı sürekli orta düzeyde kalır; saldırı uyarısı olan göz parlamasından her zaman sönük olur.

## Ön yükleme
- Model `const` + `preload` ile `aquarius_boss.gd` içinde tutulur. `room_base.gd:25` bu dosyayı zaten önceden yüklediği için model oda açılırken hazır olur; ortak koda satır eklemek gerekmez.
- Bedeli: bu bellek bütün odalarda tutulur. Sınır: GLB 3 MB, dokular 1024 piksel. Ölçüm fazla çıkarsa yalnız Kova odalarında yükleme seçeneği ayrıca sorulur.

## Adımlar
1. Boğaç'ın seçtiği konsepti parçalara ayır: gövde ve cübbe, baş, sol kol, sağ kol, testi. Her biri için temiz tek resim.
2. Gövdeyi ve testiyi ayrı üç boyuta çevir. Şimşek saçı üretmeden, elle kur; ince çatallar üç boyuta çevrilirken erir.
3. Boyu, dönüş noktalarını ve üçgen sayısını ayarla (hedef 60 bin altı).
4. Doku ve çatlak haritası.
5. `aquarius_boss.gd` bağlantısı.
6. Boss testi: 12/12 ve temel değerle aynı sonuç.
7. Tek pencerede oyun içi önce-sonra çekimi; tepe, parlama ve yüz okunurluğu ölçümü.

## Riskler
- **Yelpaze gibi açılan ince parçalar** (saç, halka, sızan bulut) üç boyuta temiz çevrilmez; bunlar elle kurulacak.
- **Testi ve kol kesişmesi:** testi 1,4 radyan daha eğiliyor. Ağız başa çarpmasın diye dönüş ekseni omuzun dış kenarında olmalı; bütün eğim aralığı ekransız ölçülecek.
- **Uçta tek nokta cübbe:** havada durduğu gölgeden anlaşılıyor; gölge kapanmamalı.
