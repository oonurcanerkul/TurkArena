# Nasreddin Hoca: kesin tasarım

Halk fıkralarındaki Hoca'nın bu oyuna özgü yorumu. Yüz, kıyafet ve hareketler sıfırdan tasarlanır;
film, dizi, çizgi film ve heykellerdeki Hocalar ya da gerçek bir oyuncu örnek alınmaz.
(O) işaretliler kullanıcının onayladığı tarif, (S) işaretliler Claude'un seçimi (25.12.2026, "sen seç, sonunda yaz").

## Kişilik
Sakin ve oturaklı, gözleri güler. Acele etmez; vuruş anında yaşından beklenmeyecek kadar çeviktir. Kızmaz, şaşırtır.

## MetaHuman
| Bölge | Hedef |
|---|---|
| Yaş, boy | 65 yaş, 1,70 m, göbekli, çevik (O). Omuzları yuvarlak, ön kolları güçlü (S) |
| Yüz | Yuvarlağa yakın geniş yüz, dolgun elmacık, derin gülme çizgileri, göz torbaları (S) |
| Burun | İri, ucu yuvarlak, kemeri belli belirsiz (S) |
| Göz | Koyu kahve, dış köşeleri hafif aşağıda, güler gibi kısık (S) |
| Kaş | Gür (O), kır, uçları dağınık (S) |
| Sakal | Göğse inen, kır (O); ağız çevresi beyaza yakın, bıyık sakala karışır (S) |
| Ten | Orta buğday, güneş görmüş; burun ve yanakta kızarıklık, şakakta yaş lekeleri (S) |

Kontrol: yüz tanınmış birini andırıyorsa burun, göz aralığı ve çene değiştirilir.

## Kostüm
- Beyaz kavuk (O): yeşil keçe külah üstüne kat kat dolanmış pamuk tülbent (S)
- Toprak yeşili cübbe (O): yün, önü açık, baldıra iner, geniş kollu, kenarı koyu kordonlu (S)
- Çizgili entari (O): krem pamuk, ince kahve ve bordo çizgi, yakası düğmeli, dizin altına iner (S)
- Geniş kuşak (O): kiremit rengi dokuma, göbeğin üstüne sarılı; içine düdük sokulu (S)
- Kahverengi şalvar, yün çorap, arkası basık deri yemeni (S)

## Eşyalar
- Ceviz baston (O): 1,05 m, kıvrık saplı, budaklı, ucu demir yüksüklü (S)
- Bakır kazan (O): dövme bakır, içi kalaylı, iki kulplu (S)
- Düdük: kiraz ağacından, 14 cm (S)

## Hareketler
Süreler dövüş çekirdeğinden (`Combat/ArenaCombat.cpp`) gelir.

| Anahtar | Hareket | Vuruş anı |
|---|---|---|
| Light1, Light2, Light3 | Bastonla sağdan, soldan kısa vuruş; üçüncüde kıvrık sapla dürtüş | 0,16 / 0,15 / 0,24 sn |
| Heavy | Bastonu iki elle tepeden indirir | 0,48 sn |
| S1 "Kazan doğurdu" | Kazanı 0,62 sn kalkan gibi tutar, gelen vuruşu karşılar; sonra kazan sarkar, 0,3 sn açık kalır. Uzaktan gelen taş yavru kazan olarak geri fırlar | 0,04 sn |
| S2 "Parayı veren düdüğü çalar" | Düdüğü ağzına götürüp öttürür | 0,30 sn |
| Special "Göle maya" | Kaşıkla göle maya çalar gibi yere eğilir, üç dalga yayılır | 0,50 sn |
| Win | Kazanına oturur, sakalını sıvazlar | - |
| Finisher "Ya tutarsa" | Yere maya çalar, meydan göle döner, rakip batar; Hoca omuz silker | - |

Giriş (O): eşeğine ters binmiş gelir.
