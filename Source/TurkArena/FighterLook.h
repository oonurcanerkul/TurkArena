#pragma once
#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Templates/SubclassOf.h"
#include "FighterLook.generated.h"

class AActor;
class UAnimInstance;
class UAnimMontage;
class UAnimSequence;
class UNiagaraSystem;
class USkeletalMesh;
class USoundBase;
class UStaticMesh;

/** Tekrar eden hareket: bekleme, blok, yürüyüş ya da koşu. */
USTRUCT(BlueprintType)
struct FArenaLoop
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Animasyon")
	TObjectPtr<UAnimSequence> Clip;

	/** Kaydın doğal hızı, cm/sn. Yürümeyen döngüde 0. */
	UPROPERTY(EditAnywhere, Category = "Animasyon")
	float Speed = 0.f;

	/** Kayıttaki çift adım sayısı. Karışan yürüyüşler bununla aynı adımda kalır. */
	UPROPERTY(EditAnywhere, Category = "Animasyon")
	int32 Cycles = 1;
};

/** Yüz ifadesi: MetaHuman yüz eğrileri ve değerleri (CTRL_expressions_mouthCornerPullL gibi, 0-1). */
USTRUCT(BlueprintType)
struct FArenaMood
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Yuz")
	TMap<FName, float> Curves;

	/** İfadeye geçiş hızı. */
	UPROPERTY(EditAnywhere, Category = "Yuz")
	float Speed = 9.f;

	/** Bakışın kendiliğinden kayması. */
	UPROPERTY(EditAnywhere, Category = "Yuz")
	float Wander = 0.12f;
};

/** Dövüşçünün kendi tanıtım çekimi. Yerler dövüşçüye göredir: ileri, sağa, yukarı (cm). */
USTRUCT(BlueprintType)
struct FArenaShot
{
	GENERATED_BODY()

	/** 0 ise ayaktan yüze yükselen ortak çekim kullanılır. */
	UPROPERTY(EditAnywhere, Category = "Giris")
	float Seconds = 0.f;

	/** İsim şeridi bu saniyede aşağıdan gelir. 0 ise baştan durur. */
	UPROPERTY(EditAnywhere, Category = "Giris")
	float Title = 0.f;

	/** Kamera ilk yerinde bu kadar bekler, sonra yaklaşır. */
	UPROPERTY(EditAnywhere, Category = "Giris")
	float Hold = 0.f;

	UPROPERTY(EditAnywhere, Category = "Giris")
	FVector From = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category = "Giris")
	FVector To = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category = "Giris")
	FVector LookFrom = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category = "Giris")
	FVector LookTo = FVector::ZeroVector;

	/** Koyu giysili dövüşçüyü menüde ve sahnelerde okutan yumuşak ön ışık, kandela. */
	UPROPERTY(EditAnywhere, Category = "Giris")
	float Fill = 0.f;

	/** Bu dövüşçünün sahnelerinde bütün görüntünün aydınlanması, ışık basamağı. */
	UPROPERTY(EditAnywhere, Category = "Giris")
	float Lift = 0.f;
};

/** Bir hareket boyunca yanında olan yoldaş: tanıtımda Hoca'nın eşeği, hücumda Battal'ın atı. */
USTRUCT(BlueprintType)
struct FArenaMate
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, Category = "Yoldas")
	TSubclassOf<AActor> Actor;

	UPROPERTY(EditAnywhere, Category = "Yoldas")
	TObjectPtr<UAnimSequence> Clip;

	/** Yalnız hücum atı: durunca bir kez oynayan klip (şaha kalkış). Boşsa at çarptığı anda tozla kaybolur. */
	UPROPERTY(EditAnywhere, Category = "Yoldas")
	TObjectPtr<UAnimSequence> End;

	/** Biniliyorsa sırtının yarıçapı (cm) ve sırt ekseninin kalça kemiğinden ne kadar aşağıda olduğu: etek onun üstünden sarkar. */
	UPROPERTY(EditAnywhere, Category = "Yoldas")
	float Saddle = 0.f;

	UPROPERTY(EditAnywhere, Category = "Yoldas")
	float Drop = 0.f;

	/** Biniciyken giyilen kostüm: kumaşı bu hayvanın üstüne serilmiş, gövdenin kemiklerine bağlıdır. Boşsa etek zincirleri sarkıtır. */
	UPROPERTY(EditAnywhere, Category = "Yoldas")
	TObjectPtr<USkeletalMesh> Wear;

	/** Ayağının yere bastığı anlar, saniye. Hücum atında dörtnal döngüsünün içindedir; ilki döngünün sesini de çalar. */
	UPROPERTY(EditAnywhere, Category = "Yoldas")
	TArray<float> Steps;
};

