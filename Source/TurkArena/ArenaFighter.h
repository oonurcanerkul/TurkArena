#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Combat/ArenaCombat.h"
#include "ArenaFighter.generated.h"

class AArenaFx;
class UAnimMontage;
class UArenaFaceInstance;
class UArenaRobeInstance;
class UArenaWhip;
class UFighterLook;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

/** Dövüş çekirdeğindeki bir dövüşçünün sahnedeki karşılığı. Kural içermez, yalnızca gösterir. */
UCLASS()
class TURKARENA_API AArenaFighter : public AActor
{
	GENERATED_BODY()

public:
	AArenaFighter();

	void Setup(const Arena::FFighterDef& InDef);
	/** Swept: atın omzunda taşınıyorsa gidiş yönü, değilse sıfır. Yalnız görüntüyü yatırır, kuralı değiştirmez. */
	void Sync(const Arena::FFighter& State, float DeltaSeconds, bool bFrozen, double Height = 0, const FVector& Swept = FVector::ZeroVector);
	/** Strike verilirse kaydın Contact payındaki an (0-1) hareketin Strike saniyesine denk gelir; kalanı Duration sonuna yayılır. */
	void PlayMove(FName Key, double Duration, bool bLoop = false, double Strike = 0, double Contact = 0, float From = 0.f);
	/** Görünüm dosyasında bu ses varsa çalar ve doğru döner. */
	bool PlayCue(FName Key, const FVector& Where);
	/** Hareketle birlikte rakibe fırlayan eşya; yoksa boş. */
	UStaticMesh* Thrown(FName Key) const;

	/** Kendi tanıtım çekiminin süresi; yoksa 0. */
	float IntroSeconds() const;
	UFighterLook* GetLook() const { return Look; }
	/** İsim şeridinin geldiği an; baştan duruyorsa 0. */
	float IntroTitle() const;
	/** Tanıtım çekiminde kameranın yeri ve baktığı nokta. */
	void IntroView(double Time, FVector& Place, FVector& Target) const;
	/** Yoldaşın Before ile Now arasında yere basıp basmadığı. */
	bool IntroStep(double Before, double Now) const;
	/** Başın yerden yüksekliği, cm: zafer çekimi oturanı da ayaktakini de kadrajlar. */
	double HeadHeight() const;
	/** Kamera başka yere geçti: yoldaş gider, dövüşçü duruşuna döner. */
	void EndIntro();

	/** Kendi hücum atı ("Charge" yoldaşı) var mı; yoksa sahne eski, tek parça atı çizer. */
	bool HasMount() const { return MountBody != nullptr; }
	/** Atı dünyadaki yerine koyar, dörtnalı Gait saniyesine getirir. Rearing şaha kalkalı geçen süre, koşarken eksi. */
	void Ride(const FVector& Where, double Yaw, double Gait, double Rearing = -1.0);
	/** At gider: zeminin altında gizli bekler, klibi hesaplanmaz. */
	void Unmount();
	/** Dörtnalda Before ile Now arasında yere değen toynağın sırası; yoksa -1. */
	int32 MountStep(double Before, double Now) const;
	/** Şaha kalkışın süresi; klibi yoksa 0. */
	double MountEnd() const;

	/** Elden atılan eşyaları uçuran sahne. Boşsa eşya sessizce kaybolur. */
	UPROPERTY() TObjectPtr<AArenaFx> Fx;

	/** Rakibin uzaklığı (cm); Sync'ten önce verilir. */
	double FoeGap = 1.0e6;
	/** Silahın Foe'ya değdiği yer ve gidiş yönü. Silah uzaktaysa (ok, taş, at) yanlış döner; Where rakibin göğsü, Way ona doğrudur. */
	/** Vuruşta silahın bu karede taradığı yer; savrulmuyorsa 0, yoksa karenin süresi. */
	float Swung(FVector (&Was)[2], FVector (&Now)[2]) const;
	bool Contact(const AArenaFighter& Foe, FVector& Where, FVector& Way) const;
	/** Darbe yer: üst gövde Way yönünde savrulup toparlanır, vuruş donarken titrer. Power 0-1. */
	void Flinch(const FVector& Way, float Power);
	/** Darbenin yerinde giysiye bulaşan kan. */
	void Bleed(const FVector& Where, const FVector& Into, const FVector& Way, int32 Who, float Size);
	/** Yüzü yaralı yüzle değişir; yaralı yüzü yoksa bir şey yapmaz. */
	void Wound();

	/** Kırbacın ucunu atışın yerine uzatır. Kırbacı yoksa false. */
	bool Lash(const FVector& Target);

