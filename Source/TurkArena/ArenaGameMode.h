#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "ArenaMenu.h"
#include "Combat/ArenaCombat.h"
#include "ArenaGameMode.generated.h"

class AArenaFighter;
class AArenaFx;
class AArenaHorde;
class AArenaSet;
class ACameraActor;
class APlayerController;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

enum class EArenaStage : uint8 { Menu, Intro, Fight, RoundEnd, Finisher, MatchEnd };

/** Maç akışı: girdiyi toplar, çekirdeği sabit 60 Hz'de ilerletir, sahneyi ve kamerayı günceller. */
UCLASS()
class TURKARENA_API AArenaGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AArenaGameMode();
	virtual void Tick(float DeltaSeconds) override;

	EArenaStage Stage = EArenaStage::Menu;
	Arena::FWorldState Match;
	int32 Player = 0;
	int32 Rival = 1;
	int32 Difficulty = 0;
	/** İki kişi aynı ekranda: sağdakini bilgisayar değil arkadaş oynatır. */
	bool bDuo = false;
	/** İki kişilikte kimin hangi kolu tuttuğu; INDEX_NONE klavyedir. */
	int32 Seat[2] = { INDEX_NONE, INDEX_NONE };
	int32 Place = 0;
	/** Haritada kendi ışığın varsa hazır arenalar kurulmaz. */
	bool bCustomMap = false;
	int32 Wins[2] = { 0, 0 };
	int32 Round = 1;
	bool bPaused = false;
	/** Menünün durumu: açık sayfa, klavyenin durduğu satır ve o satırdaki düğme. */
	EArenaPage Page = EArenaPage::Home;
	int32 Row = 0;
	int32 Button = 0;
	/** Son basılan gamepad ise tuş adları ona göre yazılır. */
	bool bPad = false;
	/** Dövüşte son kullanılan fare ise tuşlar sol elin altındakilerle yazılır: Q, E, R, Ctrl. */
	bool bMouse = true;
	/** Tuş yazılarının sırası: 0 klavye, 1 gamepad, 2 fare. */
	int32 Hand(int32 Who = 0) const; // 3 ve 4 iki kişilikte soldakinin ve sağdakinin klavyesi
	/** Kamera yandan bakıyor: iki kişilikte hep, tek kişilikte ayara bağlı. */
	bool SideOn() const;
	bool InMenu() const { return bPaused || Stage == EArenaStage::Menu || Stage == EArenaStage::MatchEnd; }
	/** Şu an ekranda olması gereken satırlar. */
	TArray<FArenaRow> Rows() const;
	FString Banner;
	FString Callout;
	float CalloutTime = 0.f;
	/** Tanıtım çekiminde ekranda olan dövüşçü; yoksa -1. */
	int32 Introducing = -1;
	/** Dövüşçüler kurulurken ekran karanlık kalır; tanıtım, sesi ve hareketi aynı karede başlar. */
	bool InCut() const { return Stage == EArenaStage::Intro && Cut > 0; }
	/** İsim şeridinin tanıtımdaki yeri: 0 ekranın altında, 1 yerinde. */
	double TitleShare() const;
	/** Sahne bu kahraman için aydınlatılmış. */
	bool IsLifted() const { return SceneLift > 0.05f; }

	/** Tests/oyun denemeleri için: guc | can <sayı> | kukla <0|1> | hamle <0|1> <Light|Heavy|Dodge|S1|S2|Special>
	 *  | fare <sağa derece> <yukarı derece> (fare o kadar oynamış gibi)
	 *  | bak <0|1|-1> <açı> <uzaklık> <yükseklik> <bakılan yükseklik> (kamera o dövüşçünün çevresinde durur, -1 bırakır). Yayın sürümünde komutu yoktur. */
	void Try(const TArray<FString>& Words);

protected:
	virtual void BeginPlay() override;

