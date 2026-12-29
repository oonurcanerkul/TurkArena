#include "ArenaFilm.h"
#include "ArenaFaceInstance.h"
#include "ArenaFighter.h"
#include "ArenaRobeInstance.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Combat/ArenaCombat.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpectatorPawn.h"
#include "UnrealClient.h"

AArenaFilmMode::AArenaFilmMode()
{
	DefaultPawnClass = ASpectatorPawn::StaticClass();
	PrimaryActorTick.bCanEverTick = false;
}

void AArenaFilmMode::BeginPlay()
{
	Super::BeginPlay();
	Lens = GetWorld()->SpawnActor<ACameraActor>();
	Lens->GetCameraComponent()->SetConstraintAspectRatio(false);
	if (APlayerController* PC = GetWorld()->GetFirstPlayerController()) { PC->SetViewTarget(Lens); }
}

#if !UE_BUILD_SHIPPING
namespace
{
template <typename T>
T* FindAnim(const AArenaFighter* Who, USkeletalMeshComponent** Part = nullptr)
{
	TArray<AActor*> Near;
	if (Who) { Who->GetAttachedActors(Near); }
	for (const AActor* One : Near)
	{
		TArray<USkeletalMeshComponent*> Parts;
		One->GetComponents(Parts);
		for (USkeletalMeshComponent* Each : Parts)
		{
			if (T* Found = Cast<T>(Each->GetAnimInstance())) { if (Part) { *Part = Each; } return Found; }
		}
	}
	return nullptr;
}

USkeletalMeshComponent* FindBody(const AArenaFighter* Who)
{
	TArray<AActor*> Near;
	if (Who) { Who->GetAttachedActors(Near); }
	for (const AActor* One : Near)
	{
		TArray<USkeletalMeshComponent*> Parts;
		One->GetComponents(Parts);
		for (USkeletalMeshComponent* Each : Parts) { if (Each->GetName() == TEXT("Body")) { return Each; } }
	}
	return nullptr;
}
}

AArenaFighter* AArenaFilmMode::AddFighter(FName Id)
{
	for (const Arena::FFighterDef& Def : Arena::Roster())
	{
		if (Id != FName(UTF8_TO_TCHAR(Def.Id))) { continue; }
		AArenaFighter* Who = GetWorld()->SpawnActor<AArenaFighter>();
		Who->Setup(Def);
		return Who;
	}
	return nullptr;
}

void AArenaFilmMode::Pose(AArenaFighter* Who, UAnimSequence* Clip, float Time)
{
	USkeletalMeshComponent* Body = FindBody(Who);
	UAnimInstance* Anim = Body ? Body->GetAnimInstance() : nullptr;
	if (!Anim || !Clip) { return; }
	TObjectPtr<UAnimMontage>& Now = Playing.FindOrAdd(Who);
	if (!Now || !Anim->Montage_IsActive(Now) || Now->GetFirstAnimReference() != Clip)
	{
		Now = Anim->PlaySlotAnimationAsDynamicMontage(Clip, TEXT("DefaultSlot"), 0.f, 0.f, 1.f, 1, -1.f, 0.f);
		if (!Now) { return; }
		Now->bEnableAutoBlendOut = false;
		Anim->Montage_Pause(Now);
	}
	Anim->Montage_SetPosition(Now, FMath::Clamp(Time, 0.f, Clip->GetPlayLength() - 0.001f));
}

void AArenaFilmMode::Face(AArenaFighter* Who, const TMap<FName, float>& Curves)
{
	if (UArenaFaceInstance* Mask = FindAnim<UArenaFaceInstance>(Who)) { Mask->Script(Curves); }
}

void AArenaFilmMode::Settle(AArenaFighter* Who)
{
	USkeletalMeshComponent* Part = nullptr;
	UArenaRobeInstance* Robe = FindAnim<UArenaRobeInstance>(Who, &Part);
	if (Robe) { Robe->Settle(); }
}

void AArenaFilmMode::Seat(AArenaFighter* Who, FVector Place, float Radius, float Height)
{
	if (UArenaRobeInstance* Robe = FindAnim<UArenaRobeInstance>(Who)) { Robe->SeatPlace = Place; Robe->SeatRadius = Radius; Robe->SeatHeight = Height; }
}

void AArenaFilmMode::Snap(const FString& File) { FScreenshotRequest::RequestScreenshot(File, false, false); }
AActor* AArenaFilmMode::Add(TSubclassOf<AActor> Kind, const FTransform& Place)
{
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return Kind ? GetWorld()->SpawnActor<AActor>(Kind, Place, Params) : nullptr;
}

UInstancedStaticMeshComponent* AArenaFilmMode::AddMany(UStaticMesh* Shape, UMaterialInterface* Skin, const TArray<FTransform>& Places, bool bShadow)
{
	AActor* Holder = GetWorld()->SpawnActor<AActor>();
	UInstancedStaticMeshComponent* Many = NewObject<UInstancedStaticMeshComponent>(Holder);
	Many->SetMobility(EComponentMobility::Movable);
	Many->SetStaticMesh(Shape);
	if (Skin) { Many->SetMaterial(0, Skin); }
	Many->SetCastShadow(bShadow);
	Many->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Holder->SetRootComponent(Many);
	Many->RegisterComponent();
	Holder->AddInstanceComponent(Many);
	Many->AddInstances(Places, false, true);
	return Many;
}

void AArenaFilmMode::Cut()
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (PC && PC->PlayerCameraManager) { PC->PlayerCameraManager->SetGameCameraCutThisFrame(); }
}
#else
AArenaFighter* AArenaFilmMode::AddFighter(FName) { return nullptr; }
void AArenaFilmMode::Pose(AArenaFighter*, UAnimSequence*, float) {}
void AArenaFilmMode::Face(AArenaFighter*, const TMap<FName, float>&) {}
void AArenaFilmMode::Settle(AArenaFighter*) {}
void AArenaFilmMode::Seat(AArenaFighter*, FVector, float, float) {}
void AArenaFilmMode::Snap(const FString&) {}
AActor* AArenaFilmMode::Add(TSubclassOf<AActor>, const FTransform&) { return nullptr; }
UInstancedStaticMeshComponent* AArenaFilmMode::AddMany(UStaticMesh*, UMaterialInterface*, const TArray<FTransform>&, bool) { return nullptr; }
void AArenaFilmMode::Cut() {}
#endif
