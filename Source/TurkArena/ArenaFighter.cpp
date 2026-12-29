#include "ArenaFighter.h"
#include "ArenaAnimInstance.h"
#include "ArenaAssets.h"
#include "ArenaFaceInstance.h"
#include "ArenaFx.h"
#include "ArenaRobeInstance.h"
#include "ArenaWhip.h"
#include "FighterLook.h"
#include "AnimSequencerInstance.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

static constexpr double MateDepth = 6000.0; // sırasını bekleyen yoldaşın derinliği
static const FName ChargeKey(TEXT("Charge")); // hücum atı

AArenaFighter::AArenaFighter()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Skeletal = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("Skeletal"));
	Skeletal->SetupAttachment(RootComponent);
	Skeletal->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Weapon = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Weapon"));
	Weapon->SetupAttachment(RootComponent);
	Weapon->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Offhand = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Offhand"));
	Offhand->SetupAttachment(RootComponent);
	Offhand->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Hat = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Hat"));
	Hat->SetupAttachment(RootComponent);
	Hat->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ground = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ground"));
	Ground->SetupAttachment(RootComponent);
	Ground->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	DummyRoot = CreateDefaultSubobject<USceneComponent>(TEXT("DummyRoot"));
	DummyRoot->SetupAttachment(RootComponent);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereAsset(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderAsset(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> MaterialAsset(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	Sphere = SphereAsset.Object;
	Cylinder = CylinderAsset.Object;
	BaseMaterial = MaterialAsset.Object;
}

void AArenaFighter::Setup(const Arena::FFighterDef& InDef)
{
	const FString Id = UTF8_TO_TCHAR(InDef.Id);
	Tint = FLinearColor(0.2f, 0.2f, 0.2f);
	FVector Build(1.0, 1.0, 1.0); // manken ölçüsü: derinlik, genişlik, boy
	if (Id == TEXT("Keloglan")) { Tint = FLinearColor(0.02f, 0.25f, 0.24f); Build = FVector(0.92, 0.92, 0.94); }
	else if (Id == TEXT("Hoca")) { Tint = FLinearColor(0.05f, 0.10f, 0.30f); Build = FVector(1.25, 1.15, 0.92); }
	else if (Id == TEXT("Battal")) { Tint = FLinearColor(0.03f, 0.05f, 0.16f); Build = FVector(1.25, 1.25, 1.07); }
	else if (Id == TEXT("Attila")) { Tint = FLinearColor(0.12f, 0.05f, 0.03f); Build = FVector(1.35, 1.35, 0.95); }
	else if (Id == TEXT("Yeniceri")) { Tint = FLinearColor(0.28f, 0.02f, 0.02f); Build = FVector(1.12, 1.12, 1.02); }
	DummyRoot->SetRelativeScale3D(Build);

	Look = LoadArena<UFighterLook>(TEXT("Fighters"), FString(TEXT("DA_")) + Id);
	Scar = LoadArena<UMaterialInterface>(TEXT("Yara"), FString(TEXT("MI_Yara_")) + Id);
	const TCHAR* Right = TEXT("Staff");
	const TCHAR* Left = nullptr;
	if (Id == TEXT("Hoca")) { Right = TEXT("Cane"); }
	else if (Id == TEXT("Battal")) { Right = TEXT("Sword"); Left = TEXT("Shield"); }
	else if (Id == TEXT("Attila")) { Right = TEXT("Sword"); Left = TEXT("Whip"); }
	else if (Id == TEXT("Yeniceri")) { Right = TEXT("Sword"); }
	if (!Look || !Look->bHideHat) { Hat->SetStaticMesh(Look && Look->Hat ? Look->Hat.Get() : LoadArena<UStaticMesh>(TEXT("Props"), Id + TEXT("Hat"))); }
	Weapon->SetStaticMesh(Look && Look->Weapon ? Look->Weapon.Get() : LoadArena<UStaticMesh>(TEXT("Props"), Id + Right));
	Blade = Weapon->GetStaticMesh();
	if (Id == TEXT("Yeniceri")) { Musket = LoadArena<UStaticMesh>(TEXT("Props"), TEXT("YeniceriMusket")); }
	if (Look && Look->Offhand) { Offhand->SetStaticMesh(Look->Offhand); }
	else if (Left) { Offhand->SetStaticMesh(LoadArena<UStaticMesh>(TEXT("Props"), Id + Left)); }

	if (Look && Look->VisualClass)
	{
		FActorSpawnParameters Params;
		Params.Owner = this;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Visual = GetWorld()->SpawnActor<AActor>(Look->VisualClass, GetActorTransform(), Params);
		if (Visual)
		{
			Visual->SetActorEnableCollision(false);
			Visual->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
			Visual->SetActorRelativeRotation(FRotator(0.f, Look->MeshYaw, 0.f));
			TArray<USkeletalMeshComponent*> Parts;
			Visual->GetComponents(Parts);
			for (USkeletalMeshComponent* Part : Parts)
			{
				if (!Body || Part->GetName() == TEXT("Body")) { Body = Part; }
			}
			const USkeletalMesh* Skin = Body ? Body->GetSkeletalMeshAsset() : nullptr;
			for (USkeletalMeshComponent* Part : Parts) // gövdeyle aynı iskeletteki giysi gövdenin duruşunu izler
			{
				const USkeletalMesh* Cloth = Part->GetSkeletalMeshAsset();
				if (Skin && Cloth && Part != Body && Cloth->GetSkeleton() == Skin->GetSkeleton()) { Part->SetLeaderPoseComponent(Body); }
				else if (Cloth && Part != Body && Cloth->GetRefSkeleton().FindBoneIndex(TEXT("etek_00_0")) != INDEX_NONE) // kendi etek kemikleri var
				{
					Part->SetLeaderPoseComponent(nullptr); // MetaHuman'ın kurulumu her parçayı gövdeye bağlar, o zaman etek hiç hesaplanmaz
					Part->SetAnimationMode(EAnimationMode::AnimationBlueprint);
					Part->SetAnimInstanceClass(UArenaRobeInstance::StaticClass());
					Part->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
					Part->AddTickPrerequisiteComponent(Body);
					Robe = Cast<UArenaRobeInstance>(Part->GetAnimInstance());
					Part->SetBoundsScale(2.f); // yere serilince de görünür kalsın
					if (Robe) { Robe->Dress(Body); Robe->Armour = Look->RobeArmour; Robe->Pants = Look->RobePants; }
				}
				if (Body && Part->GetName() == TEXT("Face") && Look->Moods.Num())
				{
					Part->SetAnimationMode(EAnimationMode::AnimationBlueprint);
					Part->SetAnimInstanceClass(UArenaFaceInstance::StaticClass());
					Part->AddTickPrerequisiteComponent(Body);
					for (const FName& Bone : Look->CoveredBones) { Part->HideBoneByName(Bone, EPhysBodyOp::PBO_None); }
					Face = Cast<UArenaFaceInstance>(Part->GetAnimInstance());
					if (Face) { Face->Dress(Look); }
				}
			}
		}
	}
	else if (Look && Look->Mesh)
	{
		Skeletal->SetSkeletalMeshAsset(Look->Mesh);
		Skeletal->SetRelativeRotation(FRotator(0.f, Look->MeshYaw, 0.f));
		Body = Skeletal;
	}

	if (!Body)
	{
		BuildDummy();
		return;
	}
	if (UClass* Motion = Look->AnimClass ? Look->AnimClass.Get() : Look->Loops.Num() ? UArenaAnimInstance::StaticClass() : nullptr)
	{
		Body->SetAnimationMode(EAnimationMode::AnimationBlueprint);
		Body->SetAnimInstanceClass(Motion);
		Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		if (UArenaAnimInstance* Anim = Cast<UArenaAnimInstance>(Body->GetAnimInstance())) { Anim->Dress(Look, Weapon); }
	}
	OffhandRest = Offhand->GetStaticMesh();
	Weapon->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Look->WeaponSocket);
	Weapon->SetRelativeTransform(Look->WeaponOffset);
	Offhand->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Look->OffhandSocket);
	Offhand->SetRelativeTransform(Look->OffhandOffset);
	if (Look->Lash)
	{
		Whip = NewObject<UArenaWhip>(this);
		Whip->SetupAttachment(RootComponent);
		Whip->RegisterComponent();
		Whip->Setup(Look->Lash, Offhand, Body, Look->LashFrom, Look->LashWay, Look->LashLength);
	}
	Hat->AttachToComponent(Body, FAttachmentTransformRules::SnapToTargetNotIncludingScale, Look->HatSocket);
	Hat->SetRelativeTransform(Look->HatOffset);
	for (const TPair<FName, FArenaMate>& Friend : Look->Mates) // zeminin altında görünür bekler: gizli dursa malzemesi, dokusu ve tüyü ancak çıktığı karede hazırlanır, eşek bir an gri görünürdü
	{
		if (!Friend.Value.Actor) { continue; }
		FActorSpawnParameters Params;
		Params.Owner = this;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		AActor* Mate = GetWorld()->SpawnActor<AActor>(Friend.Value.Actor, GetActorTransform(), Params);
		if (!Mate) { continue; }
		Mate->SetActorEnableCollision(false);
		if (Friend.Key == ChargeKey) // dövüşçüye bağlanmaz: yerini ve klibinin anını her karede sahne verir
		{
			USkeletalMeshComponent* Part = Friend.Value.Clip ? Mate->FindComponentByClass<USkeletalMeshComponent>() : nullptr;
			if (!Part) { Mate->Destroy(); continue; }
			Mount = Mate;
			MountBody = Part;
			Part->SetAnimationMode(EAnimationMode::AnimationBlueprint);
			Part->SetAnimInstanceClass(UAnimSequencerInstance::StaticClass());
			Part->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
			Part->AddTickPrerequisiteActor(GetWorld()->GetAuthGameMode()); // duruş, yerin verildiği karede hesaplanır: toynak yerde kaymaz
			Mate->PrestreamTextures(120.f, true); // hücum turun sonunda da gelebilir
			Ride(FVector(0.0, 0.0, -MateDepth), 0.0, 0.0);
			MountWarm = 1.f;
			continue;
		}
		Mate->AttachToActor(this, FAttachmentTransformRules::SnapToTargetNotIncludingScale);
		Mate->SetActorRelativeRotation(FRotator(0.f, Look->MeshYaw, 0.f));
		Mate->SetActorRelativeLocation(FVector(0.0, 0.0, -MateDepth));
		Mate->PrestreamTextures(60.f, true);
		Mates.Add(Friend.Key, Mate);
		if (Friend.Value.Wear && Robe && !Seated)
		{
			USkeletalMeshComponent* Usual = Robe->GetSkelMeshComponent();
			Seated = NewObject<USkeletalMeshComponent>(Visual);
			Seated->SetupAttachment(Body);
			Seated->SetSkeletalMeshAsset(Friend.Value.Wear);
			Seated->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Seated->RegisterComponent();
			Seated->SetLeaderPoseComponent(Body);
			Seated->SetBoundsScale(2.f);
			for (int32 Slot = 0; Slot < Usual->GetNumMaterials(); ++Slot) { Seated->SetMaterial(Slot, Usual->GetMaterial(Slot)); }
			Seated->SetVisibility(false);
		}
	}
}