/** Bir dövüşçünün bütün görseli. /Game/Arena/Fighters/DA_Keloglan, DA_Hoca gibi bir adla oluşturulursa oyun kendiliğinden kullanır. */
UCLASS(BlueprintType)
class TURKARENA_API UFighterLook : public UDataAsset
{
	GENERATED_BODY()

public:
	/** MetaHuman Blueprint'i. Doluysa Mesh yerine bu kullanılır. */
	UPROPERTY(EditAnywhere, Category = "Model")
	TSubclassOf<AActor> VisualClass;

	UPROPERTY(EditAnywhere, Category = "Model")
	TObjectPtr<USkeletalMesh> Mesh;

	/** ArenaAnimInstance'tan türeyen Animation Blueprint. Boşsa aşağıdaki Loops doğrudan çalışır. */
	UPROPERTY(EditAnywhere, Category = "Model")
	TSubclassOf<UAnimInstance> AnimClass;

	/** Unreal iskeletleri +Y'ye bakar, bu yüzden -90 derece çevrilir. */
	UPROPERTY(EditAnywhere, Category = "Model")
	float MeshYaw = -90.f;

	UPROPERTY(EditAnywhere, Category = "Model")
	TObjectPtr<UStaticMesh> Weapon;

	UPROPERTY(EditAnywhere, Category = "Model")
	FName WeaponSocket = TEXT("hand_r");

	UPROPERTY(EditAnywhere, Category = "Model")
	FTransform WeaponOffset;

	/** Dıştaki eteğin ağırlığı: 0 kumaş cübbe, 1 demir pullu zırh. */
	UPROPERTY(EditAnywhere, Category = "Model", meta = (ClampMin = "0", ClampMax = "1"))
	float RobeArmour = 0.f;

	/** Şalvarın alışılmıştan kalınlığı, cm: bol ağlı şalvar açık duruşta eteğin önünden çıkmasın. */
	UPROPERTY(EditAnywhere, Category = "Model")
	float RobePants = 0.f;

	/** Kumaşın altında kalan yüz modeli kemikleri: onlara bağlı ten kemiğe çekilir, kol oynayınca kumaştan çıkmaz. */
	UPROPERTY(EditAnywhere, Category = "Model")
	TArray<FName> CoveredBones;

	/** Diğer eldeki eşya: kalkan, kırbaç. */
	UPROPERTY(EditAnywhere, Category = "Model")
	TObjectPtr<UStaticMesh> Offhand;

	/** Kırbacın ipi: X boyunca uzanan, 1 cm yarıçaplı örgü. Boşsa kırbaç açılmaz. */
	UPROPERTY(EditAnywhere, Category = "Kırbaç")
	TObjectPtr<UStaticMesh> Lash;

