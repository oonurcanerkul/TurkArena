#include "ArenaHorde.h"
#include "ArenaAssets.h"
#include "Animation/AnimSequence.h"
#include "AnimSequencerInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "TimerManager.h"

namespace
{
constexpr float HordeRunSpeed = 1500.f, HordeReaches = 0.95f; // koşu hızı ve düşenin yanına varış süresi
constexpr float HordeAppear = 0.25f, HordeLinger = 0.55f, HordeVanish = 0.30f; // gölgeden çıkış, geçtikten sonra koşu, erime

// Eyerin, atın bağlanma duruşundaki yeri.
FTransform HordeSeat(const FReferenceSkeleton& Bones, int32 Bone)
{
	FTransform Whole;
	for (; Bone != INDEX_NONE; Bone = Bones.GetParentIndex(Bone)) { Whole = Whole * Bones.GetRefBonePose()[Bone]; }
	return Whole;
}
}

AArenaHorde::AArenaHorde()
{
	PrimaryActorTick.bCanEverTick = false;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

bool AArenaHorde::Prepare()
{
	if (Horses.Num() > 0) { Dismiss(); return true; }
	USkeletalMesh* Horse = LoadArena<USkeletalMesh>(TEXT("Fighters/Battal/Askar"), TEXT("SKM_Askar"));
	UStaticMesh* Man = LoadArena<UStaticMesh>(TEXT("Props"), TEXT("GolgeAtli"));
	UMaterialInterface* Shadow = LoadArena<UMaterialInterface>(TEXT("Scan"), TEXT("MI_golge"));
	Gallop = LoadArena<UAnimSequence>(TEXT("Fighters/Battal/Askar"), TEXT("AS_Askar_Dortnal"));
	if (!Horse || !Man || !Shadow || !Gallop) { return false; }
	const FName Saddle(TEXT("sirt"));
	const int32 Bone = Horse->GetRefSkeleton().FindBoneIndex(Saddle);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		UMaterialInstanceDynamic* Paint = UMaterialInstanceDynamic::Create(Shadow, this);
		USkeletalMeshComponent* Body = NewObject<USkeletalMeshComponent>(this);
		Body->SetupAttachment(RootComponent);
		Body->SetMobility(EComponentMobility::Movable);
		Body->SetSkeletalMeshAsset(Horse);
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Body->RegisterComponent();
		Body->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		Body->SetAnimInstanceClass(UAnimSequencerInstance::StaticClass());
		Body->AddTickPrerequisiteActor(GetWorld()->GetAuthGameMode()); // duruş, yerin verildiği karede hesaplanır
		UStaticMeshComponent* Rider = NewObject<UStaticMeshComponent>(this);
		Rider->SetupAttachment(Body, Bone == INDEX_NONE ? FName(NAME_None) : Saddle);
		Rider->SetMobility(EComponentMobility::Movable);
		Rider->SetStaticMesh(Man);
		Rider->SetRelativeTransform(HordeSeat(Horse->GetRefSkeleton(), Bone).Inverse()); // binici atın kökünde modellendi
		Rider->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Rider->RegisterComponent();
		for (int32 Slot = 0; Slot < Body->GetNumMaterials(); ++Slot) { Body->SetMaterial(Slot, Paint); }
		for (int32 Slot = 0; Slot < Rider->GetNumMaterials(); ++Slot) { Rider->SetMaterial(Slot, Paint); }
		Horses.Add(Body);
		Men.Add(Rider);
		Paints.Add(Paint);
		Riders[Index].Place = FVector(Index * 300.0, 0.0, -6000.0); // yerin altında görünür bekler: gölgelendiricisi ilk koşuda derlenmesin
		Pose(Index, 0.f);
	}
	GetWorldTimerManager().SetTimer(Warm, this, &AArenaHorde::Dismiss, 1.f, false);
	return true;
}

void AArenaHorde::Show(int32 Index, bool bOn)
{
	Horses[Index]->SetVisibility(bOn);
	Horses[Index]->SetComponentTickEnabled(bOn);
	Men[Index]->SetVisibility(bOn);
}

void AArenaHorde::Dismiss()
{
	GetWorldTimerManager().ClearTimer(Warm);
	bRunning = false;
	for (int32 Index = 0; Index < Horses.Num(); ++Index) { Show(Index, false); }
}

void AArenaHorde::Charge(const FVector& Fallen, const FVector& Toward, const FVector& Way)
{
	if (Horses.Num() == 0) { return; }
	GetWorldTimerManager().ClearTimer(Warm);
	bRunning = true;
	Run = Way;
	const float Lanes[Count] = { 45.f, 150.f, -75.f, 235.f, 100.f, 320.f }, Waits[Count] = { 0.f, 0.17f, 0.36f, 0.52f, 0.74f, 0.92f };
	for (int32 Index = 0; Index < Count; ++Index)
	{
		Riders[Index] = FRider();
		Riders[Index].Goal = Fallen + Toward * static_cast<double>(Lanes[Index]);
		Riders[Index].Wait = Waits[Index];
	}
}

void AArenaHorde::Pose(int32 Index, float Melt)
{
	const FRider& Rider = Riders[Index];
	Horses[Index]->SetWorldLocationAndRotation(Rider.Place, FRotator(0.0, Run.Rotation().Yaw - 90.0, 0.0)); // modelin önü +Y
	Paints[Index]->SetScalarParameterValue(TEXT("Erime"), Melt);
	const float Loop = FMath::Max(0.05f, static_cast<float>(Gallop->GetPlayLength()));
	if (UAnimSequencerInstance* Anim = Cast<UAnimSequencerInstance>(Horses[Index]->GetAnimInstance())) { Anim->UpdateAnimTrack(Gallop, 0, static_cast<float>(FMath::Frac((Rider.Age + Index * 0.13f) / Loop) * Loop), 1.f, false); }
}

void AArenaHorde::Advance(float DeltaSeconds)
{
	if (!bRunning) { return; }
	const float Loop = FMath::Max(0.05f, static_cast<float>(Gallop->GetPlayLength()));
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FRider& Rider = Riders[Index];
		Rider.bPassed = Rider.bHoof = false;
		Rider.Wait -= DeltaSeconds;
		if (Rider.Wait > 0.f) { continue; }
		const float Before = Rider.Age;
		Rider.Age += DeltaSeconds;
		const bool bGone = Rider.Age >= HordeReaches + HordeLinger + HordeVanish;
		if (Horses[Index]->IsVisible() == bGone) { Show(Index, !bGone); }
		if (bGone) { continue; }
		Rider.Place = Rider.Goal + Run * static_cast<double>((Rider.Age - HordeReaches) * HordeRunSpeed);
		Rider.bPassed = Before < HordeReaches && Rider.Age >= HordeReaches;
		Rider.bHoof = FMath::FloorToInt32(Rider.Age / Loop) > FMath::FloorToInt32(Before / Loop);
		Pose(Index, FMath::Clamp(FMath::Max(1.f - Rider.Age / HordeAppear, (Rider.Age - HordeReaches - HordeLinger) / HordeVanish), 0.f, 1.f));
	}
}