void AArenaFighter::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Visual) { Visual->Destroy(); }
	for (const TPair<FName, TObjectPtr<AActor>>& Mate : Mates) { if (Mate.Value) { Mate.Value->Destroy(); } }
	if (Mount) { Mount->Destroy(); }
	Super::EndPlay(Reason);
}

// Model atanmadan da oynanabilsin diye kullanılan prova mankeni. Son görüntü değildir.
void AArenaFighter::BuildDummy()
{
	DummyMaterial = UMaterialInstanceDynamic::Create(BaseMaterial, this);
	DummyMaterial->SetVectorParameterValue(TEXT("Color"), Tint);
	struct FPart { UStaticMesh* Shape; FVector Place; FVector Scale; };
	const FPart Parts[] = {
		{ Cylinder, FVector(0, 0, 118), FVector(0.24, 0.36, 0.56) }, { Sphere, FVector(2, 0, 164), FVector(0.20, 0.17, 0.25) },
		{ Cylinder, FVector(0, -10, 46), FVector(0.13, 0.13, 0.90) }, { Cylinder, FVector(0, 10, 46), FVector(0.13, 0.13, 0.90) },
		{ Cylinder, FVector(8, -24, 118), FVector(0.09, 0.09, 0.55) }, { Cylinder, FVector(8, 24, 118), FVector(0.09, 0.09, 0.55) } };
	for (const FPart& Part : Parts)
	{
		UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(this);
		Piece->SetupAttachment(DummyRoot);
		Piece->SetMobility(EComponentMobility::Movable);
		Piece->SetStaticMesh(Part.Shape);
		Piece->SetMaterial(0, DummyMaterial);
		Piece->SetRelativeLocation(Part.Place);
		Piece->SetRelativeScale3D(Part.Scale);
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Piece->RegisterComponent();
		Dummy.Add(Piece);
	}
}

