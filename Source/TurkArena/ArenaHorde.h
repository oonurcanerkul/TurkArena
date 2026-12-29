#pragma once
#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"
#include "GameFramework/Actor.h"
#include "ArenaHorde.generated.h"

class UAnimSequence;
class UMaterialInstanceDynamic;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/** Kıyamet süvarileri: Attila'nın bitiricisinde meydanı baştan başa geçen altı gölge atlı. */
UCLASS()
class TURKARENA_API AArenaHorde : public AActor
{
	GENERATED_BODY()

public:
	static constexpr int32 Count = 6;

	AArenaHorde();
	/** Maç kurulurken çağrılır: ilkinde atlıları kurar ve ısıtır, sonrakilerde gizler. İçerik yoksa false. */
	bool Prepare();
	/** Atlılar Way yönünde koşar, ilki 0,95 saniye sonra Fallen'ın yanından geçer; şeritleri Toward boyunca dizilir. */
	void Charge(const FVector& Fallen, const FVector& Toward, const FVector& Way);
	void Advance(float DeltaSeconds);
	/** Bu karede geçti mi, bu karede toynağı yere değdi mi. */
	bool Passed(int32 Index) const { return Riders[Index].bPassed; }
	bool Hoof(int32 Index) const { return Riders[Index].bHoof; }
	FVector Spot(int32 Index) const { return Riders[Index].Place; }
	void Dismiss();

private:
	struct FRider
	{
		FVector Goal = FVector::ZeroVector, Place = FVector::ZeroVector;
		float Wait = 0.f, Age = 0.f;
		bool bPassed = false, bHoof = false;
	};

	UPROPERTY() TObjectPtr<UAnimSequence> Gallop;
	UPROPERTY() TArray<TObjectPtr<USkeletalMeshComponent>> Horses;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Men;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> Paints;
	FRider Riders[Count];
	FTimerHandle Warm;
	FVector Run = FVector::ForwardVector;
	bool bRunning = false;

	void Show(int32 Index, bool bOn);
	void Pose(int32 Index, float Melt);
};