	/** İpin saptan çıktığı yer ve yön, sapın kendi eksenlerinde. */
	UPROPERTY(EditAnywhere, Category = "Kırbaç")
	FVector LashFrom = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, Category = "Kırbaç")
	FVector LashWay = FVector::ForwardVector;

	UPROPERTY(EditAnywhere, Category = "Kırbaç")
	float LashLength = 320.f;

	/** İpin açıldığı hareketler ve her birinde şakladığı an, hareketin kendi saniyesiyle. */
	UPROPERTY(EditAnywhere, Category = "Kırbaç")
	TMap<FName, float> LashCracks;

	UPROPERTY(EditAnywhere, Category = "Model")
	FName OffhandSocket = TEXT("hand_l");

	UPROPERTY(EditAnywhere, Category = "Model")
	FTransform OffhandOffset;

	/** Başlık. MetaHuman'ın kendi başlığı varsa boş bırak ve bHideHat'i işaretle. */
	UPROPERTY(EditAnywhere, Category = "Model")
	bool bHideHat = false;

	/** Başlık modeli: kavuk, börk. Boşsa hazır eşyalardaki <Ad>Hat kullanılır. */
	UPROPERTY(EditAnywhere, Category = "Model")
	TObjectPtr<UStaticMesh> Hat;

	UPROPERTY(EditAnywhere, Category = "Model")
	FName HatSocket = TEXT("head");

	UPROPERTY(EditAnywhere, Category = "Model")
	FTransform HatOffset;

	/** Anahtarlar: Light1..Light4, Heavy, S1, S2, Special, Dodge, Hit, Stun, Ko, Win, Intro, Finisher; karşılık veren beceride Counter */
	UPROPERTY(EditAnywhere, Category = "Animasyon")
	TMap<FName, TObjectPtr<UAnimMontage>> Moves;

	/** Anahtarlar: Idle, Block, WalkF, WalkB, WalkL, WalkR, RunF, RunB, RunL, RunR */
	UPROPERTY(EditAnywhere, Category = "Animasyon")
	TMap<FName, FArenaLoop> Loops;

	/** Bir hareket boyunca diğer elde görünen eşya: Win için elma, S1 için sapan. Anahtarlar Moves ile aynıdır. */
	UPROPERTY(EditAnywhere, Category = "Animasyon")
	TMap<FName, TObjectPtr<UStaticMesh>> MoveProps;

	/** Bir hareket boyunca ayakların dibinde duran eşya: Win için baş aşağı kazan. Uzun etek onun dışından düşer. */
	UPROPERTY(EditAnywhere, Category = "Animasyon")
	TMap<FName, TObjectPtr<UStaticMesh>> FloorProps;

	/** Hareketle birlikte rakibe fırlayan eşya: Counter için kazanın doğurduğu küçük kazan. */
	UPROPERTY(EditAnywhere, Category = "Animasyon")
	TMap<FName, TObjectPtr<UStaticMesh>> Thrown;

	/** Hareket bitince elden atılan eşyanın hızı (ileri, sağa, yukarı; cm/sn): Hoca kazanı omzunun üstünden arkaya savurur.
	 *  Hareket yarıda kesilirse eşya olduğu yere düşer. Burada yazmayan eşya sessizce kaybolur. */
	UPROPERTY(EditAnywhere, Category = "Animasyon")
	TMap<FName, FVector> Tossed;

	/** Bir hareket boyunca yanında olan yoldaş: Intro için eşek. Charge ayrıdır: at hücumunun atı, dövüşçüye bağlanmaz. */
	UPROPERTY(EditAnywhere, Category = "Animasyon")
	TMap<FName, FArenaMate> Mates;

	/** Kendi tanıtım çekimi. */
	UPROPERTY(EditAnywhere, Category = "Animasyon")
	FArenaShot IntroShot;

	/** Anahtarlar: Idle, Strike, Skill, Block, Dodge, Hit, Stun, Ko, Win ve Moves'taki adlar. Doluysa MetaHuman yüzünü oyun oynatır. */
	UPROPERTY(EditAnywhere, Category = "Yuz")
	TMap<FName, FArenaMood> Moods;

	/** Anahtarlar: Light, Heavy, Skill, Hit, Block, Parry; dalga çıkarken S2Pulse ve SpecialPulse, yerdeki eşya yerine oturunca Floor, tanıtım başlarken Intro */
	UPROPERTY(EditAnywhere, Category = "Efekt")
	TMap<FName, TObjectPtr<USoundBase>> Sounds;

	/** Anahtarlar: Skill, Hit, Block, Parry */
	UPROPERTY(EditAnywhere, Category = "Efekt")
	TMap<FName, TObjectPtr<UNiagaraSystem>> Effects;
};
