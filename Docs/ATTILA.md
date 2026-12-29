# Attila: kesin tasarım

Tarihçi Priskos'un anlattığı Hun hükümdarının bu oyuna özgü yorumu. Filmlerdeki, dizilerdeki, oyunlardaki Attilalar,
heykeller ya da gerçek bir oyuncu örnek alınmaz.
(O) işaretliler kullanıcının onayladığı tarif (`KADRO.md`), (S) işaretliler Claude'un seçimi (26.12.2026).

## Kişilik
Az konuşur, hiç geri durmaz. Küçük gözleriyle rakibini tartar, üstüne yürür, kaçanı kırbacıyla çeker.
Kötü adam değildir: sade yaşayan, gururlu bir bozkır hükümdarı. Süsü yalnız kemer tokasındadır.

## MetaHuman
| Bölge | Hedef |
|---|---|
| Yaş, boy | 47 yaş, 1,68 m, geniş göğüslü, iri başlı (O). Kısa kalın boyun, ağır omuzlar (S) |
| Yüz | Geniş elmacık, enli çene, alında ve göz kenarında rüzgâr çizgileri (S) |
| Burun | Kökü basık, kanatları geniş, ucu yuvarlak (S; Priskos'un tarifi) |
| Göz | Küçük (O), derinde, koyu kahve, dış köşesi hafif yukarıda (S) |
| Kaş | Düz, orta kalın, burna yakın (S) |
| Sakal | Seyrek ve kır (O): çenede uzunca, yanakta tek tük; bıyığı ince, uçları aşağı sarkar (S) |
| Saç | Koyu, kır telli, arkaya çekilip ensede deri bağla tutturulmuş uzun kuyruk (S). Başı açıktır, taç yoktur (S) |
| Ten | Esmer, güneş ve rüzgâr yanığı (S) |

Kontrol: yüz tanınmış birini andırıyorsa burun, göz aralığı ve çene değiştirilir.

## Kostüm
- Koyu deri zırh (O): kolsuz, uyluğun ortasına iner, yanları ata binmek için yırtmaçlı (S)
- Zırhın üstünde demir ve kemik pullar (O): enli, dikdörtgene yakın, altları yuvarlak; üç sıra demir, bir sıra kemik (S)
- Omuzları örten kurt kürkü yaka (O): kurşuni, uçları açık, sırtı koyu (S)
- Altında koyu vişne yün kaftan (S): dizde biter, kolları bileğe kadar
- Enli deri kemer, sade altın toka (O); yandan sarkan iki kayış ucu (S)
- Bileklerde deri kolluk, üstünde üçer kemik plaka (S)
- Bol keçe rengi şalvar, yumuşak deri binici çizmesi, baldırda çapraz kayış, ağzında dar kürk şerit (S)

## Eşyalar
- Kılıç (O): "bozkırda bulunan kutlu kılıç". 90 cm, düz, iki ağızlı, karincalanmış koyu çelik; kısa altın balçak, ortasında tek kızıl taş, deri sarılı kabza (S)
- Örgü kırbaç (O): 3,2 m, koyu deri, kemik halkalı kısa sap. Beklerken sol elinde üç halka toplanmış durur, vuruşta açılır (S)

## Hareketler
Süreler dövüş çekirdeğinden (`Combat/ArenaCombat.cpp`) gelir. Duruş: sol omuz önde, gövde öne yüklü, kılıç sağda alçakta, toplanmış kırbaç sol elde.

| Anahtar | Hareket | Vuruş anı | Toplam |
|---|---|---|---|
| Light1, Light2, Light3 | Sağdan çapraz kesiş, soldan ters kesiş; üçüncüde büyük adım ve tepeden çapraz | 0,14 / 0,14 / 0,22 sn | 0,44 / 0,45 / 0,76 |
| Heavy | Kılıcı arkadan dolandırıp bütün gövdesiyle yatay biçer | 0,46 sn | 1,12 |
| S1 "Kırbaç" | Sol kolu geriden öne savurur, kırbaç açılıp rakibi sarar, geri çeker | 0,24 sn | 0,58 |
| S2 "Bozkır fırtınası" | Kılıç açıkta üç tam dönüş | 0,22 - 0,77 sn | 1,19 |
| Special "Tanrı'nın gazabı" | Kılıcını göğe kaldırır, "bırak" der gibi indirir; oklar yağar | 0,50 sn | 0,90 |
| Win | Kılıcını taşa saplar, iki elini kabzaya koyup ufka bakar (O) | - | 8,0 |
| Finisher "Kıyamet süvarileri" | Kılıcını kaldırıp ileri gösterir, arkasından süvariler geçer (O). Sahne kamera kesmesiyle açılır, araları 3,2 m olur; önce Attila'nın yüzü, sonra oklar ve gölge atlılar, sonunda yine Attila | - | 3,5 |

Giriş (O): kırbacını şaklatır. Seçim ekranında kırbaç ve kılıç gösterisi yapar.

## Oyundaki hâli (onaylandı 26.12.2026)
- Saç bizim yapımımız, 16.700 tel (`Art/attila_hair.py`).
- Kırbaç dövüşte kameradan seçilsin diye 2,1 kat kalın çizilir (giriş ve seçimde gerçek kalınlığında), ucunun geçtiği yerde ince toz izi kalır.
- Kol ve eller hiçbir harekette zırhın içinden geçmez: kostümün kalınlığı ölçülür, kol onun dışına çözülür (`Art/arm_guard.py`).
- Menüde, girişte ve bitiricide önünde yumuşak bir dolgu ışığı yanar, sahneler biraz daha açık pozlanır (`DA_Attila` > `IntroShot` > `Fill`, `Lift`). Gölge atlıların kenarları gün batımı renginde parlar.
- "Tanrı'nın gazabı" okları Attila'nın arkasından eğik gelip yere saplanır; 2,1 kat kalın, 1,3 kat uzundur. Her okun yanına yalnız görüntü olan iki ok daha düşer. Vuruş kuralları ve hasar değişmedi.
- Oyundan kareler: `Docs/Attila/oyunda_*.jpg`.