namespace
{
FName MoodOf(Arena::EState State)
{
	switch (State)
	{
	case Arena::EState::Light:
	case Arena::EState::Heavy: return TEXT("Strike");
	case Arena::EState::Skill:
	case Arena::EState::Cast:
	case Arena::EState::Call:
	case Arena::EState::Counter: return TEXT("Skill");
	case Arena::EState::Block: return TEXT("Block");
	case Arena::EState::Dodge: return TEXT("Dodge");
	case Arena::EState::Hit: return TEXT("Hit");
	case Arena::EState::Stun: return TEXT("Stun");
	case Arena::EState::Ko: return TEXT("Ko");
	case Arena::EState::Win: return TEXT("Win");
	default: return TEXT("Idle");
	}
}

bool IsAiming(const Arena::FFighter& State) { return State.State == Arena::EState::Cast && State.Spell && State.Spell->Kind == Arena::EKind::Shot; }
}

// Eşyalar mankenin ellerini izler. Swing: 0 dik, 1 tam savuruş.
void AArenaFighter::HoldDummy(double Reach, double Swing, float DeltaSeconds)
{
	const double Height = Reach > 0 ? 134.0 : 98.0;
	const FVector Base = DummyRoot->GetRelativeLocation();
	const FRotator Lean = DummyRoot->GetRelativeRotation();
	Weapon->SetRelativeLocation(Base + Lean.RotateVector(FVector(16.0 + Reach * 1.5, 26, Height)));
	Offhand->SetRelativeLocation(Base + Lean.RotateVector(FVector(16.0 + Reach * 0.4, -28, 110)));
	Weapon->SetRelativeRotation(FMath::RInterpTo(Weapon->GetRelativeRotation(), FRotator(Lean.Pitch - 12.0 - 82.0 * Swing, 0, Lean.Roll), DeltaSeconds, 22.f));
	Offhand->SetRelativeRotation(Lean);
	Hat->SetRelativeLocation(Base + Lean.RotateVector(FVector(2, 0, 168.0 * DummyRoot->GetRelativeScale3D().Z)));
	Hat->SetRelativeRotation(Lean);
}

void AArenaFighter::PoseDummy(const Arena::FFighter& State, float DeltaSeconds)
{
	FRotator Lean = FRotator::ZeroRotator;
	FVector Shift = FVector::ZeroVector;
	FLinearColor Color = Tint;
	double Reach = 0;
	double Swing = 0;
	if (Arena::IsAttack(State))
	{
		const Arena::EPhase Phase = Arena::Phase(State);
		Lean.Pitch = Phase == Arena::EPhase::Windup ? 14.f : Phase == Arena::EPhase::Strike ? -28.f : -8.f;
		Reach = Phase == Arena::EPhase::Strike ? 45 : 0;
		Swing = Phase == Arena::EPhase::Strike ? 1.0 : Phase == Arena::EPhase::Windup ? -0.55 : 0.3;
		if (Phase == Arena::EPhase::Windup && State.State != Arena::EState::Light) { Color = FLinearColor(0.9f, 0.25f, 0.02f); }
	}
	else
	{
		switch (State.State)
		{
		case Arena::EState::Cast:
			if (Musket && IsAiming(State)) { Reach = 18; Swing = 0.95; Color = FLinearColor(0.9f, 0.25f, 0.02f); break; }
			Lean.Pitch = 18.f; Color = FLinearColor(0.3f, 0.1f, 0.9f); break;
		case Arena::EState::Call: Lean.Pitch = 12.f; Color = FLinearColor(0.9f, 0.05f, 0.02f); break;
		case Arena::EState::Counter: Reach = 10; Color = FLinearColor(0.9f, 0.5f, 0.02f); break;
		case Arena::EState::Block: Lean.Pitch = -10.f; Reach = 14; Color = FLinearColor(0.1f, 0.5f, 0.5f); break;
		case Arena::EState::Dodge: Lean.Pitch = -30.f; Shift.Z = -25; break;
		case Arena::EState::Hit: Lean.Pitch = 24.f; Color = FLinearColor(0.6f, 0.02f, 0.02f); break;
		case Arena::EState::Stun: Lean.Roll = 12.f * FMath::Sin(State.T * 9.0); break;
		case Arena::EState::Ko: Lean.Pitch = 88.f; Shift.Z = 14; break;
		default: break;
		}
	}
	DummyRoot->SetRelativeRotation(FMath::RInterpTo(DummyRoot->GetRelativeRotation(), Lean, DeltaSeconds, 16.f));
	DummyRoot->SetRelativeLocation(FMath::VInterpTo(DummyRoot->GetRelativeLocation(), Shift, DeltaSeconds, 16.f));
	for (int32 Index = 4; Index < Dummy.Num(); ++Index)
	{
		const bool bOut = Reach > 0;
		Dummy[Index]->SetRelativeLocation(FVector(8 + Reach, Index == 4 ? -20 : 20, bOut ? 134 : 118));
		Dummy[Index]->SetRelativeRotation(FRotator(bOut ? 90.f : 0.f, 0.f, 0.f));
	}
	HoldDummy(Reach, Swing, DeltaSeconds);
	DummyMaterial->SetVectorParameterValue(TEXT("Color"), Color);
}

