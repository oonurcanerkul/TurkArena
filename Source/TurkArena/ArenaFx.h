#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ArenaSet.h"
#include "ArenaFx.generated.h"

class UAudioComponent;
class UDecalComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class USkeletalMeshComponent;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

/** Sesler, uçuşan parçalar ve arenaların darbeye tepkisi. Dövüş kurallarını etkilemez. */
UCLASS()
class TURKARENA_API AArenaFx : public AActor
{
	GENERATED_BODY()

public:
	AArenaFx();
	virtual void Tick(float DeltaSeconds) override;
	virtual void BeginPlay() override;

	/** Arena değişince ortam sesini değiştirir, uçuşan parçaları temizler. */
	void Enter(EArenaPlace Which);
	void Clear();
	/** Aynı sesin çeşitleri (Parry, Parry2, Parry3 ...) sırayla değil gelişigüzel çalınır, aynısı art arda gelmez.
	    bExact: perde oynatılmaz; sahneye saniyesi saniyesine oturan sesler için. */
	void Sound(FName Key, const FVector& Where, float Volume = 1.f, bool bExact = false);
	UAudioComponent* Emit(USoundBase* Sound, const FVector& Where, float Volume = 1.f, float Pitch = 1.f);
	/** Anlatıcı: What durumunun sözlerinden birini söyler, süren sözünü keser. Kaydı yoksa yanlış döner. */
	bool Shout(const TCHAR* What);
	/** Tek başına çalınan ses: anlatıcının sözü ya da seçilen kahramanın selamı. Öncekini söndürür. */
	void Solo(USoundBase* Sound, const FVector& Where);
	/** Sahne değişti: çalan sesler hızla söner, eski sahnenin sesi yenisine taşmaz. */
	void Hush();
	/** Dövüş boyunca alttaki kalabalık uğultusu; Power 0 kapatır. */
	void Murmur(float Power);
	/** Menü müziği: yumuşak girer, dövüşe geçince söner, kahraman konuşurken kısılır. Power 0 kapatır. */
	void Song(float Power);
	/** Duraklatmada çalan sesler de bekler. */
	void Hold(bool bOn);
	void Step(const FVector& Where);
	/** Sert darbe: Strength 1 ağır vuruş, 2 duvara çarpma ya da yere serilme. */
	void Impact(const FVector& Where, float Strength);

	/** İri taneli kırıntı: elma parçası, taş kırığı. */
	void Dust(const FVector& Where, const FLinearColor& Color, int32 Count, float Speed);
	/** Yumuşak toz ya da duman bulutu: kabarır, dağılır. Size ilk eni, cm. */
	void Puff(const FVector& Where, const FLinearColor& Color, int32 Count, float Speed, float Size);
	/** Hava dalgası: tozu halka hâlinde Reach kadar dışa savurur. */
	void Gust(const FVector& Where, float Reach);
	/** Su damlaları ve serpinti. */
	void Splash(const FVector& Where, int32 Count, float Speed);
	/** Kan: Where darbenin yeri, Way silahın gidiş yönü, Power 0-1. Tahta silahta birkaç damla. Miktarı Ayarlar'daki Kan satırından gelir. */
	/** Silahın iki kare arasında taradığı yüzey: Was ve Now ağzın iki ucudur (kabza, uç), Step aradaki süre. */
	void Slash(const FVector (&Was)[2], const FVector (&Now)[2], float Power, float Step);
	void Blood(const FVector& Where, const FVector& Way, float Power, bool bBlunt);
	/** Vurulanın giysisine bulaşan kan; Bone ile birlikte gider. Into vuranın baktığı yön, Who 0 ya da 1, Size lekenin yarı eni (cm). */
	void Smear(USkeletalMeshComponent* Body, FName Bone, int32 Who, const FVector& Where, const FVector& Into, const FVector& Way, float Size);
	/** Çelik çeliğe değince kıvılcım, tahtaya değince kıymık. */
	void Sparks(const FVector& Where, const FVector& Way, int32 Count, bool bWood);
	/** Yerdeki ve giysilerdeki bütün kanı siler. */
	void Mop();	/** Ok Flight saniye sonra Where'e saplanır, Rest saniye saplı kalır. Modelin ucu sıfırda, sapı +Z yönündedir. */
	void Pierce(UStaticMesh* Shape, const FVector& Where, const FRotator& Turn, float Flight, float Rest, const FVector& Size = FVector(1, 1, 1));
	/** Shape From'dan To'ya Flight saniyede uçar, çarpar, geri seker ve yere düşer. */
	void Hurl(UStaticMesh* Shape, const FVector& From, const FVector& To, float Flight, FName Clang);
	/** Elde duran eşya elden çıkar, döne döne düşer, yere değince Clang sesi verir. */
	void Toss(const UStaticMeshComponent* Held, const FVector& Velocity, FName Clang);
	/** Yerde ilerleyen su dalgası. Her karede yeni yarıçapıyla çağrılır; çağrı kesilince su taşların arasına çekilir. Malzemesi yoksa yanlış döner. */
	bool Wave(int32 Id, const FVector& Where, double Front, double Reach);
	/** Su Where'den yayılır, taşların arasından yükselir; meydan Clear'a kadar göl kalır. Bank kıyıda bir nokta, Toward karadan göle doğru: geride kalan yer kuru durur. */
	bool Pond(const FVector& Where, double Reach, const FVector& Bank, const FVector& Toward);
	bool HasCloud() const { return Cloud != nullptr; }
	/** Gölde halka halka dalga. */
	void Stir(const FVector& Where, float Power);
	void Rubble(const FVector& Where, int32 Count, float Speed);
	/** Yerden yükselen sur; Hold saniye sonra Toward'ın tersine, öndekinin üstüne yıkılır. */
	void Wall(const FVector& Foot, const FVector& Toward, float Hold);
	void Ripple(const FVector& Where, float Reach, float Life);
	void Throw(FName Model, const FVector& From, const FVector& Velocity, float Size, float Life, float Gravity);