private:
	UPROPERTY() TArray<TObjectPtr<AArenaFighter>> Actors;
	UPROPERTY() TObjectPtr<AArenaSet> Set;
	UPROPERTY() TObjectPtr<AArenaFx> Fx;
	UPROPERTY() TObjectPtr<AArenaHorde> Horde; // Attila maçtaysa kurulur
	UPROPERTY() TObjectPtr<ACameraActor> Camera;
	/** Mermi ve büyü ışığını taşır; GameMode oyunda gizli olduğundan parçalar ona bağlanamaz. */
	UPROPERTY() TObjectPtr<AActor> EffectRoot;
	UPROPERTY() TObjectPtr<UStaticMesh> Sphere;
	UPROPERTY() TObjectPtr<UMaterialInterface> BaseMaterial;
	UPROPERTY() TObjectPtr<UStaticMesh> Cube;
	UPROPERTY() TObjectPtr<UStaticMesh> HorseMesh;
	UPROPERTY() TObjectPtr<UStaticMesh> ArrowMesh;
	/** Mermi, tuzak ve atın geçici görselleri; anahtar çekirdekteki kimliktir. */
	UPROPERTY() TMap<int32, TObjectPtr<UStaticMeshComponent>> Pieces;
	UPROPERTY() TObjectPtr<UPointLightComponent> MagicLight;
	UPROPERTY() TObjectPtr<class URectLightComponent> Portrait;
	UPROPERTY() TObjectPtr<class URectLightComponent> Rim;
	UPROPERTY() TObjectPtr<class URectLightComponent> Soft;
	float SceneBias = 0.f, SceneLift = 0.f;
	float LensAngle = 62.f;

	TUniquePtr<Arena::FBrain> Brain;
	double Accumulator = 0;
	float StageTime = 0.f;
	/** Tanıtım çekiminin geçen süresi. */
	double IntroClock = 0;
	float Shake = 0.f;
	float Punch = 0.f;
	float FocusDistance = 400.f;
	bool bSnapCamera = true;
	FVector CameraPlace = FVector::ZeroVector;
	FVector CameraLook = FVector::ZeroVector;
	double Walked[2] = { 0, 0 };
	FVector LastStep[2] = { FVector::ZeroVector, FVector::ZeroVector };
	/** Bitirici sahnenin zamanı; sahne bitince görüntü son hâlinde kalır. */
	float SceneTime = 0.f;
	bool bScene = false;
	float CrowdRest = 0.f; // seyirci her savuşturmada bağırmasın
	/** Anlatıcı sözü bitmeden yenisine başlamaz. bCut: önemli an, sürmekte olan sözünü keser. Wait saniye sonra söyler. */
	void Call(const TCHAR* What, float Rest, bool bCut = false, float Wait = 0.f);
	void CallState(float DeltaSeconds);
	void CallHit(int32 Hurt, double Damage);
	/** Darbe yiyenin hâli: kan, savrulma, acı sesi, yarıdan az canda yaralı yüz. */
	void Suffer(int32 Who, double Damage);
	bool bWounded[2] = { false, false };
	float PainRest[2] = { 0.f, 0.f };
	const TCHAR* CallNext = nullptr;
	float CallRest = 0.f, CallWait = 0.f;
	bool bFirstBlood = false, bToldLow[2] = { false, false }, bToldReady[2] = { false, false };
	int32 Chain[2] = { 0, 0 }; // dövüşçünün karşılık veremeden yediği vuruşlar
	float ChainRest = 0.f;
	/** Hareketin ileri bir anına kurulmuş ses. Dövüşçü yarıda vurulursa düşer; vuruş donmasında saati de durur. */
	struct FLater { int32 Who; double Wait; FName Key; float Volume; };
	TArray<FLater> Later;
	int32 Cut = 0, CutSpare = 0;
	int32 Gallop = -1; // atın çalınmış son adımı
	int32 LashBeat[2] = { -1, -1 }; // her dövüşçünün kırbaç ucunun kaldırdığı son toz
	/** Dövüşçünün kendi hücum atı: yok, arkadan geliyor, koşuyor, şaha kalktı. Gait dörtnalın, Rear şaha kalkışın saati; Side çizgiden sola açıklık, m. */
	enum class ERide : uint8 { Away, Come, Run, Rear };
	struct FMount { ERide Phase = ERide::Away; double Gait = 0, Rear = 0, Side = 0; FVector Spot = FVector::ZeroVector, Way = FVector(1, 0, 0); };
	FMount Mounts[2];
	FVector PupWay = FVector(1, 0, 0); // uçan yavru kazanın yönü
	bool bLake = false; // Hoca'nın bitiricisinde meydan göle döndü
	Arena::EMove Pressed = Arena::EMove::None, PressedFoe = Arena::EMove::None;
	double SideYaw = 0;
	FVector Kick = FVector::ZeroVector; // darbenin kamerayı ittiği yer

	/** Yalnız denemelerde: sıradaki zorunlu hamleler, kendiliğinden oynamayan rakip. */
	Arena::EMove Forced[2] = { Arena::EMove::None, Arena::EMove::None };
	bool bPuppet = false;
	bool bDriven[2] = { false, false };            // denemede elle yürütülen
	double Drive[2][2] = {};                        // sağa, rakibe doğru
	int32 Watched = -1;
	double Watch[4] = { 0, 300, 110, 95 };

	/** Görüşün rakibe bakan çizgiden sapması, derece: sağa ve yukarı. İkisi de 0 iken kamera rakibi kendiliğinden izler. */
	double LookTurn = 0, LookRise = 0;
	double LineYaw = 0;      // rakibe bakan çizginin yönü
	bool bLookBack = false;  // vurunca ya da blokta görüş rakibe döner
	double LookRest = 0;     // farenin durduğu süre
	double Nudge[2] = { 0, 0 }; // denemede oynatılan fare

	bool bCursor = false;
	float MouseX = -1.f, MouseY = -1.f;
	int32 Hovered = -1; // farenin üstünde durduğu menü parçası
	/** Görülen karakterlerin görselleri bellekte kalır: menüde gezerken yeniden yüklenmez. */
	UPROPERTY() TArray<TObjectPtr<UObject>> Kept;

	void ReadDevice(APlayerController* PC);
	void ReadMenu(APlayerController* PC);
	void Choose(EArenaRow Kind, int32 Value);
	void Open(EArenaPage Next);
	void Pause(bool bOn);
	void GoHome();
	void Travel(int32 Next);
	void Pick(int32& Slot, int32& Other, int32 Next);
	/** Menüdeki kahraman kendine özgü hareketini yapar ("Select" montajı). */
	void Greet(bool bLoud);
	float GreetIn = 0.f;
	void ReadPresses(APlayerController* PC);
	void ReadDuo(APlayerController* PC);
	Arena::FInput DuoInput(APlayerController* PC, int32 Who) const;
	void TakeSeats();
	void Buzz(int32 Who, float Power, float Seconds);
	void ReadLook(APlayerController* PC, float DeltaSeconds);
	double BodyYaw(int32 Index) const;
	Arena::FInput HeldInput(APlayerController* PC) const;
	void SpawnFighters();
	void Grade();
	void StartMatch();
	void StartRound();
	void Simulate(APlayerController* PC, float DeltaSeconds);
	void HandleEvents();
	void SyncMounts();
	void SyncEffects();
	void SyncSteps();
	void Cue(int32 Who, FName Key, const FVector& Where, float Volume = 1.f);
	/** Değnek ile baston tahta, ötekilerin silahı çelik ses verir. */
	bool Wooden(int32 Who) const;
	FName Armed(int32 Who, const TCHAR* Key) const;
	void After(int32 Who, FName Key, double Wait, float Volume = 1.f);
	void Forget(int32 Who);
	void PlayLater();
	void SkillSounds(int32 Who, const Arena::FMoveDef& Real, int32 Whose, Arena::EMove Slot, bool bSpecial, const FVector& Chest);
	/** Dövüşçünün gerçekte yaptığı beceri: Keloğlan taklit ederken rakibininkidir. Whose becerinin sahibi, Slot onun tuşu. */
	const Arena::FMoveDef& Running(int32 Who, Arena::EMove Asked, int32& Whose, Arena::EMove& Slot) const;
	UStaticMesh* Pup() const;
	void EndMatch();
	/** Dövüşçünün tanıtım çekiminin süresi. */
	float IntroTime(int32 Index) const;
	void StartFinisher();
	void PlayFinisher(float DeltaSeconds);
	/** Bitiricide gösterilecek hâl: kural durumu değişmez, yalnızca görüntü. */
	Arena::FFighter Shown(int32 Index, double& Height) const;
	void ShowPiece(TSet<int32>& Live, int32 Id, UStaticMesh* Shape, const FLinearColor& Color, const FVector& Where, const FRotator& Turn, const FVector& Size);
	void Cycle(int32& Slot, int32& Other, int32 Direction);
	void MoveCamera(float DeltaSeconds);
};
