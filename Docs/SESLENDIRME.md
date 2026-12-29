# Seslendirme ve müzik
Anlatım yağlı güreş cazgırı ağzıyladır; "KO", "finish", "raunt" kullanılmaz.

**Anlatıcı konuşur** (kullanıcı istedi, "kabadayı" sesini seçti): orta yaşlı, tok sesli, muzip bir mahalle ağabeyi. Ses özgündür, kimsenin taklidi değildir. Sözler `Art/anlatici.py`, seçme ve işleme `Art/anlatici_bitir.py` içinde; oyunda `AArenaGameMode::Call` söyletir, aynı sözü art arda söylemez, sözlerin arası en az birkaç saniyedir. Ekrandaki yazılar kısa kalır.
Altta stat kaydından gerçek bir kalabalık uğuldar (`AmbSeyirci`): dövüşte kısık, tur aralarında gür, menüde kapalı.

| An | Ekrandaki söz | Ses |
|---|---|---|
| Tanıtım | Kahramanın adı | Davul zurna ya da mehter, seyirci karşılar (`CrowdHail`) |
| Tur başı | Er meydanına! / İkinci güreş / Son güreş | Davul, seyirci kabarır (`CrowdStart`) |
| Yere seriliş, bitirici | Sırtı yere geldi / bitiricinin adı | Coşku (`CrowdCheer`) |
| Savuşturma | Maşallah! | "Ooo" (`CrowdOoh`, en sık 5 saniyede bir) |
| Duvara çarpma | Vay anam vay! | İrkilme (`CrowdGasp`) |
| Beraberlik, süre, yenilgi | Yenişemediler / Vakit doldu / Kısmet başka sefere | Hayıflanma (`CrowdAww`) |
| Zafer | Er meydanı senin | Tezahürat patlar, 2. saniyede davul zurnaya yer açar, ezgi bitince yeniden coşar (`CrowdWin`) |
| Yeniçerinin bitiricisi | Bismişah! / Allah! Allah! / Osmanlı tokadı | `VoEndYeniceri`, sonra tokat |

Davul, zurna ve mehter ezgileri `Art/sounds.py` ile sıfırdan üretildi. Seyirci `Art/seyirci.py`, silahlar `Art/savas.py` ile gerçek kayıtlardan kurulur (hepsi CC0). Bir sesin çeşitleri `Parry`, `Parry2`, `Parry3` diye adlanır; oyun gelişigüzel seçer. Değnek ile bastonun sesi ayrıdır (`ParryTahta`). Seyirci görünmez, yalnızca sesi vardır.
Bir sesi değiştirmek için `Import/Sounds/` içindeki dosyayı aynı adla değiştir, `TURKARENA_YENILE=1` ile yeniden aktar.

**Vuruş, kalkan ve acı sesleri 28.12.2026'da yenilendi** (`Art/savas.py`): kesikler sebze ve kavun kayıtlarından, acı sesleri gerçek insan seslerinden kuruldu. Kalkana inen darbe ayrı bir takımdır; Gemini adını bilmeden dinleyip kalkan olarak tanıdı. Kaynaklar: `KAYNAKLAR.md`.

## Menü müziği
Özgün, sözsüz, La minör, dakikada 77 vuruş, 2 dk 4 sn, dikişsiz döngü (`Art/menu_muzik.py`; dinlemek için `Docs/Muzik/menu_muzik.mp3`). Ney ve sazla başlar; ezgiyi önce saz, sonra kaval, nakaratta çello ve kemanla birlikte çalar. Yalnız menüde duyulur, kahraman konuşurken kısılır.
## Yeniçerinin nidası (kullanıcı seçti)
Ağa "Bismişah!" diye haykırır, ocak "Allah! Allah!" diye karşılık verir. Söz, kullanıcının gönderdiği videodan alındı; videonun sesi kullanılmadı. Bektaşi gülbankları "Bismişah, Allah Allah" diye başlar, Yeniçeri Ocağı'nda da gülbank okunurdu (TDV İslâm Ansiklopedisi, "Gülbank").
Ses `Art/nida.py` ile kurulur: öfke gerçek insan naralarından, yalnızca heceler yapay sesten gelir. Kayıtların kaynakları `KAYNAKLAR.md` dosyasında.

## Ne işe yaradı, ne yaramadı
- Olmadı: Piper ("sıfır duygu") ve Chatterbox ile üretilen "Allahu ekber" denemeleri. Perdeyi yükseltmek ve ses pürüzü eklemek konuşmayı bağırışa çevirmiyor.
- Oldu: gerçek nara ve kalabalık kaydı. Heceler yapay sesten, uzun ünlüler gerçek naradan alınıyor.
- Ölçü: ses tanıma modeli (CED, AudioSet etiketleri) beğenilmeyen denemelere %65-77 "konuşma" demişti. Yeni ses üretince önce buna bakılmalı.
- Seyirciyi kısa kayıtları üst üste bindirerek kurmak olmadı ("çok kötü oluyor"). Yerine dolu bir statta alınmış tek parça kayıtlar kondu, perdesine dokunulmadı.
- Silah sesinde sivri tepeyi dalgayı ezerek indirmek sesi yapaylaştırıyor; `savas.py` o birkaç milisaniyenin yalnız sesini kısar. Çelik, kuyruğu duyulmazsa "tokat" sanılıyor.
- Anlatıcı "Yere serdi" sözünü tek başına "yır serdi" okuyor, "Ve yere serdi" doğru çıkıyor. Yeni söz üretince iki denetim yapılır: `anlatici_bitir.py` okunuşu ölçer, sonra Gemini dosyayı kör dinleyip duyduğunu yazar.
- Yeniçerinin hecelerinden üçü Piper "fettah" ile üretildi. O model İngilizce "lessac" sesinden eğitildiği için ticari satıştan önce lisansına bakılmalı.
- Hesapla üretilen çalgılar (saz, ney, keman) müzikte de yapay duyuldu; her nota gerçek kayıttan alınınca düzeldi. Asıl fark insan elinde: zaman ve şiddet cümle içinde salınır, uzun nota makine gibi yeniden vurulmaz, davul seyrek ve ağırdır.
- Müziği Gemini'ye iki sürümü kör karşılaştırarak dinletmek işe yarıyor; tek sürüme verdiği puan turdan tura oynuyor.
