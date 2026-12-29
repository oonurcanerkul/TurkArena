# Keloğlan: kesin tasarım

Halk masalı kahramanının bu oyuna özgü yorumu. Yüz, kıyafet ve hareketler sıfırdan tasarlanır;
film, dizi ve çizgi filmlerdeki Keloğlanlar ya da gerçek bir oyuncu referans alınmaz.

## Kişilik
Zeki ve alaycı. Rakibi küçümsediği için değil, düşündürüp hata yaptırmak için sırıtır.
Duruşu gevşektir; vuruş anında yüzü bir anda ciddileşir.

## MetaHuman
| Bölge | Hedef |
|---|---|
| Yaş, boy | 24 yaş, yaklaşık 1,74 m; ince, çevik, ön kolları güçlü |
| Kafa | Uzunca oval, belirgin arka kafa, kulaklar hafif açık |
| Saç | Yok. Kazınmış başta çok hafif kök gölgesi |
| Ten | Orta buğday, güneş yanığı; burun ve elmacıklarda kızarıklık, az çil |
| Kaş | Kalın, düz, sol kaş biraz yukarıda |
| Göz | Ela, hafif çekik, köşelerinde gülme çizgisi |
| Burun | Orta boy, kemeri eskiden kırılmış gibi hafif sağa kaçık |
| Ağız, çene | İnce üst dudak, sağ köşesi kalkık; dar ama net çene |
| Sakal | 3 günlük, seyrek |
| İz | Sol kulağın üstünde 3 cm eski yara |

Kontrol: yüz tanınmış birini andırıyorsa burun, göz aralığı ve çene değiştirilir.

## Kostüm 1: Köylü (varsayılan)
- Ham keten gömlek, kolları dirseğe kıvrık, yakası terli
- Turkuaz yün yelek; omuzda hardal, sırtta bordo elde dikilmiş yama
- Dokuma kuşak (bordo, hardal, turkuaz), bordo şalvar, dizleri aşınmış
- Deri çarık, bileklerden baldıra keten sargı
- Belde sapan ve taş kesesi

## Kostüm 2: Yoldaki savaşçı (sonradan açılır)
- Aynı turkuaz yelek, üstünde tek omuzda dövülmüş deri omuzluk
- İki kolda deri kolluk, sağda bakır perçin
- Kısa, kül rengi keçe pelerin; daha koyu şalvar, uzun deri çizme
- Değneğin ucunda bakır başlık

## Değnek
Budaklı kızılcık, 1,45 m, 3 cm kalınlık. İki ucunda demir halka, ortasında yıpranmış deri sarım.

## Animasyon listesi
Süreler dövüş çekirdeğinden gelir. Montaj kendiliğinden bu süreye sığdırılır, önemli olan vuruş anının oranıdır.

| Anahtar | Hareket | Süre | Vuruş anı |
|---|---|---|---|
| Light1 | Değnekle sağdan yatay | 0,39 sn | 0,13 sn |
| Light2 | Soldan geri dönüş | 0,39 sn | 0,12 sn |
| Light3 | Alttan yukarı savuruş | 0,61 sn | 0,19 sn |
| Heavy | İki elle tepeden iniş | 0,92 sn | 0,42 sn |
| S1 | Sapanla taş atma | 0,52 sn | 0,26 sn |
| S2 | Değnekle üç tur dönüş | 1,00 sn | 0,20-0,70 sn |
| Special | Rakibin duruşunu taklit edip vuruş | hamleye göre | hamleye göre |
| Dodge | Alçak kayarak kaçış | 0,36 sn | - |
| Hit | Geriye sendeleme | 0,28-0,80 sn | - |
| Stun | Baş dönmesi, değneğe tutunma | yaklaşık 1 sn | - |
| Ko | Geriye düşüş | serbest | - |
| Win | Değneğe yaslanıp elma ısırma | serbest | - |

Montaj dışında döngüler: bekleme, blok, dört yöne yürüyüş ve dört yöne koşu.

## Sahneler
- **Giriş:** Değneği omzunda çevirir, rakibi süzüp sırıtır.
- **Bitirici, "Gökten üç elma":** İki elma rakibi sersemletir, üçüncüyü havada değnekle vurup rakibi serer. Kansız.

Giriş, zafer ve bitirici gerçek karakterle oynuyor. Belgede yazmayan ayrıntılar gece seçildi. Kostüm değiştirme henüz kodda yok.

## Kabul ölçütü
1. Yüz yakın planda plastik durmuyor, tanınmış birine benzemiyor.
2. Kumaş, deri ve ten aynı ışıkta birbirinden ayrılıyor.
3. Ayak kaymıyor, değnek elden ayrılmıyor.
4. Dövüş sırasında akıcı oynanıyor; hedef 1080p'de 60 kare.