// ---------- darbe

// Silahın iki ucu, dünyada: modelin en uzun kenarı boyunca. Far elden uzak olan uçtur.
bool AArenaFighter::Edge(FVector& Near, FVector& Far) const
{
	const UStaticMesh* Held = Weapon ? Weapon->GetStaticMesh().Get() : nullptr;
	if (!Held) { return false; }
	const FBoxSphereBounds Box = Held->GetBounds();
	const FVector Size = Box.BoxExtent;
	const FVector Half = Size.X > Size.Y && Size.X > Size.Z ? FVector(Size.X, 0, 0) : Size.Y > Size.Z ? FVector(0, Size.Y, 0) : FVector(0, 0, Size.Z);
	const FVector Grip = Weapon->GetComponentLocation();
	const FRotator Turn = Weapon->GetComponentRotation();
	const double Scale = Weapon->GetComponentScale().X;
	Near = Grip + Turn.RotateVector((Box.Origin - Half) * Scale);
	Far = Grip + Turn.RotateVector((Box.Origin + Half) * Scale);
	if (FVector::Dist(Grip, Near) > FVector::Dist(Grip, Far)) { const FVector Other = Near; Near = Far; Far = Other; }
	return true;
}

float AArenaFighter::Swung(FVector (&Was)[2], FVector (&Now)[2]) const
{
	for (int32 Index = 0; Index < 2; ++Index) { Was[Index] = SwingWas[Index]; Now[Index] = SwingNow[Index]; }
	return SwingStep;
}

bool AArenaFighter::Contact(const AArenaFighter& Foe, FVector& Where, FVector& Way) const
{
	const FVector Chest = Foe.Body ? Foe.Body->GetSocketLocation(TEXT("spine_04")) : Foe.GetActorLocation() + FVector(0, 0, 130);
	const FVector Toward = (Chest - GetActorLocation()).GetSafeNormal2D();
	Where = Chest - Toward * 15.0;
	Way = Toward;
	FVector Near, Far;
	if (!Edge(Near, Far)) { return false; }
	double Best = 80.0;
	bool bTouched = false;
	for (int32 Step = 0; Step <= 12; ++Step)
	{
		const FVector Point = Near + (Far - Near) * (Step / 12.0), Axis(Chest.X, Chest.Y, FMath::Clamp(Point.Z, Chest.Z - 45.0, Chest.Z + 32.0)); // göbekten yüze kadar
		const double Gap = FVector::Dist(Point, Axis);
		if (Gap >= Best) { continue; }
		const FVector Out = (Point - Axis).GetSafeNormal2D();
		Best = Gap;
		bTouched = true;
		Where = Axis + (Out.Size() < 0.5 || FVector::DotProduct(Out, Toward) > 0.2 ? -Toward : Out) * 14.0; // öbür yandan çıkan uç da öndeki yarayı gösterir
	}
	if (bTouched && TipWay.Size() > 0.5) { Way = (TipWay + Toward * 0.35).GetSafeNormal(); }
	return bTouched;
}

void AArenaFighter::Flinch(const FVector& Way, float Power)
{
	Shiver = Way.GetSafeNormal2D() * (1.7 * Power);
	if (!Body) { return; }
	const FRotator Turn = Body->GetComponentRotation();
	const FVector Local = FVector(FVector::DotProduct(Way, Turn.RotateVector(FVector(1, 0, 0))), FVector::DotProduct(Way, Turn.RotateVector(FVector(0, 1, 0))), 0).GetSafeNormal2D();
	SwaySpeed = SwaySpeed + Local * (980.0 * Power); // tam güçte tepesi yaklaşık 24 derece
}

// Sönümlü yay, saniyede 3,6 salınım. Vuruş donarken de işler: darbe tam o anda görünür.
void AArenaFighter::Recoil(float DeltaSeconds)
{
	FVector Near, Far;
	if (Edge(Near, Far))
	{
		const FVector Went = Far - TipPlace, Mid = Near + (Far - Near) * 0.35; // iz kabzadan değil ağızdan çıkar
		SwingStep = LungeLeft > 0.0 && Went.Size() > 300.0 * DeltaSeconds && Went.Size() < 120.0 ? DeltaSeconds : 0.f;
		SwingWas[0] = SwingNow[0];
		SwingWas[1] = SwingNow[1];
		SwingNow[0] = Mid;
		SwingNow[1] = Far;
		if (Went.Size() > 1.5 && Went.Size() < 120.0) { TipWay = (TipWay * 0.4 + Went.GetSafeNormal()).GetSafeNormal(); }
		TipPlace = Far;
	}
	for (float Left = FMath::Min(DeltaSeconds, 0.05f); Left > 0.f; Left -= 1.f / 240.f)
	{
		const double Step = FMath::Min(Left, 1.f / 240.f);
		SwaySpeed = SwaySpeed - (Sway * 511.0 + SwaySpeed * 22.6) * Step;
		Sway = Sway + SwaySpeed * Step;
	}
	if (UArenaAnimInstance* Anim = Cast<UArenaAnimInstance>(Body->GetAnimInstance())) { Anim->Sway = Sway; }
}