	UPROPERTY() TObjectPtr<AArenaSet> Set;

private:
	struct FBit
	{
		int32 Slot = 0;
		FVector Place = FVector::ZeroVector, Velocity = FVector::ZeroVector, Size = FVector(1, 1, 1);
		FRotator Turn = FRotator::ZeroRotator, Spin = FRotator::ZeroRotator;
		float Age = 0.f, Life = 1.f, Gravity = 0.f, Grow = 1.f, Drag = 0.f;
		/** Wait dolana kadar yerinde durur, ilk anlarda Sink kadar aşağıdan yükselir. */
		float Wait = 0.f;
		double Sink = 0.0, Floor = 3.0;
		bool bRest = false;
		/** Kameraya dönük bulut: Shade en koyu hâlinin örtücülüğü, Swell ömrü boyunca kaç kat kabardığı. */
		float Shade = 0.f, Swell = 1.f;
		/** Flight saniyesinde çarpar, After hızıyla seker. */
		float Flight = 0.f;
		FVector After = FVector::ZeroVector;
		/** Sekmez, After noktasında saplı kalır. */
		bool bStick = false;
		FName Clang;
		/** Modelin kendi ekseninde dönme noktası. */
		FVector Pivot = FVector::ZeroVector;
		/** Gidişi boyunca uzar: damla ve kıvılcım. bWet yere değince kaybolur, bStain ardında leke bırakır. */
		float Trail = 0.f;
		bool bWet = false, bStain = false;
		/** Kameraya dönük kan sıçraması; yönü ve yaşı parça verisindedir (Tools/blood.py). */
		bool bSplat = false; // savurma izi de bu yoldan çizilir
	};

	/** Yerdeki ya da giysideki kan lekesi; Life 0 ise boştur. */
	struct FStain { float Age = 0.f, Life = 0.f; };

	/** Su yüzeyi: tek bir yuvarlak ağ, yüksekliğini malzemesi hesaplar. */
	struct FSheet
	{
		int32 Id = 0;
		bool bLive = false, bPond = false;
		FVector Centre = FVector::ZeroVector;
		double Front = 0.0, Reach = 0.0;
		float Age = 0.f, Idle = 0.f;
		FVector Bank = FVector(1, 0, 0);                     // göle doğru yön; Z kıyı çizgisinin ortadan uzaklığı
		static constexpr int32 Most = 4;
		FVector Rings[Most] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector }; // yeri; Z gücü
		float Since[Most] = { 9.f, 9.f, 9.f, 9.f };          // başladığından beri geçen süre
		int32 Next = 0;
	};

	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Pool;
	UPROPERTY() TMap<FName, TObjectPtr<USoundBase>> Sounds;
	UPROPERTY() TObjectPtr<UAudioComponent> Caller; // anlatıcının süren sözü
	TMap<FName, FName> LastLine; // her durumda en son söylenen söz
	TMap<FName, int32> Kinds; // sesin son çalınan çeşidi
	UPROPERTY() TObjectPtr<UAudioComponent> People;
	UPROPERTY() TObjectPtr<UAudioComponent> Cheer; // son tezahürat: anlatıcı konuşurken kısılır
	bool bTalking = false;
	float Crowded = 0.f, Sung = 0.f;
	UPROPERTY() TObjectPtr<UAudioComponent> Music;
	UPROPERTY() TArray<TObjectPtr<UAudioComponent>> Voices;
	UPROPERTY() TMap<FName, TObjectPtr<UStaticMesh>> Models;
	UPROPERTY() TObjectPtr<UAudioComponent> Ambience;
	UPROPERTY() TObjectPtr<UStaticMesh> Sphere;
	UPROPERTY() TObjectPtr<UStaticMesh> Cube;
	UPROPERTY() TObjectPtr<UMaterialInterface> BaseMaterial;
	UPROPERTY() TObjectPtr<UStaticMesh> Card;
	UPROPERTY() TObjectPtr<UMaterialInterface> Cloud;
	UPROPERTY() TObjectPtr<UMaterialInterface> Drop;
	UPROPERTY() TObjectPtr<UMaterialInterface> Gore;
	UPROPERTY() TObjectPtr<UMaterialInterface> Spark;
	UPROPERTY() TObjectPtr<UMaterialInterface> Splat;
	UPROPERTY() TObjectPtr<UMaterialInterface> Trace;
	UPROPERTY() TArray<TObjectPtr<UDecalComponent>> Marks;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Inks;
	TArray<FStain> Stains;
	int32 NextStain = 0, NextSmear[2] = { 0, 0 };
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Sheets;	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Paints;
	TArray<FSheet> Waters;
	TArray<FBit> Bits;
	TArray<int32> Free;
	EArenaPlace Place = EArenaPlace::Galata;
	float GullRest = 0.f;

	/** Renk verilmezse modelin kendi malzemesi kullanılır; Skin verilirse o takılır, renk ona parça verisi olarak gider. */
	void Add(const FBit& Bit, UStaticMesh* Shape, const FLinearColor* Color, UMaterialInterface* Skin = nullptr);
	void Prepare();
	void Stain(const FVector& Where, const FVector& Way, float Size);
	UDecalComponent* Stamp(int32 Index, int32 Cell, float Life);
	void Wipe(int32 Index);
	int32 Take(int32 Id, const FVector& Where, double Reach);
	void Flow(int32 Index, float Delta);
	UStaticMesh* Model(FName Name);
};
