#include "ArenaSet.h"
#include "ArenaAssets.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Level.h"
#include "Engine/LevelStreamingDynamic.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Math/RandomStream.h"
#include "Misc/PackageName.h"
#include "UObject/ConstructorHelpers.h"

AArenaSet::AArenaSet()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeAsset(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderAsset(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeAsset(TEXT("/Engine/BasicShapes/Cone.Cone"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereAsset(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> MaterialAsset(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	Cube = CubeAsset.Object;
	Cylinder = CylinderAsset.Object;
	Cone = ConeAsset.Object;
	Sphere = SphereAsset.Object;
	BaseMaterial = MaterialAsset.Object;

	Model = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Model"));
	Loose = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Loose"));
	for (UStaticMeshComponent* Part : { Model.Get(), Loose.Get() })
	{
		Part->SetupAttachment(RootComponent);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}

	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"));
	Sun->SetupAttachment(RootComponent);
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->SetVolumetricScatteringIntensity(3.f);
	Sun->SetAtmosphereSunLight(true);
	Air = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Air"));
	Air->SetupAttachment(RootComponent);
	Sky = CreateDefaultSubobject<USkyLightComponent>(TEXT("Sky"));
	Sky->SetupAttachment(RootComponent);
	Sky->SetMobility(EComponentMobility::Movable);
	Sky->bRealTimeCapture = true;
	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Fog"));
	Fog->SetupAttachment(RootComponent);
	Fog->SetFogHeightFalloff(0.3f);
	Fog->SetVolumetricFog(true);
	Fog->SetVolumetricFogScatteringDistribution(0.5f);
}

const TCHAR* AArenaSet::PlaceName(int32 Index)
{
	switch (static_cast<EArenaPlace>(Index))
	{
	case EArenaPlace::Galata: return TEXT("Galata Kulesi");
	case EArenaPlace::GrandBazaar: return TEXT("Kapalıçarşı");
	case EArenaPlace::Travertines: return TEXT("Travertenler");
	default: return TEXT("Fatih Sultan Mehmet Köprüsü");
	}
}

UInstancedStaticMeshComponent* AArenaSet::Group(UStaticMesh* Shape, const FLinearColor& Color)
{
	UInstancedStaticMeshComponent* Made = NewObject<UInstancedStaticMeshComponent>(this);
	Made->SetupAttachment(RootComponent);
	Made->SetMobility(EComponentMobility::Movable);
	Made->SetStaticMesh(Shape);
	Made->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	UMaterialInstanceDynamic* Paint = UMaterialInstanceDynamic::Create(BaseMaterial, this);
	Paint->SetVectorParameterValue(TEXT("Color"), Color);
	Made->SetMaterial(0, Paint);
	Made->RegisterComponent();
	Groups.Add(Made);
	return Made;
}

UInstancedStaticMeshComponent* AArenaSet::Dressing(UStaticMesh* Shape)
{
	UInstancedStaticMeshComponent* Made = Group(Shape, FLinearColor::White);
	Made->EmptyOverrideMaterials(); // modelin kendi dokuları görünsün
	return Made;
}

void AArenaSet::Box(UInstancedStaticMeshComponent* To, const FVector& Center, const FVector& Size, const FRotator& Turn)
{
	To->AddInstance(FTransform(Turn, Center, Size / 100.0));
}

void AArenaSet::Post(UInstancedStaticMeshComponent* To, const FVector& Base, double Radius, double Height)
{
	To->AddInstance(FTransform(FRotator::ZeroRotator, Base + FVector(0, 0, Height * 0.5), FVector(Radius / 50.0, Radius / 50.0, Height / 100.0)));
}

void AArenaSet::Rod(UInstancedStaticMeshComponent* To, const FVector& From, const FVector& Until, double Radius)
{
	const FVector Along = Until - From;
	const FRotator Aim = Along.Rotation(); // X ekseni boyunca uzanan kutu
	Box(To, (From + Until) * 0.5, FVector(Along.Size(), Radius * 2.0, Radius * 2.0), Aim);
}

void AArenaSet::Lamp(const FVector& Where, const FLinearColor& Color, float Candela, float Reach, bool bShadow)
{
	UPointLightComponent* Made = NewObject<UPointLightComponent>(this);
	Made->SetupAttachment(RootComponent);
	Made->SetMobility(EComponentMobility::Movable);
	Made->SetRelativeLocation(Where);
	Made->SetIntensityUnits(ELightUnits::Candelas);
	Made->SetIntensity(Candela);
	Made->SetLightColor(Color);
	Made->SetAttenuationRadius(Reach);
	Made->SetSourceRadius(12.f);
	Made->SetVolumetricScatteringIntensity(1.5f);
	Made->SetCastShadows(bShadow);
	Made->RegisterComponent();
	Lamps.Add(Made);
	Power.Add(Candela);
}

void AArenaSet::Light(const FRotator& Turn, float Lux, const FLinearColor& Color, float SkyPower, float FogDensity)
{
	SunPower = Lux;
	SkyLevel = SkyPower;
	Sun->SetRelativeRotation(Turn);
	Sun->SetIntensity(Lux);
	Sun->SetLightColor(Color);
	Sky->SetIntensity(SkyPower);
	Fog->SetFogDensity(FogDensity);
}

bool AArenaSet::ShowModel(const FString& Name)
{
	UStaticMesh* Found = LoadArena<UStaticMesh>(TEXT("Places"), Name);
	Model->SetStaticMesh(Found);
	Loose->SetStaticMesh(Found ? LoadArena<UStaticMesh>(TEXT("Places"), Name + TEXT("Shutters")) : nullptr);
	return Found != nullptr;
}

bool AArenaSet::ShowLevel(const FString& Name)
{
	const FString Path = TEXT("/Game/Arena/Maps/") + Name;
	if (!FPackageName::DoesPackageExist(Path)) { return false; }
	bool bFound = false;
	Scene = ULevelStreamingDynamic::LoadLevelInstance(this, Path, FVector::ZeroVector, FRotator::ZeroRotator, bFound);
	if (!bFound) { Scene = nullptr; return false; }
	Scene->bShouldBlockOnLoad = true;
	for (USceneComponent* Own : TArray<USceneComponent*>{ Sun.Get(), Sky.Get(), Fog.Get(), Air.Get() }) { Own->SetVisibility(false); } // ışık seviyenin kendisinden gelir
	return true;
}

// Seviye görününce ışıklarını, kepenklerini ve gökyüzünü bir kez toplar.
void AArenaSet::MeetLevel()
{
	bSceneReady = true;
	for (AActor* Actor : Scene->GetLoadedLevel()->Actors)
	{
		if (!Actor) { continue; }
		TInlineComponentArray<ULightComponentBase*> Lights(Actor);
		for (ULightComponentBase* Light : Lights) { SceneLights.Add(Light); ScenePower.Add(Light->Intensity); }
		if (UExponentialHeightFogComponent* Haze = Actor->FindComponentByClass<UExponentialHeightFogComponent>())
		{
			SceneFog = Haze;
			SceneHaze[0] = Haze->FogInscatteringLuminance;
			SceneHaze[1] = Haze->DirectionalInscatteringLuminance;
		}
		if (UStaticMeshComponent* Part = Actor->FindComponentByClass<UStaticMeshComponent>())
		{
			if (Actor->ActorHasTag(TEXT("Loose"))) { SceneLoose.Add(Part); }
			if (Actor->ActorHasTag(TEXT("Sky"))) { SceneSky = Part->CreateDynamicMaterialInstance(0); }
		}
	}
}

FVector AArenaSet::Sunward() const
{
	const USceneComponent* Lit = Sun;
	for (ULightComponentBase* Own : SceneLights) { if (Cast<UDirectionalLightComponent>(Own)) { Lit = Own; } }
	return (-Lit->GetForwardVector()).GetSafeNormal2D();
}

void AArenaSet::MoveLevel()
{
	if (Shiver > 0.f || bSceneShook)
	{
		bSceneShook = Shiver > 0.f;
		for (int32 Index = 0; Index < SceneLoose.Num(); ++Index) { SceneLoose[Index]->SetRelativeRotation(FRotator(0.0, 0.07 * Shiver * FMath::Sin(Clock * 95.0 + Index), 0.0)); }
	}
	if (Dark == SceneDark) { return; }
	SceneDark = Dark;
	const float Left = 1.f - 0.9f * Dark;
	for (int32 Index = 0; Index < SceneLights.Num(); ++Index)
	{
		if (USkyLightComponent* Dome = Cast<USkyLightComponent>(SceneLights[Index])) { Dome->SetIntensity(ScenePower[Index] * Left); }
		else if (ULightComponent* Lit = Cast<ULightComponent>(SceneLights[Index])) { Lit->SetIntensity(ScenePower[Index] * Left); }
	}
	if (SceneSky) { SceneSky->SetScalarParameterValue(TEXT("Dim"), Left); }
	if (SceneFog)
	{
		SceneFog->SetFogInscatteringColor(SceneHaze[0] * Left);
		SceneFog->SetDirectionalInscatteringColor(SceneHaze[1] * Left);
	}
}

// Hafif oynamış taş plakalar. Üst yüzleri sıfırı geçmez, ayaklar gömülmez.
void AArenaSet::Paving(const FLinearColor& Color, double Reach)
{
	FRandomStream Random(1348);
	UInstancedStaticMeshComponent* Stones = Group(Cube, Color);
	const int32 Rows = FMath::CeilToInt32(Reach / 92.0);
	for (int32 X = -Rows; X <= Rows; ++X)
	{
		for (int32 Y = -Rows; Y <= Rows; ++Y)
		{
			const FVector Center(X * 115.0 + (Y % 2 ? 50.0 : 0.0), Y * 92.0, -9.0 - Random.FRandRange(0.f, 2.f));
			if (Center.Size2D() < Reach) { Box(Stones, Center, FVector(111, 88, 14), FRotator(Random.FRandRange(-0.5f, 0.5f), Random.FRandRange(-1.f, 1.f), 0.f)); }
		}
	}
}

void AArenaSet::Build(EArenaPlace Which)
{
	for (UInstancedStaticMeshComponent* Old : Groups) { Old->DestroyComponent(); }
	for (UPointLightComponent* Old : Lamps) { Old->DestroyComponent(); }
	Groups.Reset();
	Lamps.Reset();
	Power.Reset();
	Flash = Shiver = Dark = 0.f;
	bThunder = false;
	Model->SetStaticMesh(nullptr);
	Loose->SetStaticMesh(nullptr);
	if (Scene) { Scene->SetIsRequestingUnloadAndRemoval(true); }
	Scene = nullptr;
	SceneSky = nullptr;
	SceneFog = nullptr;
	SceneLights.Reset();
	SceneLoose.Reset();
	ScenePower.Reset();
	bSceneReady = bSceneShook = false;
	SceneDark = 0.f;
	for (USceneComponent* Own : TArray<USceneComponent*>{ Sun.Get(), Sky.Get(), Fog.Get(), Air.Get() }) { Own->SetVisibility(true); }
	bStorm = Which == EArenaPlace::Bridge;
	switch (Which)
	{
	case EArenaPlace::Galata: BuildGalata(); break;
	case EArenaPlace::GrandBazaar: BuildBazaar(); break;
	case EArenaPlace::Travertines: BuildTravertines(); break;
	default: BuildBridge(); break;
	}
}

// Kule çapı 16,45 m, yüksekliği yaklaşık 63 m. Hazır seviye altın gün batımıdır; aşağısı onun yokluğunda kurulan gece taslağı.
void AArenaSet::BuildGalata()
{
	if (ShowLevel(TEXT("Galata"))) { return; }
	Light(FRotator(-38, 60, 0), 0.6f, FLinearColor(0.45f, 0.58f, 1.f), 0.35f, 0.03f);
	if (ShowModel(TEXT("Galata")))
	{
		for (int32 Index = 0; Index < 6; ++Index) // ışık fenerin hemen içinde durur ki feneri kendi gölgesini meydana düşürmesin
		{
			Lamp(FRotator(0, 30.0 + Index * 60.0, 0).RotateVector(FVector(1150, 0, 405)), FLinearColor(1.f, 0.6f, 0.24f), 90.f, 1900.f, Index % 2 == 0);
		}
		for (int32 Side = -1; Side <= 1; Side += 2)
		{
			Lamp(FVector(1330, Side * 210.0, 280), FLinearColor(1.f, 0.55f, 0.2f), 24.f, 900.f);
			Lamp(FVector(1610, Side * 880.0, 100), FLinearColor(1.f, 0.55f, 0.22f), 140.f, 2600.f);
		}
		return;
	}
	Box(Group(Cube, FLinearColor(0.04f, 0.04f, 0.045f)), FVector(0, 0, -45), FVector(9000, 9000, 40));
	Paving(FLinearColor(0.09f, 0.085f, 0.08f), 1900.0);

	const FVector Base(2350, 0, 0);
	UInstancedStaticMeshComponent* Stone = Group(Cylinder, FLinearColor(0.30f, 0.25f, 0.19f));
	UInstancedStaticMeshComponent* Trim = Group(Cylinder, FLinearColor(0.42f, 0.36f, 0.28f));
	Post(Trim, Base, 880, 130);
	Post(Stone, Base, 822, 3700);
	Post(Trim, Base + FVector(0, 0, 3700), 850, 60);
	Post(Stone, Base + FVector(0, 0, 3760), 815, 560);
	Post(Trim, Base + FVector(0, 0, 4320), 940, 50);
	Post(Stone, Base + FVector(0, 0, 4370), 720, 560);
	Post(Trim, Base + FVector(0, 0, 4930), 770, 40);
	Post(Group(Cone, FLinearColor(0.10f, 0.12f, 0.15f)), Base + FVector(0, 0, 4970), 775, 1200);
	Post(Group(Cylinder, FLinearColor(0.8f, 0.5f, 0.12f)), Base + FVector(0, 0, 6100), 9, 180);
	UInstancedStaticMeshComponent* Glow = Group(Cube, FLinearColor(1.f, 0.62f, 0.22f));
	UInstancedStaticMeshComponent* Pane = Group(Cube, FLinearColor(0.015f, 0.012f, 0.01f));
	for (int32 Index = 0; Index < 14; ++Index)
	{
		const FRotator Turn(0, 360.0 / 14 * Index, 0);
		Box(Glow, Base + Turn.RotateVector(FVector(815, 0, 4030)), FVector(24, 120, 300), Turn);
		Box(Glow, Base + Turn.RotateVector(FVector(720, 0, 4640)), FVector(24, 110, 280), Turn);
		for (int32 Floor = 0; Floor < 3; ++Floor) { if (Index % 2 == 0) { Box(Pane, Base + Turn.RotateVector(FVector(820, 0, 1150 + Floor * 850)), FVector(20, 60, 170), Turn); } }
	}
	Box(Pane, Base + FVector(-822, 0, 330), FVector(40, 200, 400));
	Box(Group(Cube, FLinearColor(0.42f, 0.36f, 0.28f)), Base + FVector(-835, 0, 560), FVector(60, 330, 60));

	// Meydanı çeviren eski apartmanlar
	FRandomStream Random(63);
	const FLinearColor Paints[] = { FLinearColor(0.30f, 0.20f, 0.13f), FLinearColor(0.22f, 0.20f, 0.18f), FLinearColor(0.28f, 0.12f, 0.09f) };
	UInstancedStaticMeshComponent* Walls[3];
	for (int32 Index = 0; Index < 3; ++Index) { Walls[Index] = Group(Cube, Paints[Index]); }
	UInstancedStaticMeshComponent* Shutter = Group(Cube, FLinearColor(0.10f, 0.13f, 0.14f));
	for (int32 Index = 0; Index < 11; ++Index)
	{
		const double Angle = 62.0 + Index * 23.6;
		const FRotator Turn(0, Angle, 0);
		const double Height = Random.FRandRange(1300.f, 1900.f), Out = 2050.0;
		const auto At = [&Turn](double Forward, double Side, double Up) { return Turn.RotateVector(FVector(Forward, Side, Up)); };
		Box(Walls[Index % 3], At(Out + 450, 0, Height * 0.5), FVector(900, 780, Height), Turn);
		Box(Walls[(Index + 1) % 3], At(Out - 25, 0, Height), FVector(110, 800, 45), Turn);
		Box(Shutter, At(Out - 6, 0, 160), FVector(30, 560, 300), Turn);
		for (double Up = 520; Up < Height - 200; Up += 340)
		{
			for (int32 Side = -1; Side <= 1; ++Side)
			{
				Box(Random.FRand() < 0.35f ? Glow : Pane, At(Out - 4, Side * 235.0, Up), FVector(24, 105, 180), Turn);
				Box(Walls[(Index + 1) % 3], At(Out - 14, Side * 235.0, Up - 104), FVector(44, 140, 20), Turn);
			}
		}
	}
	// Sokak lambaları
	UInstancedStaticMeshComponent* Iron = Group(Cylinder, FLinearColor(0.02f, 0.02f, 0.02f));
	UInstancedStaticMeshComponent* Bulb = Group(Sphere, FLinearColor(1.f, 0.75f, 0.35f));
	for (int32 Index = 0; Index < 6; ++Index)
	{
		const FVector Foot = FRotator(0, 30.0 + Index * 60.0, 0).RotateVector(FVector(1180, 0, 0));
		Post(Iron, Foot, 7, 390);
		Post(Iron, Foot, 17, 45);
		Bulb->AddInstance(FTransform(FRotator::ZeroRotator, Foot + FVector(0, 0, 410), FVector(0.42, 0.42, 0.5)));
		Lamp(Foot + FVector(0, 0, 400), FLinearColor(1.f, 0.6f, 0.24f), 90.f, 1700.f, Index % 2 == 0);
	}
	Lamp(FVector(1420, 0, 60), FLinearColor(1.f, 0.55f, 0.2f), 260.f, 3200.f);
}

// Sekizgen kavşak: eksenlerde dört tonozlu sokak, köşelerde dört dükkân.
void AArenaSet::BuildBazaar()
{
	Light(FRotator(-64, 25, 0), 1.2f, FLinearColor(0.55f, 0.66f, 1.f), 0.15f, 0.035f);
	Box(Group(Cube, FLinearColor(0.06f, 0.05f, 0.04f)), FVector(0, 0, -45), FVector(8000, 8000, 40));
	Paving(FLinearColor(0.16f, 0.13f, 0.10f), 3300.0);
	UInstancedStaticMeshComponent* Plaster = Group(Cube, FLinearColor(0.50f, 0.36f, 0.20f));
	UInstancedStaticMeshComponent* Red = Group(Cube, FLinearColor(0.34f, 0.05f, 0.035f));
	UInstancedStaticMeshComponent* Blue = Group(Cube, FLinearColor(0.03f, 0.13f, 0.24f));
	UInstancedStaticMeshComponent* Wood = Group(Cube, FLinearColor(0.12f, 0.055f, 0.025f));
	const FLinearColor Hues[] = { FLinearColor(1.f, 0.25f, 0.08f), FLinearColor(1.f, 0.62f, 0.12f), FLinearColor(0.08f, 0.75f, 0.70f), FLinearColor(0.85f, 0.12f, 0.35f) };
	UInstancedStaticMeshComponent* Glass[4];
	for (int32 Index = 0; Index < 4; ++Index) { Glass[Index] = Group(Sphere, Hues[Index]); }
	FRandomStream Random(1461);
	UStaticMesh* RugMesh = LoadArena<UStaticMesh>(TEXT("Props"), TEXT("Kilim"));
	UStaticMesh* TileMeshes[2] = { LoadArena<UStaticMesh>(TEXT("Props"), TEXT("IznikPanel")), LoadArena<UStaticMesh>(TEXT("Props"), TEXT("SeljukPanel")) };
	UInstancedStaticMeshComponent* Rugs = RugMesh ? Dressing(RugMesh) : nullptr;
	UInstancedStaticMeshComponent* Tiles[2] = { TileMeshes[0] ? Dressing(TileMeshes[0]) : nullptr, TileMeshes[1] ? Dressing(TileMeshes[1]) : nullptr };
	const FVector One(1, 1, 1);

	// Sivri kemer: ayaklar arasında, taş taş
	const auto Arch = [&](const FRotator& Turn, double Out, double Half, double Spring, double Rise)
	{
		constexpr int32 Stones = 15;
		for (int32 Index = 0; Index < Stones; ++Index)
		{
			const double T0 = Index * 2.0 / Stones - 1.0, T1 = (Index + 1) * 2.0 / Stones - 1.0;
			const auto Up = [&](double T) { return Spring + Rise * FMath::Pow(FMath::Max(0.0, 1.0 - FMath::Abs(T)), 0.62); };
			const FVector A(Out, T0 * Half, Up(T0)), B(Out, T1 * Half, Up(T1));
			const FVector Along = B - A;
			const double Roll = -FMath::RadiansToDegrees(FMath::Atan2(Along.Z, Along.Y));
			Box(Index % 2 ? Red : Blue, Turn.RotateVector((A + B) * 0.5), FVector(90, Along.Size() + 8.0, 62), FRotator(0.0, Turn.Yaw, Roll));
		}
	};
	for (int32 Index = 0; Index < 4; ++Index)
	{
		const FRotator Street(0, Index * 90.0, 0);
		const auto At = [&Street](double Forward, double Side, double Up) { return Street.RotateVector(FVector(Forward, Side, Up)); };
		for (int32 Bay = 0; Bay < 4; ++Bay) // sokak boyunca kemerler ve dükkânlar
		{
			const double Out = 1200.0 + Bay * 560.0;
			Arch(Street, Out, 400.0, 330.0, 270.0);
			Box(Plaster, At(Out + 280, 0, 640), FVector(560, 900, 60), Street);
			for (int32 Side = -1; Side <= 1; Side += 2)
			{
				Box(Plaster, At(Out, Side * 440.0, 310), FVector(130, 90, 620), Street);
				Box(Wood, At(Out + 280, Side * 520.0, 130), FVector(430, 110, 260), Street);
				Box(Plaster, At(Out + 280, Side * 640.0, 320), FVector(560, 60, 640), Street);
				for (int32 Item = 0; Item < 5; ++Item)
				{
					const double Place = Out + 110.0 + Item * 85.0;
					if (Rugs) { if (Item % 2 == 0) { Rugs->AddInstance(FTransform(FRotator(0, Street.Yaw - Side * 90.0, 0), At(Place, Side * 575.0, 300), FVector(1, 1.2, 1.2))); } }
					else { Box(Item % 2 ? Red : Blue, At(Place, Side * 555.0, 395), FVector(62, 22, 210), Street); }
					Glass[(Item + Bay) % 4]->AddInstance(FTransform(Street, At(Place, Side * 470.0, 285 + Random.FRandRange(0.f, 24.f)), FVector(0.3, 0.3, 0.36)));
				}
			}
			Lamp(At(Out + 280, 0, 430), Hues[(Index + Bay) % 4], 28.f, 900.f);
		}
		// Köşe dükkânı
		const FRotator Corner(0, 45.0 + Index * 90.0, 0);
		const auto Near = [&Corner](double Forward, double Side, double Up) { return Corner.RotateVector(FVector(Forward, Side, Up)); };
		Arch(Corner, 1190.0, 370.0, 330.0, 270.0);
		Box(Plaster, Near(1700, 0, 330), FVector(80, 900, 660), Corner);
		Box(Plaster, Near(1450, 0, 680), FVector(560, 880, 60), Corner);
		Box(Wood, Near(1330, 0, 50), FVector(120, 640, 100), Corner);
		for (int32 Side = -1; Side <= 1; Side += 2) { Box(Plaster, Near(1190, Side * 410.0, 310), FVector(140, 110, 620), Corner); }
		for (int32 Item = 0; Item < 8; ++Item)
		{
			Glass[Item % 4]->AddInstance(FTransform(Corner, Near(1340, -290.0 + Item * 83.0, 335 + (Item * 37) % 90), FVector(0.32, 0.32, 0.4)));
			if (!Rugs) { Box(Item % 2 ? Red : Blue, Near(1650, -300.0 + Item * 86.0, 300), FVector(14, 74, 300), Corner); }
		}
		const FRotator Inward(0, Corner.Yaw + 180.0, 0);
		if (UInstancedStaticMeshComponent* Panel = Tiles[Index % 2])
		{
			for (int32 Side = -1; Side <= 1; Side += 2) { Panel->AddInstance(FTransform(Inward, Near(1658, Side * 215.0, 115), One)); }
		}
		if (Rugs) // tezgâhın üstünde, çininin önünde asılı kilimler
		{
			for (int32 Side = -1; Side <= 1; Side += 2) { Rugs->AddInstance(FTransform(Inward, Near(1640, Side * 385.0, 170), One)); }
			Rugs->AddInstance(FTransform(Inward, Near(1640, 0, 170), One));
		}
		Lamp(Near(1330, 0, 300), Hues[(Index + 1) % 4], 60.f, 1300.f, true);
	}
	// Kavşağın üstünde pencereli sekizgen kasnak; ortası açık, ay ışığı oradan iner.
	for (int32 Index = 0; Index < 8; ++Index)
	{
		const FRotator Turn(0, Index * 45.0, 0);
		Box(Plaster, Turn.RotateVector(FVector(1200, 0, 690)), FVector(110, 1010, 130), Turn);
		Box(Red, Turn.RotateVector(FVector(1140, 0, 690)), FVector(24, 960, 40), Turn);
		for (int32 Side = -1; Side <= 1; ++Side) { Box(Plaster, Turn.RotateVector(FVector(1200, Side * 400.0, 850)), FVector(110, 190, 200), Turn); }
		Rod(Plaster, Turn.RotateVector(FVector(1200, 0, 960)), Turn.RotateVector(FVector(330, 0, 1330)), 26);
		Rod(Red, Turn.RotateVector(FVector(330, -137, 1330)), Turn.RotateVector(FVector(330, 137, 1330)), 24);
	}
}

// Pamukkale: gün batımında sığ sulu üst teras, aşağı inen beyaz basamaklar.
void AArenaSet::BuildTravertines()
{
	Light(FRotator(-9, 205, 0), 6.f, FLinearColor(1.f, 0.62f, 0.36f), 0.9f, 0.018f);
	UInstancedStaticMeshComponent* Chalk = Group(Cylinder, FLinearColor(0.86f, 0.82f, 0.76f));
	UInstancedStaticMeshComponent* Shade = Group(Cylinder, FLinearColor(0.66f, 0.58f, 0.50f));
	UInstancedStaticMeshComponent* Water = Group(Cylinder, FLinearColor(0.10f, 0.52f, 0.60f));
	FRandomStream Random(1988);
	const auto Layer = [&](const FVector& Top, double Radius, double Depth)
	{
		Post(Shade, Top - FVector(0, 0, Depth), Radius - 22.0, Depth - 34.0);
		Post(Chalk, Top - FVector(0, 0, 34), Radius, 30.0);
		Post(Water, Top - FVector(0, 0, 5), Radius - 34.0, 2.0);
	};
	// Kenarı girintili havuz: su üst üste binen dairelerin iç kenarlarını örter.
	const auto Pool = [&](const FVector& Top, double Radius, double Depth)
	{
		Layer(Top, Radius, Depth);
		const double First = Random.FRandRange(0.f, 60.f);
		for (int32 Index = 0; Index < 7; ++Index)
		{
			const double Size = Radius * Random.FRandRange(0.26f, 0.44f);
			Layer(Top + FRotator(0, First + Index * 51.4, 0).RotateVector(FVector(Radius - Size * 0.45, 0, 0)), Size, Depth);
		}
	};
	Pool(FVector::ZeroVector, 1250.0, 900.0);
	for (int32 Index = 0; Index < 9; ++Index) // zeminde iç içe sığ havuz kenarları; ayağa takılmayacak kadar alçak
	{
		const FVector Center = FRotator(0, Index * 137.5, 0).RotateVector(FVector(230.0 + Index * 92.0, 0, 0));
		const double Size = Random.FRandRange(150.f, 260.f);
		Post(Chalk, Center - FVector(0, 0, 4), Size, 2.0);
		Post(Water, Center - FVector(0, 0, 4), Size - Random.FRandRange(16.f, 34.f), 3.0);
	}
	for (int32 Step = 1; Step <= 6; ++Step) // ovaya inen teraslar
	{
		const int32 Count = 4 + Step * 2;
		for (int32 Index = 0; Index < Count; ++Index)
		{
			const double Angle = -80.0 + 160.0 * (Index + 0.5) / Count + Random.FRandRange(-3.f, 3.f);
			const double Out = 1150.0 + Step * 520.0;
			Pool(FRotator(0, Angle, 0).RotateVector(FVector(Out, 0, 0)) - FVector(0, 0, Step * 135.0 + Random.FRandRange(0.f, 40.f)), Random.FRandRange(430.f, 640.f), 900.0);
		}
	}
	for (int32 Step = 1; Step <= 4; ++Step) // arkada yükselen kireç yamaç
	{
		for (int32 Index = 0; Index < 8; ++Index)
		{
			const double Angle = 98.0 + 150.0 * Index / 7.0 + (Step % 2) * 11.0 + Random.FRandRange(-4.f, 4.f);
			Pool(FRotator(0, Angle, 0).RotateVector(FVector(1450.0 + Step * 500.0 + Random.FRandRange(-90.f, 90.f), 0, 0)) + FVector(0, 0, Step * 120.0 - 60.0 + Random.FRandRange(0.f, 85.f)), Random.FRandRange(430.f, 700.f), 900.0);
		}
	}
	// Uzak ova ve dağlar
	Box(Group(Cube, FLinearColor(0.16f, 0.17f, 0.10f)), FVector(30000, 0, -2100), FVector(80000, 160000, 100));
	UInstancedStaticMeshComponent* Hills = Group(Cone, FLinearColor(0.16f, 0.13f, 0.17f));
	for (int32 Index = 0; Index < 9; ++Index) { Post(Hills, FVector(52000 + Random.FRandRange(0.f, 9000.f), -56000.0 + Index * 14000.0, -2100), Random.FRandRange(11000.f, 17000.f), Random.FRandRange(4200.f, 8200.f)); }
}

// Köprü açıklığı 1090 m, tabliye genişliği 39,4 m, denizden yüksekliği 64 m. Dövüş açıklığın ortasında.
void AArenaSet::BuildBridge()
{
	Light(FRotator(-42, 150, 0), 0.5f, FLinearColor(0.48f, 0.58f, 0.85f), 0.3f, 0.02f);
	constexpr double Span = 54500.0, HalfWidth = 1970.0;
	Box(Group(Cube, FLinearColor(0.045f, 0.045f, 0.05f)), FVector(0, 0, -150), FVector(125000, HalfWidth * 2.0, 296));
	UInstancedStaticMeshComponent* Paint = Group(Cube, FLinearColor(0.75f, 0.75f, 0.70f));
	for (int32 Lane = -3; Lane <= 3; ++Lane)
	{
		if (Lane == 0) { continue; }
		for (int32 Dash = -40; Dash <= 40; ++Dash) { Box(Paint, FVector(Dash * 900.0, Lane * 370.0, -1.8), FVector(400, 15, 1.6)); }
	}
	UInstancedStaticMeshComponent* Steel = Group(Cube, FLinearColor(0.32f, 0.34f, 0.37f));
	UInstancedStaticMeshComponent* Cable = Group(Cube, FLinearColor(0.20f, 0.21f, 0.23f));
	UInstancedStaticMeshComponent* Beacon = Group(Sphere, FLinearColor(1.f, 0.05f, 0.03f));
	for (int32 Side = -1; Side <= 1; Side += 2)
	{
		const double Y = Side * 1700.0;
		const auto Height = [](double X) { return 330.0 + 4300.0 * FMath::Square(X / 54500.0); };
		Box(Steel, FVector(0, Side * (HalfWidth - 20.0), 95), FVector(125000, 12, 10));
		Box(Steel, FVector(0, Side * (HalfWidth - 20.0), 50), FVector(125000, 8, 8));
		Box(Steel, FVector(0, Side * 1560.0, 60), FVector(125000, 14, 32));
		for (int32 Index = -60; Index <= 60; ++Index) { Box(Steel, FVector(Index * 300.0, Side * (HalfWidth - 20.0), 48), FVector(12, 12, 96)); }
		constexpr int32 Pieces = 60;
		for (int32 Index = 0; Index < Pieces; ++Index)
		{
			const double A = -Span + 2.0 * Span * Index / Pieces, B = -Span + 2.0 * Span * (Index + 1) / Pieces;
			Rod(Cable, FVector(A, Y, Height(A)), FVector(B, Y, Height(B)), 38);
			Rod(Cable, FVector(A, Y, -10), FVector(A, Y, Height(A)), 6);
		}
		for (int32 End = -1; End <= 1; End += 2) // kule ayakları
		{
			Box(Steel, FVector(End * Span, Side * 1980.0, -850), FVector(500, 420, 11100));
			Beacon->AddInstance(FTransform(FRotator::ZeroRotator, FVector(End * Span, Side * 1980.0, 4760), FVector(1.6, 1.6, 1.6)));
		}
		for (int32 End = -1; End <= 1; End += 2) { Lamp(FVector(End * (Span - 3200.0), Side * 1100.0, 700), FLinearColor(0.55f, 0.68f, 1.f), 9000.f, 9000.f); } // kule projektörü
		for (int32 Index = -3; Index <= 3; ++Index) // yol aydınlatması
		{
			const FVector Foot(Index * 2400.0 + 1200.0, Side * 1610.0, 0);
			Box(Steel, Foot + FVector(0, 0, 500), FVector(16, 16, 1000));
			Box(Steel, Foot + FVector(0, -Side * 150.0, 1000), FVector(16, 320, 12));
			Lamp(Foot + FVector(0, -Side * 290.0, 975), FLinearColor(1.f, 0.72f, 0.42f), 420.f, 2900.f, Index == 0);
		}
	}
	for (int32 End = -1; End <= 1; End += 2)
	{
		Box(Steel, FVector(End * Span, 0, 4350), FVector(420, 3600, 420));
		Box(Steel, FVector(End * Span, 0, 1900), FVector(400, 3600, 360));
		Box(Steel, FVector(End * 6900.0, 0, 42), FVector(12000, 45, 84)); // orta refüj, dövüş alanında açık
	}
	// Boğaz, iki yaka ve şehir ışıkları
	Box(Group(Cube, FLinearColor(0.008f, 0.014f, 0.022f)), FVector(0, 0, -6450), FVector(400000, 400000, 100));
	UInstancedStaticMeshComponent* Shore = Group(Sphere, FLinearColor(0.018f, 0.022f, 0.018f));
	UInstancedStaticMeshComponent* City = Group(Sphere, FLinearColor(1.f, 0.62f, 0.25f));
	FRandomStream Random(1988);
	for (int32 End = -1; End <= 1; End += 2)
	{
		for (int32 Index = -5; Index <= 5; ++Index) { Shore->AddInstance(FTransform(FRotator::ZeroRotator, FVector(End * 78000.0, Index * 22000.0, -6700), FVector(420, 320, Random.FRandRange(110.f, 190.f)))); }
		for (int32 Index = 0; Index < 260; ++Index) { City->AddInstance(FTransform(FRotator::ZeroRotator, FVector(End * Random.FRandRange(56500.f, 60500.f), Random.FRandRange(-110000.f, 110000.f), Random.FRandRange(-6200.f, -2600.f)), FVector(1.7, 1.7, 1.7))); }
	}
}

void AArenaSet::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Clock += DeltaSeconds;
	for (int32 Index = 0; Index < Lamps.Num(); ++Index)
	{
		Lamps[Index]->SetIntensity((1.f - 0.92f * Dark) * Power[Index] * (1.f + 0.07f * FMath::PerlinNoise1D(Clock * 2.f + Index * 17.3f)));
	}
	Shiver = FMath::Max(0.f, Shiver - DeltaSeconds);
	if (Scene)
	{
		if (!bSceneReady && Scene->IsLevelVisible() && Scene->GetLoadedLevel()) { MeetLevel(); }
		if (bSceneReady) { MoveLevel(); }
		return;
	}
	Loose->SetRelativeRotation(FRotator(0.0, 0.07 * Shiver * FMath::Sin(Clock * 95.0), 0.0));
	Sky->SetIntensity(SkyLevel * (1.f - 0.85f * Dark));
	if (!bStorm) { Sun->SetIntensity(SunPower * (1.f - 0.9f * Dark)); }
	else
	{
		NextFlash -= DeltaSeconds;
		Flash = FMath::Max(0.f, Flash - DeltaSeconds * 3.5f);
		if (NextFlash <= 0.f) { Flash = 1.f; bThunder = true; NextFlash = 5.f + 7.f * FMath::FRand(); }
		Sun->SetIntensity(SunPower * (1.f - 0.9f * Dark) + 5.f * Flash * Flash);
	}
}