// Vuruş rakibe yetişsin: gövde hazırlık boyunca silahın erişimine kadar öne atılır, toparlanırken yerine döner. Yalnız görüntüdür, kurallardaki yeri değişmez.
void AArenaFighter::Lunge(float DeltaSeconds, bool bFrozen)
{
	UArenaAnimInstance* Anim = Look && Readied < 4 ? Cast<UArenaAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (Anim) // vuruşların ölçüsü maç başında, kare başına bir tane alınır
	{
		const TCHAR* const Keys[] = { TEXT("Light1"), TEXT("Light2"), TEXT("Light3"), TEXT("Heavy") };
		const TObjectPtr<UAnimMontage>* Ready = Look->Moves.Find(Keys[Readied++]);
		if (Ready && *Ready) { Anim->StrikeOf(*Ready); }
	}
	const double Pace = DeltaSeconds * (bFrozen ? 0.05 : 1.0), Before = LungeBy;
	LungeLeft -= Pace;
	if (LungeLeft <= 0.0) { LungeBy *= FMath::Exp(-Pace * 8.0); return; }
	if (LungeIn <= 0.0) { return; } // değdi: toparlanana kadar yerinde kalır
	LungeIn -= Pace;
	const double Short = FoeGap - LungeReach + 9.0, Want = Short > 0.0 && Short < 95.0 ? Short * FMath::SmoothStep(0.0, 1.0, 1.0 - FMath::Max(0.0, LungeIn) / LungeTime) : 0.0; // uzaktaki rakibe boşuna atılmaz
	LungeBy = Before + FMath::Clamp(Want - Before, -Pace * 900.0, Pace * 900.0);
}

void AArenaFighter::Bleed(const FVector& Where, const FVector& Into, const FVector& Way, int32 Who, float Size)
{
	if (!Body || !Fx) { return; }
	FName Nearest(TEXT("spine_04"));
	double Best = 1.0e9;
	for (const TCHAR* Name : { TEXT("spine_02"), TEXT("spine_04"), TEXT("neck_01"), TEXT("upperarm_l"), TEXT("upperarm_r"), TEXT("pelvis") })
	{
		const double Gap = FVector::Dist(Where, Body->GetSocketLocation(Name));
		if (Gap < Best) { Best = Gap; Nearest = Name; }
	}
	Fx->Smear(Body, Nearest, Who, Where, Into, Way, Size);
}

// Yaralı yüz oyundaki ten malzemesinin çocuğudur (Tools/film_al.py); bütün uzaklıkların ten yuvasına takılır.
void AArenaFighter::Wound()
{
	if (Face) { Face->bHurt = true; }
	USkeletalMeshComponent* Skin = Scar && Face ? Face->GetSkelMeshComponent() : nullptr;
	for (int32 Index = 0; Skin && Index < Skin->GetNumMaterials(); ++Index)
	{
		const UMaterialInterface* Now = Skin->GetMaterial(Index);
		if (Now && Now->GetName().Contains(TEXT("Face_Skin_Baked"))) { Skin->SetMaterial(Index, Scar); }
	}
}

void AArenaFighter::Sync(const Arena::FFighter& State, float DeltaSeconds, bool bFrozen, double Height, const FVector& Swept)
{
	const FVector Place = ToWorld(State.X, State.Z, Height);
	const float Yaw = static_cast<float>(FMath::RadiansToDegrees(FMath::Atan2(FMath::Cos(State.Face), FMath::Sin(State.Face))));
	const bool bSwept = Swept.Size2D() > 0.5;
	if (bSwept) { SweptWay = Swept; }
	SweptShare = FMath::FInterpTo(SweptShare, bSwept ? 1.f : 0.f, DeltaSeconds, bSwept ? 18.f : 8.f); // vuruş donarken bile başlar: çarpma anında tepki verir
	const FRotator Facing(0.f, Yaw, 0.f);
	if (SweptShare > 0.01f) // atın omzunda: ayakları yerden kesilir, başı gidişe yatar, göğsü yerinde kalır
	{
		const double Tilt = 48.0 * SweptShare;
		const FVector Ahead(FMath::Sin(State.Face), FMath::Cos(State.Face), 0), Aside(-Ahead.Y, Ahead.X, 0);
		SetActorLocationAndRotation(Place - SweptWay * (95.0 * FMath::Sin(FMath::DegreesToRadians(Tilt))) + FVector(0, 0, 52.0 * SweptShare), FRotator(-Tilt * FVector::DotProduct(Ahead, SweptWay), Yaw, Tilt * FVector::DotProduct(Aside, SweptWay)));
	}
	else { SetActorLocationAndRotation(Place + Shiver + Facing.RotateVector(FVector(LungeBy, 0, 0)), Facing); }
	Shiver = bFrozen ? -Shiver : FVector::ZeroVector;

	if (Musket) { Weapon->SetStaticMesh(IsAiming(State) ? Musket.Get() : Blade.Get()); } // aynı model yeniden verilirse iş yapmaz

	if (!Body)
	{
		PoseDummy(State, DeltaSeconds);
		return;
	}
	if (MountWarm > 0.f)
	{
		MountWarm -= DeltaSeconds;
		if (MountWarm <= 0.f) { Unmount(); }
	}
	Body->GlobalAnimRateScale = bFrozen ? 0.05f : 1.f;
	Recoil(DeltaSeconds);
	Lunge(DeltaSeconds, bFrozen);
	if (Whip) { Whip->Pace = Body->GlobalAnimRateScale; }
	if (bLashed && !Whip->IsOut())
	{
		bLashed = false;
		Offhand->SetStaticMesh(OffhandRest);
	}
	if (PaceLeft > 0.0)
	{
		PaceLeft -= DeltaSeconds * Body->GlobalAnimRateScale;
		if (PaceLeft <= 0.0 && Body->GetAnimInstance()) { Body->GetAnimInstance()->Montage_SetPlayRate(Paced, PaceRate); }
	}
	if (UArenaAnimInstance* Anim = Cast<UArenaAnimInstance>(Body->GetAnimInstance()))
	{
		const bool bWalking = State.State == Arena::EState::Idle || State.State == Arena::EState::Block;
		const FVector Velocity = bWalking && DeltaSeconds > UE_SMALL_NUMBER ? (Place - LastPlace) / DeltaSeconds : FVector::ZeroVector;
		Anim->ForwardSpeed = FMath::FInterpTo(Anim->ForwardSpeed, static_cast<float>(FVector::DotProduct(Velocity, GetActorForwardVector())), DeltaSeconds, 12.f);
		const double Spin = bWalking && DeltaSeconds > UE_SMALL_NUMBER ? FMath::UnwindDegrees(static_cast<double>(Yaw - LastYaw)) / DeltaSeconds : 0.0;
		const double Shuffle = Velocity.Size2D() < 30.0 && FMath::Abs(Spin) > 40.0 ? FMath::Clamp(Spin * 0.5, -110.0, 110.0) : 0.0; // olduğu yerde dönerken ayakları yerde kaymaz, adım atar
		Anim->RightSpeed = FMath::FInterpTo(Anim->RightSpeed, static_cast<float>(FVector::DotProduct(Velocity, GetActorRightVector()) + Shuffle), DeltaSeconds, 12.f);
		Anim->bBlocking = State.State == Arena::EState::Block;
		Anim->bStunned = State.State == Arena::EState::Stun;
	}
	LastPlace = Place;
	LastYaw = Yaw;
	SlideGround(GetWorld()->GetDeltaSeconds()); // oturma hareketi gerçek saatle akar: takılan karede kazan geride kalmasın
	PropLeft = FMath::Max(0.f, PropLeft - DeltaSeconds);
	if (bPropHeld && PropLeft <= 0.f && State.State == Arena::EState::Idle && State.State == LastState) { DropProps(); }
	if (State.State != LastState)
	{
		LastState = State.State;
		if (Face)
		{
			Face->SetMood(MoodOf(State.State));
			if (State.State != Arena::EState::Idle) { Face->Release(); }
		}
		UAnimMontage* Before = Lasting;
		Lasting = nullptr;
		if (State.State == Arena::EState::Stun) { PlayMove(TEXT("Stun"), 0, true); }
		else if (State.State == Arena::EState::Ko) { PlayMove(TEXT("Ko"), 0); }
		else if (State.State == Arena::EState::Win) { PlayMove(TEXT("Win"), 0); }
		else
		{
			if (Before && Body->GetAnimInstance()) { Body->GetAnimInstance()->Montage_Stop(0.25f, Before); }
			if (State.State == Arena::EState::Idle && PropLeft <= 0.05f) { DropProps(); } // karşılık verince durum hemen boşa düşer, kazan hareket bitene kadar elinde kalır
			return;
		}
		if (const TObjectPtr<UAnimMontage>* Found = Look ? Look->Moves.Find(State.State == Arena::EState::Stun ? TEXT("Stun") : State.State == Arena::EState::Ko ? TEXT("Ko") : TEXT("Win")) : nullptr) { Lasting = *Found; }
	}
}

