#pragma once
#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "ArenaWhip.generated.h"

class USkeletalMeshComponent;
class USplineMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

/** Elden boşalan kırbaç ipi: noktaları kendi ağırlığıyla savrulur, şak anında ileri gerilir, ucu atışın yerini izler. */
UCLASS()
class TURKARENA_API UArenaWhip : public USceneComponent
{
	GENERATED_BODY()

public:
	UArenaWhip();

	/** From ve Way sapın kendi eksenlerinde ipin çıktığı yer ve yön. */
	void Setup(UStaticMesh* Strand, UStaticMeshComponent* InGrip, USkeletalMeshComponent* Body, const FVector& InFrom, const FVector& InWay, float InLength);
	/** İp açılır, Seconds sonunda toplanır; Crack anında şaklar. */
	void Uncoil(double Seconds, double InCrack);
	/** Bu karede ipin ucu Target'a uzanır. */
	void Reach(const FVector& Target);
	void Coil();
	bool IsOut() const { return bOut; }

	/** Vuruş donarken ip de yavaşlar. */
	float Pace = 1.f;

	/** İpin kalınlığı: yakın çekimde 1, dövüş kamerasından seçilsin diye dövüşte daha kalın. */
	double Bold = 1.0;

protected:
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	static constexpr int32 PointCount = 27;
	static constexpr int32 SegmentCount = (PointCount - 1) / 2;

	UPROPERTY() TObjectPtr<UStaticMeshComponent> Grip;
	UPROPERTY() TArray<TObjectPtr<USplineMeshComponent>> Segments;
	FVector From = FVector::ZeroVector, Way = FVector::ForwardVector;
	FVector Points[PointCount], Previous[PointCount];
	FVector LastRoot = FVector::ZeroVector, Aim = FVector::ZeroVector;
	double Length = 320.0, Spare = 0.0, Elapsed = 0.0, Lasts = 0.0, Crack = 0.0;
	bool bOut = false, bAimed = false;

	FVector Root() const;
	FVector Outward() const;
	void Hang(double Span);
	void Swing(double Time, const FVector& Hand);
	void Draw();
};
