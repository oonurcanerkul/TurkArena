#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "ArenaAnimInstance.generated.h"

class UAnimSequence;
class UArenaAnimInstance;
class UFighterLook;
class UStaticMeshComponent;

/** Bekleme, yürüyüş, koşu ve blok döngülerini hıza göre karıştırır, üstüne oynayan montajı bindirir. */
USTRUCT(BlueprintInternalUseOnly)
struct FArenaPoseNode : public FAnimNode_Base
{
	GENERATED_BODY()

	enum ELoop { Idle, Block, WalkF, WalkB, WalkL, WalkR, RunF, RunB, RunL, RunR, LoopCount };
	struct FLoop
	{
		const UAnimSequence* Clip = nullptr;
		double Length = 1.0;
		double Time = 0.0;
		float Speed = 0.f;                                   // kaydın doğal hızı, cm/sn
		float Cycles = 1.f;                                  // kayıttaki çift adım sayısı
		float Weight = 0.f;
	};

	/** Oyun iş parçacığında, her karede. */
	void Read(const UArenaAnimInstance& Anim);

	virtual void Initialize_AnyThread(const FAnimationInitializeContext& Context) override;
	virtual void CacheBones_AnyThread(const FAnimationCacheBonesContext& Context) override;
	virtual void Update_AnyThread(const FAnimationUpdateContext& Context) override;
	virtual void Evaluate_AnyThread(FPoseContext& Output) override;
	virtual void GatherDebugData(FNodeDebugData& DebugData) override;

private:
	FLoop Loops[LoopCount];
	TArray<float> Upper;                                     // 1: belden yukarısı
	float Forward = 0.f, Right = 0.f;
	float Guard = 0.f, Moving = 0.f;
	float SlotWeight = 0.f, SourceWeight = 1.f, TotalWeight = 1.f;
	double Phase = 0.0;                                      // atılan çift adım
	bool bBlocking = false;
	FVector Sway = FVector::ZeroVector;
	int32 Bent[4] = { INDEX_NONE, INDEX_NONE, INDEX_NONE, INDEX_NONE }; // darbeyle eğilen kemikler

	void Pose(FPoseContext& Output) const;
	void Mix(FPoseContext& Output);
	void Bend(FPoseContext& Output) const;
};

USTRUCT()
struct FArenaAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FArenaAnimProxy() = default;
	explicit FArenaAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

protected:
	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual FAnimNode_Base* GetCustomRootNode() override { return &Motion; }
	virtual void GetCustomNodes(TArray<FAnimNode_Base*>& OutNodes) override { OutNodes.Add(&Motion); }

private:
	FArenaPoseNode Motion;
};

/** Görünüm dosyasındaki döngülerle tek başına çalışır. İstenirse bundan bir Animation Blueprint türetilir; değerler blend space ve blok pozu için hazır gelir. */
UCLASS()
class TURKARENA_API UArenaAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	/** cm/sn; rakibe doğru artı. */
	UPROPERTY(BlueprintReadOnly, Category = "Arena")
	float ForwardSpeed = 0.f;

	/** cm/sn; sağa doğru artı. */
	UPROPERTY(BlueprintReadOnly, Category = "Arena")
	float RightSpeed = 0.f;

	UPROPERTY(BlueprintReadOnly, Category = "Arena")
	bool bBlocking = false;

	UPROPERTY(BlueprintReadOnly, Category = "Arena")
	bool bStunned = false;

	/** Darbeyle savrulan üst gövde: bileşenin X ve Y ekseni yönünde eğilme, derece. */
	FVector Sway = FVector::ZeroVector;

	/** Döngülerin geldiği dosya ve elde kayıp dönebilen silah. */
	void Dress(UFighterLook* InLook, UStaticMeshComponent* InWeapon);
	const UFighterLook* GetLook() const { return Look; }

	/** Silahın öndeki gövdeye değdiği an (kaydın payı, 0-1) ve değebildiği en uzak gövde (cm). Silah öne gitmiyorsa ikisi de 0. Kayıt başına bir kez hesaplanır. */
	struct FStrike { double Share = 0.0, Reach = 0.0; };
	FStrike StrikeOf(const UAnimMontage* Montage);

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FArenaAnimProxy(this); }
	virtual void NativePostEvaluateAnimation() override;

private:
	UPROPERTY(Transient) TObjectPtr<UFighterLook> Look;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Weapon;
	TMap<const UAnimMontage*, FStrike> Strikes;

	/** Silahın eldeki yeri; değerler kaydın eğrileridir. */
	FTransform Grasp(float Grip, float Spin, float Tip) const;
};