// Montaj, hareketin çekirdekteki süresine sığacak hızda oynar. Süre 0 ise doğal hızında kalır.
void AArenaFighter::PlayMove(FName Key, double Duration, bool bLoop, double Strike, double Contact, float From)
{
	if (!Body || !Look) { return; }
	const TObjectPtr<UAnimMontage>* Found = Look->Moves.Find(Key);
	UAnimInstance* Anim = Body->GetAnimInstance();
	if (!Found || !*Found || !Anim) { return; }
	if (Lasting && Lasting != *Found) { Lasting = nullptr; LastState = Arena::EState::Idle; } // süren hâlin üstüne başka hareket bindi: hâl sürüyorsa Sync onu yeniden başlatır
	const double Length = (*Found)->GetPlayLength();
	UArenaAnimInstance* Own = Strike > 0.01 && Contact <= 0 ? Cast<UArenaAnimInstance>(Anim) : nullptr;
	const UArenaAnimInstance::FStrike Mark = Own ? Own->StrikeOf(*Found) : UArenaAnimInstance::FStrike();
	if (Own) { Contact = Mark.Share; }
	LungeReach = Mark.Reach;
	LungeIn = LungeTime = FMath::Max(0.01, Strike);
	LungeLeft = Mark.Reach > 0.0 ? Strike + (Duration - Strike) * 0.35 : 0.0;
	const bool bPaced = Strike > 0.01 && Duration > Strike + 0.01 && Contact > 0;
	const float Rate = static_cast<float>(bPaced ? Length * Contact / Strike : Duration > 0 ? Length / Duration : 1.0);
	Paced = *Found;
	PaceLeft = bPaced ? Strike : 0.0;
	PaceRate = bPaced ? static_cast<float>(Length * (1.0 - Contact) / (Duration - Strike)) : 1.f;
	if (From > 0.f) { Anim->Montage_PlayWithBlendIn(*Found, FAlphaBlendArgs(0.3f), Rate, EMontagePlayReturnType::MontageLength, From); }
	else if (Mark.Reach > 0.0) { Anim->Montage_PlayWithBlendIn(*Found, FAlphaBlendArgs(0.07f), Rate, EMontagePlayReturnType::MontageLength, 0.f); } // kısa hazırlıkta silah yetişsin
	else { Anim->Montage_Play(*Found, Rate); }
	if (Face && Look->Moods.Contains(Key)) { Face->HoldMood(Key, static_cast<float>(Duration > 0 ? Duration : Length)); }
	if (bLoop)
	{
		const FName Section = (*Found)->GetSectionName(0);
		Anim->Montage_SetNextSection(Section, Section, *Found);
	}
	const TObjectPtr<UStaticMesh>* Prop = Look->MoveProps.Find(Key);
	if (!Prop || Prop->Get() != Offhand->GetStaticMesh()) { LetGo(false); } // yeni hareket yarıda kesti
	Offhand->SetStaticMesh(Prop ? Prop->Get() : OffhandRest.Get());
	PropLeft = Prop ? static_cast<float>(Duration) : 0.f;
	bPropHeld = Prop && Duration > 0;
	HeldKey = Key;
	if (Whip)
	{
		const float* Crack = Look->LashCracks.Find(Key);
		bLashed = Crack != nullptr;
		Whip->Bold = Key == TEXT("Intro") || Key == TEXT("Select") ? 1.0 : 2.1;
		if (Crack) { Whip->Uncoil((Duration > 0 ? Duration : Length) - From, *Crack / Rate - From); }
		else { Whip->Coil(); }
	}
	const TObjectPtr<UStaticMesh>* Thing = Look->FloorProps.Find(Key);
	PutDown(Thing ? Thing->Get() : nullptr);
	Bring(Key);
}

