# Battal Gazi: kesin tasarım

Destanlardaki serhat kahramanının bu oyuna özgü yorumu. Yüz, kıyafet ve hareketler sıfırdan tasarlanır;
filmlerdeki Battal Gaziler, heykeller ya da gerçek bir oyuncu örnek alınmaz.
(O) işaretliler kullanıcının onayladığı tarif, (S) işaretliler Claude'un seçimi (25.12.2026, "sen seç, sonunda yaz").

## Kişilik
Sabırlı ve ağırbaşlı. Önce bekler, kalkanının arkasından ölçer, sonra tek ve ağır vurur. Yenilen rakibe saygı gösterir.

## MetaHuman
| Bölge | Hedef |
|---|---|
| Yaş, boy | 45 yaş, 1,88 m, geniş omuzlu (O). Kalın boyun, ağır ön kollar (S) |
| Yüz | Köşeli çene, belirgin elmacık, alnında ve göz kenarında yıl çizgileri (S) |
| Burun | Kemerli (O), kemeri belirgin, ucu aşağı bakar (S) |
| Göz | Koyu (O), biraz çukurda, sakin (S) |
| Kaş | Kalın, düz, burna yakın (S) |
| Sakal | Gür, şakakları kır (O); boyu iki parmak, bıyık dudağı açıkta bırakır (S) |
| Ten | Güneş ve rüzgâr yanığı, koyu buğday (S) |
| İz | Elmacıkta ok izi (O): sol elmacıkta 2 cm, çapraz, solmuş (S) |

Kontrol: yüz tanınmış birini andırıyorsa burun, göz aralığı ve çene değiştirilir.

## Kostüm
- Dize inen pullu zırh (O): deri üstüne sırayla bağlanmış demir pullar, kolları dirsek üstünde, önü ve arkası yırtmaçlı (S)
- Solmuş lacivert keten cübbe (O): zırhın altından baldıra iner, kolları bileğe kadar (S)
- Sivri demir miğfer (O): sekiz dilimli, pirinç kuşaklı, yüzü açık (S)
- Kum rengi boyun örtüsü (O): iki kat dolanır, ucu göğse düşer (S)
- Deri kemer, demir toka; bileklerde perçinli deri kolluk; uzun deri çizme (S)

## Eşyalar
- Düz ağır kılıç (O): 98 cm, iki ağızlı, tek oluklu, düz balçak, top topuz (S)
- Yuvarlak kalkan (O): 64 cm, ahşap üstüne deri, demir göbek ve kenar, üstünde sekiz köşeli yıldız (S)

## Hareketler
Süreler dövüş çekirdeğinden (`Combat/ArenaCombat.cpp`) gelir.

| Anahtar | Hareket | Vuruş anı |
|---|---|---|
| Light1, Light2, Light3 | Sağdan kesiş, soldan kesiş; üçüncüde adım atıp saplama | 0,17 / 0,17 / 0,25 sn |
| Heavy | Kalkanı açıp kılıcı tepeden indirir | 0,52 sn |
| S1 "Kalkan duvarı" | Kalkanı yere yakın kurar, omzunu dayar; 0,5 sn sonra açılıp doğrulur, 0,35 sn açık kalır | 0,04 sn |
| S2 "Kale yaran" | Kalkanın arkasında omuz atıp yüklenir | 0,28 sn |
| Special "Aşkar hücumu" | Kılıcını ileri uzatıp atını çağırır | 0,55 sn |
| Win | Kılıcını indirir, rakibini başıyla selamlar (O) | - |
| Finisher "Surların sonu" | Kalkanıyla yüklenip rakibi yükselen sura çarpar (O) | - |

Giriş (O): kılıcını kalkanına iki kez vurur.