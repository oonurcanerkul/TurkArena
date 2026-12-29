#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "AnimNodes/AnimNode_CopyPoseFromMesh.h"
#include "ArenaFaceInstance.generated.h"

class UFighterLook;

/** Gövdenin duruşunu yüz iskeletine taşır, üstüne ifade eğrilerini yazar. Eğrileri MetaHuman yüzünün kendi rig'i okur. */
USTRUCT(BlueprintInternalUseOnly)
struct FArenaFaceNode : public FAnimNode_CopyPoseFromMesh
{
	GENERATED_BODY()

	virtual void PreUpdate(const UAnimInstance* Instance) override;
	virtual void Evaluate_AnyThread(FPoseContext& Output) override;

private:
	TMap<FName, float> Curves;
};

USTRUCT()
struct FArenaFaceProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FArenaFaceProxy() = default;
	explicit FArenaFaceProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

protected:
	virtual FAnimNode_Base* GetCustomRootNode() override { return &Face; }
	virtual void GetCustomNodes(TArray<FAnimNode_Base*>& OutNodes) override { OutNodes.Add(&Face); }

private:
	FArenaFaceNode Face;
};

/** Yüz: ifadeler görünüm dosyasındaki Moods'tan gelir; göz kırpma ve bakış kendiliğinden sürer. */
UCLASS(Transient)
class TURKARENA_API UArenaFaceInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	void Dress(const UFighterLook* InLook) { Look = InLook; }
	/** Duruma bağlı ifade. */
	void SetMood(FName Key) { Mood = Key; }
	/** Bir hareket boyunca süren ifade; başka bir duruma geçilince biter. */
	void HoldMood(FName Key, float Seconds) { Held = Key; HeldTime = Seconds; }
	/** Yaralı: dinlenirken de dişini sıkar. */
	bool bHurt = false;
	void Release() { HeldTime = 0.f; }
	/** Fragman: yüzü dışarıdan verilen eğriler oynatır, ifade ve göz kırpma durur. */
	void Script(const TMap<FName, float>& Curves) { Shown = Curves; bScripted = true; }

	const TMap<FName, float>& GetCurves() const { return Shown; }

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FArenaFaceProxy(this); }
	virtual void NativeUpdateAnimation(float DeltaSeconds) override;

private:
	UPROPERTY(Transient) TObjectPtr<const UFighterLook> Look;

	TMap<FName, float> Base;                                 // yumuşayan ifade
	TMap<FName, float> Shown;                                // ifade, göz kırpma ve bakış birlikte
	FName Mood = TEXT("Idle"), Held;
	float HeldTime = 0.f;
	bool bScripted = false;
	float Blink = -1.f, NextBlink = 1.5f, NextGlance = 0.8f;
	FVector2f Gaze = FVector2f::ZeroVector, Glance = FVector2f::ZeroVector;
};