// Hareketin eşyası elden çıkar: hareket bittiyse savrulur, yarıda kesildiyse olduğu yere düşer.
void AArenaFighter::LetGo(bool bThrown)
{
	const FVector* Way = bPropHeld && Fx ? Look->Tossed.Find(HeldKey) : nullptr;
	if (Way)
	{
		const TObjectPtr<USoundBase>* Clang = Look->Sounds.Find(TEXT("Floor"));
		const FVector Speed = bThrown ? GetActorForwardVector() * Way->X + GetActorRightVector() * Way->Y + FVector(0, 0, Way->Z) : GetActorForwardVector() * 60.0;
		Fx->Toss(Offhand, Speed, Clang && *Clang ? (*Clang)->GetFName() : FName(NAME_None));
	}
	bPropHeld = false;
}

void AArenaFighter::DropProps()
{
	LetGo(PropLeft <= 0.05f);
	Offhand->SetStaticMesh(OffhandRest);
	if (Whip) { Whip->Coil(); }
	bLashed = false;
	PutDown(nullptr);
}

bool AArenaFighter::Lash(const FVector& Target)
{
	if (Whip) { Whip->Reach(Target); }
	return Whip != nullptr;
}

UStaticMesh* AArenaFighter::Thrown(FName Key) const
{
	const TObjectPtr<UStaticMesh>* Found = Look && Body ? Look->Thrown.Find(Key) : nullptr;
	return Found ? Found->Get() : nullptr;
}

// Yalnız Key hareketinin yoldaşı görünür; binilen hayvanın sırtı eteği taşır.
void AArenaFighter::Bring(FName Key)
{
	if (Mates.Num() == 0) { return; }
	const FArenaMate* Now = Look->Mates.Find(Key);
	USkeletalMeshComponent* Beast = nullptr;
	for (const TPair<FName, TObjectPtr<AActor>>& Mate : Mates)
	{
		if (!Mate.Value) { continue; }
		const bool bHere = Mate.Key == Key;
		Mate.Value->SetActorHiddenInGame(!bHere);
		Mate.Value->SetActorRelativeLocation(FVector::ZeroVector);
		if (bHere) { Beast = Mate.Value->FindComponentByClass<USkeletalMeshComponent>(); }
	}
	if (Beast && Now && Now->Clip) { Beast->PlayAnimation(Now->Clip, false); }
	if (Robe)
	{
		const double Saddle = Now ? Now->Saddle : 0.0;
		if ((Saddle > 0.0) != (Robe->SaddleRadius > 0.0)) { Robe->Settle(); }
		Robe->SaddleRadius = Saddle;
		Robe->SaddleDrop = Now ? Now->Drop : 0.0;
		if (Seated)
		{
			const bool bSeated = Now && Now->Wear;
			Seated->SetVisibility(bSeated);
			Robe->GetSkelMeshComponent()->SetVisibility(!bSeated);
		}
	}
	if (!Now) { return; }
	const auto Pose = [](USkeletalMeshComponent* Part, int32 Times, float Step) // kamera bu karede kesilir: duruş sonraki kareyi beklemez, etek yerleşmiş başlar
	{
		if (!Part) { return; }
		Part->HandleExistingParallelEvaluationTask(true, true);
		for (int32 Turn = 0; Turn < Times; ++Turn) { Part->TickAnimation(Step, false); }
		Part->RefreshBoneTransforms();
	};
	Pose(Beast, 1, 0.f);
	Pose(Body, 1, 0.f);
	Pose(Face ? Face->GetSkelMeshComponent() : nullptr, 1, 0.f);
	Pose(Robe ? Robe->GetSkelMeshComponent() : nullptr, 45, 1.f / 60.f);
}

double AArenaFighter::HeadHeight() const { return Body ? Body->GetSocketLocation(TEXT("head")).Z - GetActorLocation().Z : 165.0; }

float AArenaFighter::IntroSeconds() const { return Look && Body ? Look->IntroShot.Seconds : 0.f; }

float AArenaFighter::IntroTitle() const { return Look && Body ? Look->IntroShot.Title : 0.f; }

void AArenaFighter::IntroView(double Time, FVector& Place, FVector& Target) const
{
	const FArenaShot& Shot = Look->IntroShot;
	const double Share = FMath::Clamp((Time - Shot.Hold) / FMath::Max(0.1, static_cast<double>(Shot.Seconds - Shot.Hold) - 0.4), 0.0, 1.0), Ease = Share * Share * (3.0 - 2.0 * Share);
	const FVector From = Shot.From + (Shot.To - Shot.From) * Ease, Aim = Shot.LookFrom + (Shot.LookTo - Shot.LookFrom) * Ease;
	Place = GetActorLocation() + GetActorForwardVector() * From.X + GetActorRightVector() * From.Y + FVector(0, 0, From.Z);
	Target = GetActorLocation() + GetActorForwardVector() * Aim.X + GetActorRightVector() * Aim.Y + FVector(0, 0, Aim.Z);
}

bool AArenaFighter::IntroStep(double Before, double Now) const
{
	const FArenaMate* Mate = Look && Body ? Look->Mates.Find(TEXT("Intro")) : nullptr;
	if (!Mate) { return false; }
	for (const float Moment : Mate->Steps) { if (Before < Moment && Now >= Moment) { return true; } }
	return false;
}

