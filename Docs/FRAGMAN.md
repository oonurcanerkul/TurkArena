# Tanıtım fragmanı

95,5 saniye, saniyede 24 kare, 2560x1440 (görüntü 2,39:1, üstte ve altta siyah bant). Tamamı oyunun kendi karakterleriyle Unreal'da çekildi; ücretli hizmet ve hazır müzik kullanılmadı.

## Hikâye
1. **Keloğlan:** gece, yanan köy. Diz çökmüş, Aykız'ın yazmasına sarılmış: "Ölme… Aykızım. Ölme…" Yazma ışığa dönüşüp dağılır.
2. **Nasreddin Hoca:** soğuk şafak, sisli göl. Dizine kadar suda, ayakta. Son mayayı döker, su kıpırdamaz: "Bu sefer… Tutmadı."
3. **Battal Gazi:** toz fırtınası, yıkılan sur. Kılıcını sürüyerek yürür, Aşkar'ın dizginini bulur: "Kalkanım herkese yetti. Bir sana yetmedi… Aşkarım."
4. **Yarık:** "Üç evren düştü." Sekiz köşeli yıldız göğü yarar.
5. **Türk Arena:** üçü gece Galata'ya düşer. Keloğlan sırtüstü, Hoca ayakta kavuğunu tutarak, Battal tek diz üstünde. "Geriye tek meydan kaldı."
6. **Kazan:** savaşmazlar. Gökten Hoca'nın kazanı ortalarına düşer. Battal, Aşkar'ın dizginini; Keloğlan, yazmanın son ışığını içine bırakır. Hoca son mayayı döker: "Ya… tutarsa?" Bir an hiçbir şey olmaz. Sonra maya tutar, ışık göğe yükselir ve oyunun adı oradan doğar.
7. **Ad ve şaka:** Hoca ters çevirdiği kazanın üstünde, ötekiler başında: "Kazanan, kazanı alır."

Kullanıcının istediği: üçü de savaşı kaybetmiş ve yara bere içinde, ama üç yenilgi birbirine benzemeyecek. İlk sürümden sonra: replikler kalsın, sesler duyguyu geçirsin, meydanda savaş olmasın, yalnız bakışıp iç çeksinler. İkinci sürümden sonra: bakışma bomboş kalmış, yalnız o bölüm değişik bir senaryoyla değişsin (25.12.2026).

## Yeniden üretmek
Editör ve oyun kapalı olmalı. Süreler ve çekim sırası tek yerde: `Art/Film/plan.py`.

| Ne | Komut |
|---|---|
| Birkaç deneme karesi | `Art\Film\cek.ps1 -Cekim k_yuz -Kare 0,40,90` |
| Bütün film, son kalite (bitmiş çekimleri atlar) | `Art\Film\hepsi.ps1` |
| Müzik ve ses karışımı | Blender python'u ile `Art\Film\muzik.py Saved\Fragman\ses Saved\Fragman\ses\fragman.wav` |
| Kurgu, tam boy | `Art\Film\kurgu.ps1` |
| Telefon için küçük dosya (tam boydan sonra) | `Art\Film\kurgu.ps1 -Kucuk` |

Bir çekimi yeniden almak için `Saved\Fragman\kare\<çekim>` klasörünü silip `hepsi.ps1` çalıştırılır.

## Dosyalar
- `Art/Film/sahneler.py`: mekânlar ve çekimler. `sahne.py`: ışık, sis, ateş, kamera yardımcıları. `cekim.py`: kare kare çekim.
- `Art/Film/duruslar.py`: yas, yürüyüş, maya dökme hareketleri. `dunya.py`: yıkık ev, sur, ok, yazma modelleri.
- `Tools/film_al.py`, `film_dunya.py`: bunları Unreal'a alır; yaralı yüz ve kanlı, yırtık giysi malzemeleri de burada. Oyundaki karakterler değişmez.
- `Art/Film/seslendir.py`: duygulu sesleri üretir. `sesec.py`: denemeleri ölçüp en uygununu seçer. `ses.py`: seçileni sahnenin saatine oturtur. `Tools/film_yuz.py`: ağız ve yüz hareketi. (`replikler.json`, `konus.ps1`: ilk sürümün bilgisayar sesi; şimdi yalnız sözün doğru söylendiğini ölçmeye yarıyor.)
- `Art/Film/yazilar.json`: yazı kartları ve alt yazılar.
- `Source/TurkArena/ArenaFilm.*`: yalnız çekimde kullanılan oyun kipi.

## Sesler
Konuşmalar ve iç çekişler VoxCPM2 ile bu bilgisayarda üretildi (Apache 2.0, yayında kullanılabilir). Ses yazılı bir tariften doğar, hiç kimsenin kaydı kullanılmaz. Modelin sayfası yapay zekâ ile üretilen sesin belirtilmesini istiyor: yayında açıklamaya yazılmalı. Model `C:\dev\SesModeli` içindedir (projenin ve yedeğin dışında); çekimle aynı anda çalıştırılmaz, ekran kartının belleği ikisine yetmez.

```
C:\dev\SesModeli\python\python.exe Art\Film\seslendir.py Saved\Fragman\ham_duygu keloglan,hoca 6
C:\dev\SesModeli\python\python.exe Art\Film\sesec.py Saved\Fragman\ham_duygu Saved\Fragman\ham keloglan=14
```

**Kendi sesini koymak:** kayıt `Saved\Fragman\ham_duygu\<ad>.wav` yerine konur (keloglan, hoca, battal, evren, meydan, saka, tutarsa, ic_keloglan, ic_hoca, ic_battal). Sonra sırayla `ses.py`, `film_yuz.py`, `muzik.py`, konuşmalı çekimler (k_yuz, h_yuz, b_yuz, n_maya, saka) ve kurgu yeniden çalışır.