	static FVector ToWorld(double X, double Z, double Height = 0) { return FVector(X * 100.0, Z * 100.0, Height * 100.0); }

protected:
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

private:
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Skeletal;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Weapon;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Offhand;
	/** Kavuk, miğfer, börk. */
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Hat;
	/** Ayakların dibine konan eşya: Hoca'nın oturduğu kazan. */
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Ground;
	/** Yeniçeri: ateş ederken yatağanın yerini tüfek alır. */
	UPROPERTY() TObjectPtr<UStaticMesh> Blade;
	UPROPERTY() TObjectPtr<UStaticMesh> Musket;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Dummy;
	UPROPERTY() TObjectPtr<USceneComponent> DummyRoot;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> DummyMaterial;
	UPROPERTY() TObjectPtr<UFighterLook> Look;
	UPROPERTY() TObjectPtr<AActor> Visual;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Body;
	/** Elinde hareket eşyası yokken diğer elde duran: kalkan, kırbaç ya da boş. */
	UPROPERTY() TObjectPtr<UStaticMesh> OffhandRest;
	UPROPERTY() TObjectPtr<UArenaWhip> Whip;
	UPROPERTY() TObjectPtr<UArenaFaceInstance> Face;
	/** Uzun etekli kostüm. */
	UPROPERTY() TObjectPtr<UArenaRobeInstance> Robe;
	/** Hayvanın üstündeyken Robe'un yerine görünen, oturur biçilmiş kostüm. */
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> Seated;
	/** Durum değişene kadar süren montaj: sersemleme, düşüş, zafer. */
	UPROPERTY() TObjectPtr<UAnimMontage> Lasting;
	UPROPERTY() TObjectPtr<UStaticMesh> Sphere;
	UPROPERTY() TObjectPtr<UStaticMesh> Cylinder;
	UPROPERTY() TObjectPtr<UMaterialInterface> BaseMaterial;

	FLinearColor Tint = FLinearColor::White;
	/** Vuruş anına kadar bir hızda, sonra PaceRate hızında oynayan kayıt. */
	UPROPERTY() TObjectPtr<UAnimMontage> Paced;
	double PaceLeft = 0;
	float PaceRate = 1.f;
	FVector LastPlace = FVector::ZeroVector;
	float LastYaw = 0.f;
	FVector SweptWay = FVector::ZeroVector;
	/** Vuruşta öne atılma: silahın erişimi (cm), değmesine ve toparlanmaya kalan süre, hazırlık süresi, şimdiki kayma (cm). */
	double LungeReach = 0, LungeIn = 0, LungeLeft = 0, LungeTime = 1, LungeBy = 0;
	int32 Readied = 0;
	/** Silah ucunun yeri ve gidiş yönü; darbeyle savrulan üst gövde (derece) ve hızı; donarken titreme (cm). */
	FVector SwingWas[2], SwingNow[2];
	float SwingStep = 0.f;
	FVector TipPlace = FVector::ZeroVector, TipWay = FVector::ZeroVector, Sway = FVector::ZeroVector, SwaySpeed = FVector::ZeroVector, Shiver = FVector::ZeroVector;
	UPROPERTY() TObjectPtr<UMaterialInterface> Scar;
	float SweptShare = 0.f;
	Arena::EState LastState = Arena::EState::Idle;
	/** Yerdeki eşyanın geleli geçen süresi ve ortası (dövüşçüye göre). */
	float GroundAge = 0.f;
	FVector GroundPlace = FVector::ZeroVector;
	/** Elindeki hareket eşyası en az bu kadar daha görünür. */
	float PropLeft = 0.f;
	bool bPropHeld = false;
	bool bLashed = false;                             // ip elde: toplanınca sarılı kırbaç ele döner
	FName HeldKey;
	/** Yoldaşlar baştan hazırdır, yalnız kendi hareketinde görünür. */
	UPROPERTY() TMap<FName, TObjectPtr<AActor>> Mates;
	/** Hücum atı Mates içinde durmaz: hareketler ona karışmaz. */
	UPROPERTY() TObjectPtr<AActor> Mount;
	UPROPERTY() TObjectPtr<USkeletalMeshComponent> MountBody;
	/** At bu kadar daha zeminin altında görünür kalır, malzemesi ve dokusu hazırlanır; sonra gizlenir. */
	float MountWarm = 0.f;

	bool Edge(FVector& Near, FVector& Far) const;
	void Lunge(float DeltaSeconds, bool bFrozen);
	void Recoil(float DeltaSeconds);
	void PutDown(UStaticMesh* Thing);
	void SlideGround(float DeltaSeconds);
	void Bring(FName Key);
	void DropProps();
	void LetGo(bool bThrown);

	void BuildDummy();
	void HoldDummy(double Reach, double Swing, float DeltaSeconds);
	void PoseDummy(const Arena::FFighter& State, float DeltaSeconds);
};
