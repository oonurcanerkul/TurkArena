# Türk Arena

Türk halk kahramanlarının Galata Meydanı'nda dövüştüğü 1'e 1 dövüş oyunu. Unreal Engine 5.9 ve C++ ile yapıldı, telefonda tarayıcıdan oynanan bir sürümü de var.

*A 1v1 fighting game with Turkish folk heroes, built with Unreal Engine 5.9 and C++, plus a browser version for phones. [English summary below](#english).*

**[▶ Tarayıcıda oyna / Play in the browser](https://oonurcanerkul.github.io/TurkArena/Mobil/)**: telefonu yan çevir, "Bilgisayara karşı"yı seç.

![Battal Gazi, Keloğlan'a karşı](Docs/Arayuz/dovus.jpg)

| Menü | Attila'nın girişi |
|---|---|
| ![Menü](Docs/Arayuz/menu.jpg) | ![Attila](Docs/Attila/oyunda_giris.jpg) |

## Neler var
- **Beş kahraman:** Keloğlan, Nasreddin Hoca, Battal Gazi, Attila, Yeniçeri. Her birinin kendi becerileri ve bitiricisi var. Yeniçeri'nin gerçek modeli henüz yok, yerinde ahşap talim mankeni duruyor.
- **Dövüş çekirdeği motordan bağımsız:** 60 Hz sabit adım, saf C++ (`Source/TurkArena/Combat`). Aynı kuralların JavaScript sürümüyle 600 maçta karşılaştırılıyor.
- **Üç düzey yapay zekâ**, her kahramanın kendi dövüş huyuyla.
- **İki kişilik oyun:** aynı ekranda, klavye ya da Xbox uyumlu kolla. Gerçek kolla henüz denenmedi.
- **Telefon sürümü** (`Mobil/`): dört kahraman, bilgisayara karşı maç.
- **Dört arena:** Galata bitti. Kapalıçarşı, Travertenler ve Köprü ölçülü taslak hâlinde.

## Bu depoda ne yok
Unreal içerik dosyaları (`Content/`) ve aktarılan model ve sesler (`Import/`) burada değil. Karakterler Epic'in MetaHuman içeriğiyle yapıldı ve herkese açık bir depoda paylaşılmıyor. Bu yüzden **depoyu indiren kişi Unreal oyununu ekran görüntülerindeki gibi çalıştıramaz.** Kod okunabilir, testler çalışır, telefon sürümü oynanır.

## Telefon sürümünü çalıştırma
Kurulum istemez, küçük bir web sunucusu yeter:

```
npx http-server .
```

Sonra tarayıcıda sunucunun verdiği adresin sonuna `/Mobil/` ekle ve "Bilgisayara karşı"yı seç. Oda koduyla karşılıklı maç, burada yalnız aynı tarayıcının iki sekmesi arasında çalışır; ayrı telefonlar için gereken bağlantı bu depoda yok.

## Testler
Visual Studio 2022 (C++) ve Node.js gerekir, Unreal gerekmez:

```
Tests\sina.bat
```

1. C++ dövüş kurallarını JavaScript sürümüyle adım adım karşılaştırır.
2. Oyunun Unreal katmanını taklit bir motorda 61 tam maç oynatır.

`Import/` klasörü olmadığından ikinci test ses ve model dosyalarının varlığını denetlemez ve bunu ekrana yazar.

## Klasörler
| Klasör | İçinde |
|---|---|
| `Source/` | Oyunun C++ kodu |
| `Mobil/` | Telefon sürümü (JavaScript) |
| `Tests/` | Kural karşılaştırması, taklit motor, oyun içi denemeler |
| `Art/` | Model, kostüm, hareket, doku ve ses üreten Blender Python betikleri |
| `Tools/` | Unreal editöründe çalışan kurulum ve paketleme betikleri |
| `Docs/` | Karakter tasarımları, arenalar, seslendirme, kaynaklar |

## Yapay zekâ kullanımı
Kodun ve betiklerin büyük kısmı yapay zekâ araçlarıyla yazıldı. Anlatıcının sesi de yapay zekâyla üretildi; gerçek bir kişinin sesi ya da taklidi değildir.

## Lisans
Kod [Apache-2.0](LICENSE) ile lisanslıdır. Görseller, sesler ve karakter tasarımları bu lisansa **dahil değildir**; ayrıntı için [NOTICE](NOTICE), dış kaynaklar için [Docs/KAYNAKLAR.md](Docs/KAYNAKLAR.md).

Unreal ve Unreal Engine, Epic Games'in tescilli markalarıdır. Bu proje Epic Games ile bağlantılı değildir.

## English
Türk Arena is a 1v1 fighting game starring figures from Turkish folklore and history: Keloğlan, Nasreddin Hodja, Battal Gazi, Attila and a Janissary (still a placeholder model).

- **Engine-independent combat core** in plain C++ at a fixed 60 Hz step, checked against a JavaScript implementation over 600 matches.
- **Headless tests:** `Tests\sina.bat` runs that comparison and plays 61 full matches of the Unreal layer on a mock engine. It needs Visual Studio 2022 and Node.js, not Unreal.
- **Browser version** in `Mobil/`: serve the repository with any static web server, open `/Mobil/` and pick "Bilgisayara karşı" (versus computer). It is made for phones held sideways.
- **Not included:** Unreal content and imported assets. The characters are built on Epic's MetaHuman content, which is not shared here, so the full Unreal game cannot be run from this repository alone.
- **AI use:** most of the code and scripts were written with AI tools, and the announcer's voice is AI-generated.
- **License:** code is Apache-2.0. Images, audio and character designs are not covered; see [NOTICE](NOTICE).

Code comments and documents are in Turkish.
