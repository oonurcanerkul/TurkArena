#pragma once
#include "CoreMinimal.h"
#include "ArenaMenu.h"
#include "GameFramework/HUD.h"
#include "ArenaHUD.generated.h"

class AArenaGameMode;
class UFont;
class UTexture2D;
enum class EArenaWord : uint8;

/**
 * Bütün arayüz: menü, ayarlar, hareket listesi, dövüş göstergeleri, duraklatma ve sonuç. Fareyle tıklanan yerleri de o bilir.
 * Yazılar ve parçalar tek atlastadır (Art/Menu/atlas.html). Ölçüler 2560x1600 tasarımın pikselidir; K bunları ekrana çevirir.
 */
UCLASS()
class TURKARENA_API AArenaHUD : public AHUD
{
	GENERATED_BODY()

public:
	AArenaHUD();
	virtual void DrawHUD() override;

	/** Verilen noktadaki menü parçası; yoksa false. */
	bool SpotAt(float X, float Y, int32& OutRow, int32& OutItem) const;

private:
	struct FSpot { float X, Y, W, H; int32 Row, Item; };

	/** Yalnızca sürekli değişen sayılar için: süre ve kare sayacı. */
	UPROPERTY() TObjectPtr<UFont> Roboto;
	UPROPERTY() TObjectPtr<UTexture2D> Atlas;
	/** Atlasta bulunamayan son yazı; testler boş olmasını bekler. */
	FString Lacking;
	TArray<FSpot> Spots; // ekran pikseli
	/** Parçaların parlaklığı: üstüne gelince yavaşça artar, gidince söner. */
	TMap<int32, float> Heats;
	float Trail[2] = { 1.f, 1.f };
	float MouseX = -1.f, MouseY = -1.f;
	float FrameTime = 1.f / 60.f;
	/** K: tasarım pikselinin ekrandaki boyu. W, H: ekranın tasarım pikseliyle boyu. Up: tasarımın üst kenarı, alt kenarlar çakışıkken. */
	float K = 1.f, W = 0.f, H = 0.f, Up = 0.f;
	int32 PageKey = 0;
	float Clock = 0.f;
	bool bPress = false, bAsked = false;

	void Tile(float X, float Y, float Wide, float High, float U, float V, float UWide, float VHigh, const FLinearColor& Tint, bool bAdd);
	void Box(float X, float Y, float Wide, float High, const FLinearColor& Color);
	/** Yazıyı kalem noktasından (sol, taban çizgisi) çizer; Room verilirse o ene sığacak kadar küçülür. Döndürdüğü: yazının eni. */
	float Say(const FString& Text, EArenaWord Kind, float X, float Y, const FLinearColor& Color, float Align = 0.f, float Size = 1.f, float Room = 0.f);
	/** Atlas parçası; boyu verilmezse kendi boyunda. Köşesi olanlar bozulmadan uzar. */
	void Sprite(const FString& Name, float X, float Y, float Wide = 0.f, float High = 0.f, const FLinearColor& Tint = FLinearColor::White, bool bAdd = false, bool bMirror = false);
	/** Sayı yazar; Y yazının üst kenarıdır. */
	void Number(const FString& Text, float X, float Y, float Size, const FLinearColor& Color, float Align);
	/** İnce ya da kalın ışıklı çubuk, Y ortasıdır. Late: geriden gelen açık renk iz. */
	void Bar(float X, float Y, float Wide, float Share, const TCHAR* Fill, bool bThick = false, float Late = 0.f, bool bMirror = false);
	/** Tuş resmi. Döndürdüğü: eni. */
	float KeyCap(const FString& Key, float X, float Y, float High, float Lit = 0.f, float Alpha = 1.f);
	void Line(float X, float Y, float Wide, const FLinearColor& Color, bool bCentre = false);

	/** Tıklanabilir yer açar; fare üstündeyse true. */
	bool Spot(int32 Row, int32 Item, float X, float Y, float Wide, float High);
	float Warm(int32 Kind, int32 Row, int32 Item, bool bOn);
	void Pill(int32 Row, int32 Item, const FString& Text, float X, float Y, float Wide, bool bOn, bool bCentre);
	/** Oklu seçim: ortada değer, altında kaçıncı olduğu. */
	void Picker(const AArenaGameMode& Mode, const FArenaRow& One, int32 Row, float Left, float Right, float Middle, float Y);
	void Cards(const AArenaGameMode& Mode, const FArenaRow& One, int32 Row, float X);
	/** Alt sayfaların karartması ve başlığı. Döndürdüğü: içeriğin başladığı yükseklik. */
	float Sheet(const TCHAR* Title, float High);
	void Skills(const AArenaGameMode& Mode, float X, float Y, float Step, bool bCost);

	void DrawHome(const AArenaGameMode& Mode);
	void DrawOptions(const AArenaGameMode& Mode);
	void DrawMoves(const AArenaGameMode& Mode);
	void DrawPause(const AArenaGameMode& Mode);
	void DrawTitle(const AArenaGameMode& Mode);
	void DrawFight(const AArenaGameMode& Mode);
	void DrawSide(const AArenaGameMode& Mode, int32 Side);
	void DrawSkills(const AArenaGameMode& Mode, int32 Who);
};
