#pragma once
#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "Animation/AnimNodeBase.h"
#include "ArenaRobeInstance.generated.h"

class UArenaRobeInstance;
class USkeletalMeshComponent;

/** Uzun etek ve cübbe: kemikler gövdeyi izler, etek zincirleri kumaş gibi sarkar ve salınır.
 *  Zincirler kostüm iskeletinde adından tanınır: etek_00_0 (kapalı halka, içte) ve cubbe_00_0 (önü açık, dışta). Sonuncu kemik uç işaretidir. */
USTRUCT(BlueprintInternalUseOnly)
struct FArenaRobeNode : public FAnimNode_Base
{
	GENERATED_BODY()

	/** Oyun iş parçacığında, gövdenin duruşu hesaplandıktan sonra. */
	void Read(const UArenaRobeInstance& Robe, float DeltaSeconds);

	virtual void Evaluate_AnyThread(FPoseContext& Output) override;
	virtual void GatherDebugData(FNodeDebugData& DebugData) override;

private:
	static constexpr int32 Nodes = 6;                        // beş kemik ve uç
	struct FChain
	{
		int32 Bone[Nodes];
		FVector Rest[Nodes], Place[Nodes], Before[Nodes];    // cm; Rest bileşen, ötekiler dünya uzayında
		FVector Shove[Nodes];                                // bu adımda bacağın ya da eşyanın ittiği yol
		FQuat RestTurn[Nodes];
		double Length[Nodes];                                // bir önceki düğüme uzaklık
		double Reach[Nodes];                                 // sağdaki zincire uzaklık
		int32 Prev = INDEX_NONE, Next = INDEX_NONE;          // halkadaki komşular
		int32 InnerA = INDEX_NONE, InnerB = INDEX_NONE;      // cübbe için altındaki entari zincirleri
		double InnerShare = 0.0;
		double Gap[Nodes], Apart[Nodes];                     // entariden en az uzaklık; ata binince dikildiği kadar
		double Tuck = 0.0;                                   // ata binince cübbenin altında kalan entari bu kadar içeri çekilir
		bool bOuter = false;
	};

	TArray<FChain> Chains;
	TArray<int32> Source;                                    // kostüm kemiği -> gövde kemiği
	TArray<int32> Parents;
	TArray<FTransform> RestLocal;
	TArray<FTransform> Pose;                                 // bileşen uzayında
	const void* Built = nullptr;
	int32 Pelvis = INDEX_NONE;
	FTransform PelvisRest;
	bool bFresh = true;
	int32 Jumps = 0;
	double Breeze = 0.0;
	FVector LastHips = FVector::ZeroVector;
	FVector LastJoints[6];                                   // uyluk, diz, bilek: sol sonra sağ; önceki karede

	bool Build(const UArenaRobeInstance& Robe);
	void Swing(const UArenaRobeInstance& Robe, const FTransform& World, float DeltaSeconds);
};

USTRUCT()
struct FArenaRobeProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FArenaRobeProxy() = default;
	explicit FArenaRobeProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

protected:
	virtual void PreUpdate(UAnimInstance* Instance, float DeltaSeconds) override;
	virtual FAnimNode_Base* GetCustomRootNode() override { return &Robe; }
	virtual void GetCustomNodes(TArray<FAnimNode_Base*>& OutNodes) override { OutNodes.Add(&Robe); }

private:
	FArenaRobeNode Robe;
};

UCLASS()
class TURKARENA_API UArenaRobeInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	void Dress(USkeletalMeshComponent* InBody) { Body = InBody; }
	const USkeletalMeshComponent* GetBody() const { return Body; }

	/** Oturulan ya da önde duran yuvarlak eşya (kazan): etek onun dışından düşer. Yarıçap 0 ise yok; yer bileşen uzayında, cm. */
	FVector SeatPlace = FVector::ZeroVector;
	double SeatRadius = 0.0;
	double SeatHeight = 0.0;

	/** Binilen hayvanın sırtı: kalça kemiğinin SaddleDrop altında, önden arkaya uzanan yatık silindir. Yarıçap 0 ise yok. */
	double SaddleRadius = 0.0;
	double SaddleDrop = 0.0;

	/** Dıştaki katın ağırlığı: 0 kumaş, 1 demir pul. Ağır kat rüzgârda oynamaz, az açılır, enine esnemez ve bacağın üstünde daha dışarıda durur. */
	double Armour = 0.0;

	/** Şalvarın alışılmıştan kalınlığı, cm. Sıfırdan büyükse iki bacağın arasındaki ağ da kumaşı önünde tutar. */
	double Pants = 0.0;

	/** Gövde bir anda başka yere geçti: etek savrulmadan yeni yerinde başlar. */
	void Settle() { ++Jumps; }
	int32 GetJumps() const { return Jumps; }

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FArenaRobeProxy(this); }

private:
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> Body;
	int32 Jumps = 0;
};