void AArenaFighter::EndIntro()
{
	if (!Mates.Contains(TEXT("Intro")) || !Body || !Body->GetAnimInstance()) { return; }
	if (const TObjectPtr<UAnimMontage>* Found = Look->Moves.Find(TEXT("Intro"))) { Body->GetAnimInstance()->Montage_Stop(0.f, *Found); }
	if (Face) { Face->Release(); }
	Bring(NAME_None);
	DropProps();
}

void AArenaFighter::Ride(const FVector& Where, double Yaw, double Gait, double Rearing)
{
	const bool bFar = FVector::Dist(Where, Mount->GetActorLocation()) > 200.0; // yeni ortaya çıktı: aradaki yol hareket bulanıklığına girmesin
	Mount->SetActorLocationAndRotation(Where, FRotator(0.0, Yaw + Look->MeshYaw, 0.0), false, nullptr, bFar ? ETeleportType::TeleportPhysics : ETeleportType::None);
	Mount->SetActorHiddenInGame(false);
	MountBody->SetComponentTickEnabled(true);
	MountWarm = 0.f;
	UAnimSequencerInstance* Anim = Cast<UAnimSequencerInstance>(MountBody->GetAnimInstance());
	if (!Anim) { return; }
	const FArenaMate& Kit = Look->Mates[ChargeKey];
	const double Loop = FMath::Max(0.05, static_cast<double>(Kit.Clip->GetPlayLength()));
	const float Up = Kit.End ? static_cast<float>(FMath::Clamp(Rearing / 0.12, 0.0, 1.0)) : 0.f; // dörtnaldan şaha kalkışa geçiş
	Anim->UpdateAnimTrack(Kit.Clip, 0, static_cast<float>(FMath::Frac(Gait / Loop) * Loop), 1.f - Up, false);
	if (Kit.End) { Anim->UpdateAnimTrack(Kit.End, 1, static_cast<float>(FMath::Clamp(Rearing, 0.0, MountEnd())), Up, false); }
}

void AArenaFighter::Unmount()
{
	Mount->SetActorLocationAndRotation(FVector(0.0, 0.0, -MateDepth), FRotator::ZeroRotator);
	Mount->SetActorHiddenInGame(true);
	MountBody->SetComponentTickEnabled(false);
}

int32 AArenaFighter::MountStep(double Before, double Now) const
{
	const FArenaMate& Kit = Look->Mates[ChargeKey];
	const double Loop = FMath::Max(0.05, static_cast<double>(Kit.Clip->GetPlayLength()));
	for (int32 Index = 0; Index < Kit.Steps.Num(); ++Index)
	{
		if (FMath::FloorToInt32((Now - Kit.Steps[Index]) / Loop) > FMath::FloorToInt32((Before - Kit.Steps[Index]) / Loop)) { return Index; }
	}
	return INDEX_NONE;
}

double AArenaFighter::MountEnd() const
{
	const UAnimSequence* Clip = Look->Mates[ChargeKey].End;
	return Clip ? Clip->GetPlayLength() : 0.0;
}

void AArenaFighter::PutDown(UStaticMesh* Thing)
{
	const bool bNew = Thing && Thing != Ground->GetStaticMesh();
	Ground->SetStaticMesh(Thing);
	const FBoxSphereBounds Size = Thing ? Thing->GetBounds() : FBoxSphereBounds(FVector::ZeroVector, FVector::ZeroVector, 0.0);
	GroundPlace = FVector(Size.Origin.X, Size.Origin.Y, 0.0);
	if (bNew) { GroundAge = 0.f; SlideGround(0.f); }
	if (!Robe) { return; }
	Robe->SeatRadius = Thing ? FMath::Min(Size.BoxExtent.X, Size.BoxExtent.Y) : 0.0;
	Robe->SeatHeight = Size.Origin.Z + Size.BoxExtent.Z;
}

// Yerdeki eşya arkadan kayarak gelir, tam oturulacağı anda ayakların dibinde durur. Öndeki taş ise yerden yükselir, kılıç saplanınca (Art/moves_attila.py, win) sesi çıkar.
void AArenaFighter::SlideGround(float DeltaSeconds)
{
	const bool bStone = GroundPlace.X > 0.0;
	const float Come = 0.12f, Stop = bStone ? 0.84f : 0.62f, Rest = bStone ? 0.55f : Stop;
	if (!Ground->GetStaticMesh() || GroundAge > Stop) { return; }
	GroundAge += DeltaSeconds;
	const double Left = 1.0 - FMath::Clamp((GroundAge - Come) / (Rest - Come), 0.0, 1.0);
	const FVector Away = bStone ? FVector(0.0, 0.0, -34.0 * Left * Left) : FVector(-430.0 * Left * Left, 0.0, 0.0);
	Ground->SetRelativeLocation(Away);
	Ground->SetRelativeRotation(FRotator(0.0, bStone ? 0.0 : 40.0 * Left * Left, 0.0)); // dönerek durur
	if (Robe) { Robe->SeatPlace = FRotator(0.f, -Look->MeshYaw, 0.f).RotateVector(Away + GroundPlace); }
	if (GroundAge <= Stop) { return; }
	PlayCue(TEXT("Floor"), GetActorLocation());
	if (bStone && Fx) { Fx->Dust(GetActorTransform().TransformPosition(GroundPlace + FVector(0.0, 0.0, 24.0)), FLinearColor(0.30f, 0.28f, 0.25f), 9, 190.f); }
}

bool AArenaFighter::PlayCue(FName Key, const FVector& Where)
{
	if (!Look) { return false; }
	bool bPlayed = false;
	if (const TObjectPtr<USoundBase>* Sound = Look->Sounds.Find(Key); Sound && *Sound)
	{
		if (Fx) { Fx->Emit(*Sound, Where); }
		bPlayed = true;
	}
	if (const TObjectPtr<UNiagaraSystem>* Effect = Look->Effects.Find(Key); Effect && *Effect)
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, *Effect, Where, GetActorRotation());
	}
	return bPlayed;
}
