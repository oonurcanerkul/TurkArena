#include "ArenaFx.h"
#include "ArenaAssets.h"
#include "ArenaOptions.h"
#include "Components/AudioComponent.h"
#include "Components/DecalComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundBase.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
constexpr int32 MostBits = 260;
constexpr int32 FloorStains = 48, BodyStains = 7; // yerde ve her dövüşçünün üstünde duran kan lekesi
float Between(float A, float B) { return A + (B - A) * FMath::FRand(); }

// Dövüşte çalınan her ses. Baştan yüklenmeyen ses ilk çalışında 0,1 saniye geç geliyordu (Tests/oyun/ses.ps1).
const TCHAR* const AllSounds[] = {
	TEXT("Light"), TEXT("Heavy"), TEXT("Dodge"), TEXT("Hit"), TEXT("HitHeavy"), TEXT("Block"), TEXT("Parry"), TEXT("Special"), TEXT("Ko"), TEXT("Crash"), TEXT("Slap"), TEXT("Musket"),
	TEXT("MenuGez"), TEXT("MenuSec"), TEXT("MenuMuzik"), TEXT("Savur"), TEXT("Vurgu"), TEXT("Dortnal"), TEXT("Ok"), TEXT("Kazan"), TEXT("Nal1"), TEXT("Nal2"), TEXT("Splash1"), TEXT("Splash2"), TEXT("Step1"), TEXT("Step2"), TEXT("Step3"), TEXT("Step4"),
	TEXT("Shutter"), TEXT("Gulls"), TEXT("Bell"), TEXT("Thunder"), TEXT("Davul"), TEXT("DavulTek"), TEXT("Mehter"), TEXT("Zafer"), TEXT("VoEndYeniceri"),
	TEXT("CrowdAww"), TEXT("CrowdAww2"), TEXT("CrowdCheer"), TEXT("CrowdCheer2"), TEXT("CrowdCheer3"), TEXT("CrowdGasp"), TEXT("CrowdGasp2"), TEXT("CrowdHail"), TEXT("CrowdHail2"),
	TEXT("CrowdOoh"), TEXT("CrowdOoh2"), TEXT("CrowdOoh3"), TEXT("CrowdStart"), TEXT("CrowdStart2"), TEXT("CrowdWin"), TEXT("AmbSeyirci"),
	TEXT("Light2"), TEXT("Light3"), TEXT("Light4"), TEXT("Heavy2"), TEXT("Heavy3"), TEXT("Savur2"), TEXT("Savur3"), TEXT("Parry2"), TEXT("Parry3"), TEXT("Parry4"), TEXT("Block2"), TEXT("Block3"), TEXT("Block4"),
	TEXT("LightTahta"), TEXT("LightTahta2"), TEXT("LightTahta3"), TEXT("HeavyTahta"), TEXT("HeavyTahta2"), TEXT("HeavyTahta3"), TEXT("SavurTahta"), TEXT("SavurTahta2"), TEXT("SavurTahta3"),
	TEXT("ParryTahta"), TEXT("ParryTahta2"), TEXT("ParryTahta3"), TEXT("BlockTahta"), TEXT("BlockTahta2"), TEXT("BlockTahta3"),
	TEXT("Hit2"), TEXT("Hit3"), TEXT("HitHeavy2"), TEXT("HitHeavy3"), TEXT("Kesik"), TEXT("Kesik2"), TEXT("Kesik3"), TEXT("Ok2"), TEXT("Ok3"), TEXT("OkGec"), TEXT("OkGec2"), TEXT("OkGec3"), TEXT("YayAt"), TEXT("YayAt2"),
	TEXT("Kalkan"), TEXT("Kalkan2"), TEXT("Kalkan3"), TEXT("Kalkan4"), TEXT("KalkanTahta"), TEXT("KalkanTahta2"), TEXT("KalkanTahta3"),
	TEXT("AciKeloglan"), TEXT("AciKeloglan2"), TEXT("AciKeloglan3"), TEXT("AciKeloglanAgir"), TEXT("AciKeloglanAgir2"), TEXT("AciHoca"), TEXT("AciHoca2"), TEXT("AciHoca3"), TEXT("AciHocaAgir"), TEXT("AciHocaAgir2"), TEXT("AciBattal"), TEXT("AciBattal2"), TEXT("AciBattal3"), TEXT("AciBattalAgir"), TEXT("AciBattalAgir2"), TEXT("AciAttila"), TEXT("AciAttila2"), TEXT("AciAttila3"), TEXT("AciAttilaAgir"), TEXT("AciAttilaAgir2"),
	TEXT("AnlatBasla1"), TEXT("AnlatBasla2"), TEXT("AnlatSiftah1"), TEXT("AnlatSiftah2"), TEXT("AnlatAgir1"), TEXT("AnlatAgir2"), TEXT("AnlatSeri1"), TEXT("AnlatSeri2"), TEXT("AnlatSavus1"), TEXT("AnlatSavus2"),
	TEXT("AnlatBosa1"), TEXT("AnlatBosa2"), TEXT("AnlatAzcan1"), TEXT("AnlatAzcan2"), TEXT("AnlatHazir1"), TEXT("AnlatHazir2"), TEXT("AnlatSerdi1"), TEXT("AnlatSerdi2"), TEXT("AnlatSerdi3"), TEXT("AnlatSerdi4"), TEXT("AnlatSerdi5"),
	TEXT("AnlatVakit1"), TEXT("AnlatBerabere1"), TEXT("AnlatKazandi1"), TEXT("AnlatKazandi2"), TEXT("AnlatKaybetti1"), TEXT("AnlatKaybetti2") };
}

AArenaFx::AArenaFx()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Ambience = CreateDefaultSubobject<UAudioComponent>(TEXT("Ambience"));
	Ambience->SetupAttachment(RootComponent);
	Ambience->bAllowSpatialization = false;
	Ambience->bAutoActivate = false;
	People = CreateDefaultSubobject<UAudioComponent>(TEXT("People"));
	People->SetupAttachment(RootComponent);
	People->bAllowSpatialization = false;
	People->bAutoActivate = false;
	Music = CreateDefaultSubobject<UAudioComponent>(TEXT("Music"));
	Music->SetupAttachment(RootComponent);
	Music->bAllowSpatialization = false;
	Music->bAutoActivate = false;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereAsset(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeAsset(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CardAsset(TEXT("/Engine/BasicShapes/Plane.Plane"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> MaterialAsset(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	Sphere = SphereAsset.Object;
	Cube = CubeAsset.Object;
	Card = CardAsset.Object;
	BaseMaterial = MaterialAsset.Object;
}

void AArenaFx::BeginPlay()
{
	Super::BeginPlay();
	Prepare();
}

// Su yüzeyleri baştan hazır bekler; dövüşün ortasında kurulup takılma yapmaz.
void AArenaFx::Prepare()
{
	for (const TCHAR* Name : AllSounds) { Sounds.Add(Name, LoadArena<USoundBase>(TEXT("Sounds"), Name)); }
	Cloud = LoadArena<UMaterialInterface>(TEXT("Scan"), TEXT("M_Puff"));
	Drop = LoadArena<UMaterialInterface>(TEXT("Scan"), TEXT("MI_arena_drop"));
	Gore = LoadArena<UMaterialInterface>(TEXT("Scan"), TEXT("M_Kan"));
	Spark = LoadArena<UMaterialInterface>(TEXT("Scan"), TEXT("M_Kivilcim"));
	Splat = LoadArena<UMaterialInterface>(TEXT("Scan"), TEXT("M_KanSicrama"));
	Trace = LoadArena<UMaterialInterface>(TEXT("Scan"), TEXT("M_Iz"));
	UMaterialInterface* Leak = LoadArena<UMaterialInterface>(TEXT("Scan"), TEXT("M_KanLeke"));
	for (int32 Index = 0; Leak && Index < FloorStains + BodyStains * 2; ++Index)
	{
		UDecalComponent* Mark = NewObject<UDecalComponent>(this);
		UMaterialInstanceDynamic* Ink = UMaterialInstanceDynamic::Create(Leak, this);
		Mark->SetupAttachment(RootComponent);
		Mark->DecalSize = FVector(1, 1, 1); // eni boyu ölçekten gelir
		Mark->SetDecalMaterial(Ink);
		Mark->SetFadeScreenSize(0.f);
		Mark->SetVisibility(false);
		Mark->RegisterComponent();
		Marks.Add(Mark);
		Inks.Add(Ink);
		Stains.Add(FStain());
	}
	UMaterialInterface* Water = LoadArena<UMaterialInterface>(TEXT("Scan"), TEXT("M_ArenaWater"));	UStaticMesh* Disc = Water ? Model(TEXT("WaterDisc")) : nullptr;
	if (!Disc) { return; }
	for (int32 Index = 0; Index < 4; ++Index)
	{
		UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(this);
		Piece->SetupAttachment(RootComponent);
		Piece->SetMobility(EComponentMobility::Movable);
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Piece->SetCastShadow(false);
		Piece->SetStaticMesh(Disc);
		UMaterialInstanceDynamic* Paint = UMaterialInstanceDynamic::Create(Water, this);
		Piece->SetMaterial(0, Paint);
		Piece->SetVisibility(false);
		Piece->RegisterComponent();
		Sheets.Add(Piece);
		Paints.Add(Paint);
		Waters.Add(FSheet());
	}
}

UStaticMesh* AArenaFx::Model(FName Name)
{
	if (const TObjectPtr<UStaticMesh>* Found = Models.Find(Name)) { return *Found; }
	UStaticMesh* Loaded = LoadArena<UStaticMesh>(TEXT("Props"), Name.ToString());
	Models.Add(Name, Loaded);
	return Loaded;
}

void AArenaFx::Sound(FName Key, const FVector& Where, float Volume, bool bExact)
{
	int32 Count = 1;
	const auto Other = [&Key](int32 Index) { return FName(*FString::Printf(TEXT("%s%d"), *Key.ToString(), Index)); };
	while (Count < 5 && Sounds.Contains(Other(Count + 1))) { ++Count; }
	if (Count > 1)
	{
		int32& Last = Kinds.FindOrAdd(Key);
		Last = (Last + 1 + FMath::Min(static_cast<int32>(FMath::FRand() * (Count - 1)), Count - 2)) % Count; // sıradaki hep öncekinden başka
		if (Last > 0) { Key = Other(Last + 1); }
	}
	TObjectPtr<USoundBase>* Found = Sounds.Find(Key);
	if (!Found) { Found = &Sounds.Add(Key, LoadArena<USoundBase>(TEXT("Sounds"), Key.ToString())); }
	UAudioComponent* Voice = Emit(*Found, Where, Volume, bExact ? 1.f : Between(0.94f, 1.06f));
	if (Voice && Key.ToString().StartsWith(TEXT("Crowd")))
	{
		Cheer = Voice;
		if (bTalking) { Voice->AdjustVolume(0.05f, 0.42f); }
	}
}

UAudioComponent* AArenaFx::Emit(USoundBase* Sound, const FVector& Where, float Volume, float Pitch)
{
	if (!Sound) { return nullptr; }
	Voices.RemoveAll([](const TObjectPtr<UAudioComponent>& Voice) { return !IsValid(Voice.Get()); }); // biten sesin bileşeni kendini yok eder
	UAudioComponent* Voice = UGameplayStatics::SpawnSoundAtLocation(this, Sound, Where, FRotator::ZeroRotator, Volume, Pitch);
	if (Voice) { Voices.Add(Voice); }
	return Voice;
}

bool AArenaFx::Shout(const TCHAR* What)
{
	TArray<FName> Lines;
	for (int32 Index = 1; Index < 9; ++Index)
	{
		const FName Key(*FString::Printf(TEXT("Anlat%s%d"), What, Index));
		const TObjectPtr<USoundBase>* Found = Sounds.Find(Key);
		if (Found && *Found) { Lines.Add(Key); }
	}
	FName& Last = LastLine.FindOrAdd(FName(What));
	if (Lines.Num() > 1) { Lines.RemoveAll([&Last](const FName& Key) { return Key == Last; }); } // aynı söz iki kez üst üste gelmez
	if (Lines.Num() == 0) { return false; }
	Last = Lines[FMath::Min(static_cast<int32>(FMath::FRand() * Lines.Num()), Lines.Num() - 1)];
	Solo(Sounds[Last], FVector(0, 0, 300));
	return true;
}

void AArenaFx::Solo(USoundBase* Sound, const FVector& Where)
{
	if (IsValid(Caller.Get())) { Caller->FadeOut(0.08f, 0.f); }
	Caller = Emit(Sound, Where);
}

void AArenaFx::Hush()
{
	for (const TObjectPtr<UAudioComponent>& Voice : Voices) { if (IsValid(Voice.Get())) { Voice->FadeOut(0.18f, 0.f); } }
	Voices.Reset();
}

void AArenaFx::Murmur(float Power)
{
	const bool bTalk = IsValid(Caller.Get()) && Caller->IsPlaying();
	if (bTalk != bTalking)
	{
		bTalking = bTalk;
		if (IsValid(Cheer.Get())) { Cheer->AdjustVolume(bTalk ? 0.12f : 0.6f, bTalk ? 0.42f : 1.f); }
	}
	if (FMath::Abs(Power - Crowded) < 0.01f) { return; }
	const TObjectPtr<USoundBase>* Loop = Sounds.Find(TEXT("AmbSeyirci"));
	if (!Loop || !*Loop) { return; }
	if (Crowded <= 0.f) { People->SetSound(*Loop); People->FadeIn(1.2f, Power); }
	else if (Power <= 0.f) { People->FadeOut(0.8f, 0.f); }
	else { People->AdjustVolume(1.2f, Power); }
	Crowded = Power;
}

void AArenaFx::Song(float Power)
{
	if (bTalking) { Power *= 0.55f; }
	if (FMath::Abs(Power - Sung) < 0.005f) { return; }
	const TObjectPtr<USoundBase>* Loop = Sounds.Find(TEXT("MenuMuzik"));
	if (!Loop || !*Loop) { return; }
	if (Sung <= 0.f) { Music->SetSound(*Loop); Music->FadeIn(1.5f, Power); }
	else if (Power <= 0.f) { Music->FadeOut(1.2f, 0.f); }
	else { Music->AdjustVolume(0.25f, Power); }
	Sung = Power;
}

void AArenaFx::Hold(bool bOn)
{
	People->SetPaused(bOn);
	for (const TObjectPtr<UAudioComponent>& Voice : Voices) { if (IsValid(Voice.Get())) { Voice->SetPaused(bOn); } }
}

void AArenaFx::Clear()
{
	for (const FBit& Bit : Bits)
	{
		Pool[Bit.Slot]->SetVisibility(false);
		Free.Add(Bit.Slot);
	}
	Bits.Reset();
	for (int32 Index = FloorStains; Index < Marks.Num(); ++Index) { Wipe(Index); } // dövüşçüler yenilendi, yerdeki kan kalır
	for (int32 Index = 0; Index < Waters.Num(); ++Index)
	{
		Waters[Index].bLive = false;
		Sheets[Index]->SetVisibility(false);
	}
}

void AArenaFx::Enter(EArenaPlace Which)
{
	Place = Which;
	Clear();
	Mop();
	const TCHAR* const Names[] = { TEXT("AmbGalata"), TEXT("AmbBazaar"), TEXT("AmbTravertines"), TEXT("AmbBridge") };
	Ambience->Stop();
	if (USoundBase* Loop = LoadArena<USoundBase>(TEXT("Sounds"), Names[static_cast<int32>(Which)]))
	{
		Ambience->SetSound(Loop);
		Ambience->Play();
	}
}

void AArenaFx::Add(const FBit& Bit, UStaticMesh* Shape, const FLinearColor* Color, UMaterialInterface* Skin)
{
	if (!Shape || Bits.Num() >= MostBits) { return; }
	FBit Made = Bit;
	if (Free.Num() > 0) { Made.Slot = Free.Pop(); }
	else
	{
		UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(this);
		Piece->SetupAttachment(RootComponent);
		Piece->SetMobility(EComponentMobility::Movable);
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Piece->RegisterComponent();
		Made.Slot = Pool.Num();
		Pool.Add(Piece);
	}
	UStaticMeshComponent* Piece = Pool[Made.Slot];
	Piece->EmptyOverrideMaterials();
	Piece->SetStaticMesh(Shape);
	Piece->SetCastShadow(Made.Shade <= 0.f && Made.Trail <= 0.f && !Made.bSplat);
	if (Skin)
	{
		Piece->SetMaterial(0, Skin);
		const FLinearColor Tone = Color ? *Color : FLinearColor::White;
		const float Data[] = { 0.f, Tone.R, Tone.G, Tone.B, FMath::FRand(), static_cast<float>(Made.Size.X * 100.0) };
		for (int32 Index = 0; Index < 6; ++Index) { Piece->SetCustomPrimitiveDataFloat(Index, Data[Index]); }
		for (int32 Index = 6; Made.bSplat && Index < 18; ++Index) { Piece->SetCustomPrimitiveDataFloat(Index, 0.f); } // havuzdan gelen parçada eski izin köşeleri kalmasın
	}
	else if (Color)
	{
		UMaterialInstanceDynamic* Paint = UMaterialInstanceDynamic::Create(BaseMaterial, this);
		Paint->SetVectorParameterValue(TEXT("Color"), *Color);
		Piece->SetMaterial(0, Paint);
	}
	Piece->SetWorldLocationAndRotation(Made.Place - Made.Turn.RotateVector(Made.Pivot), Made.Turn);
	Piece->SetWorldScale3D(Made.bSplat ? FVector(0.02, 0.02, 0.02) : Made.Size); // sıçrama kartını malzeme açar: hazır değilken levha gibi görünmesin
	Piece->SetBoundsScale(Made.bSplat ? 60.f : 1.f);
	Piece->SetVisibility(true);
	Bits.Add(Made);
}

void AArenaFx::Dust(const FVector& Where, const FLinearColor& Color, int32 Count, float Speed)
{
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FBit Bit;
		const double Angle = FMath::FRand() * 2.0 * UE_PI;
		Bit.Place = Where + FVector(FMath::Cos(Angle) * 12.0, FMath::Sin(Angle) * 12.0, Between(0.f, 25.f));
		Bit.Velocity = FVector(FMath::Cos(Angle), FMath::Sin(Angle), Between(0.3f, 1.1f)) * (Speed * Between(0.4f, 1.f));
		const double Size = Between(0.02f, 0.05f);
		Bit.Size = FVector(Size, Size, Size);
		Bit.Life = Between(0.5f, 1.1f);
		Bit.Gravity = 420.f;
		Bit.Drag = 1.6f;
		Add(Bit, Sphere, &Color);
	}
}

void AArenaFx::Puff(const FVector& Where, const FLinearColor& Color, int32 Count, float Speed, float Size)
{
	if (!Cloud) { Dust(Where, Color, Count * 2, Speed * 1.4f); return; }
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FBit Bit;
		const double Angle = (Index + FMath::FRand()) / Count * 2.0 * UE_PI;
		const FVector Way(FMath::Cos(Angle), FMath::Sin(Angle), 0);
		const double Wide = Size * Between(0.7f, 1.3f) / 100.0;
		Bit.Place = Where + Way * Between(4.f, 18.f) + FVector(0, 0, Wide * 30.0);
		Bit.Velocity = Way * (Speed * Between(0.35f, 1.f)) + FVector(0, 0, Speed * Between(0.05f, 0.35f));
		Bit.Size = FVector(Wide, Wide, Wide);
		Bit.Life = Between(0.8f, 1.5f);
		Bit.Drag = 3.2f;
		Bit.Shade = Between(0.30f, 0.52f);
		Bit.Swell = Between(2.2f, 3.2f);
		Add(Bit, Card, &Color, Cloud);
	}
}

void AArenaFx::Gust(const FVector& Where, float Reach)
{
	const FLinearColor Dusty(0.46f, 0.39f, 0.31f);
	if (!Cloud) { Ripple(Where, Reach, 0.5f); return; }
	constexpr int32 Count = 34;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FBit Bit;
		const double Angle = (Index + Between(-0.3f, 0.3f)) / Count * 2.0 * UE_PI;
		const FVector Way(FMath::Cos(Angle), FMath::Sin(Angle), 0);
		const double Wide = Between(0.26f, 0.46f);
		Bit.Place = Where + Way * 42.0 + FVector(0, 0, Between(10.f, 22.f));
		Bit.Drag = 3.4f;
		Bit.Velocity = Way * (Reach * Bit.Drag * Between(0.72f, 1.02f)) + FVector(0, 0, Between(14.f, 52.f)); // sürtünmeyle Reach dolayında durur
		Bit.Size = FVector(Wide, Wide, Wide);
		Bit.Life = Between(0.6f, 1.15f);
		Bit.Shade = Between(0.26f, 0.44f);
		Bit.Swell = Between(2.4f, 3.4f);
		Add(Bit, Card, &Dusty, Cloud);
	}
}

void AArenaFx::Splash(const FVector& Where, int32 Count, float Speed)
{
	const FLinearColor Blue(0.55f, 0.75f, 0.80f);
	if (!Drop) { Dust(Where, Blue, Count, Speed); return; }
	for (int32 Index = 0; Index < Count * 2; ++Index)
	{
		FBit Bit;
		const double Angle = FMath::FRand() * 2.0 * UE_PI, Size = Between(0.006f, 0.019f);
		const FVector Way(FMath::Cos(Angle), FMath::Sin(Angle), 0);
		Bit.Place = Where + Way * Between(2.f, 22.f) + FVector(0, 0, 3.0);
		Bit.Velocity = Way * (Speed * Between(0.12f, 0.55f)) + FVector(0, 0, Speed * Between(0.5f, 1.2f));
		Bit.Size = FVector(Size, Size, Size * Between(1.1f, 2.2f));
		Bit.Life = Between(0.5f, 1.05f);
		Bit.Gravity = 980.f;
		Bit.Floor = 1.0;
		Add(Bit, Sphere, nullptr, Drop);
	}
	if (!Cloud) { return; }
	const FLinearColor Spray(0.80f, 0.90f, 0.96f);
	for (int32 Index = 0; Index < 2 + Count / 8; ++Index) // ince serpinti: toz gibi yayılmaz, yükselip söner
	{
		FBit Bit;
		const double Angle = FMath::FRand() * 2.0 * UE_PI, Wide = Between(0.12f, 0.26f);
		Bit.Place = Where + FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0) * Between(2.f, 20.f) + FVector(0, 0, 8.0);
		Bit.Velocity = FVector(FMath::Cos(Angle) * 0.22, FMath::Sin(Angle) * 0.22, Between(0.35f, 0.75f)) * static_cast<double>(Speed);
		Bit.Size = FVector(Wide, Wide, Wide);
		Bit.Life = Between(0.32f, 0.62f);
		Bit.Gravity = 420.f;
		Bit.Drag = 1.6f;
		Bit.Shade = Between(0.10f, 0.20f);
		Bit.Swell = Between(1.7f, 2.4f);
		Add(Bit, Card, &Spray, Cloud);
	}
}

// ---------- kan ve kıvılcım

// Leke, 4x4 atlasın bir hücresidir: 0-5 düşen damla, 6-11 yönlü sıçrama, 12-15 serpinti (Art/kan.py).
UDecalComponent* AArenaFx::Stamp(int32 Index, int32 Cell, float Life)
{
	Stains[Index].Age = 0.f;
	Stains[Index].Life = Life;
	Inks[Index]->SetScalarParameterValue(TEXT("Cell"), static_cast<float>(Cell));
	Inks[Index]->SetScalarParameterValue(TEXT("Age"), 0.f);
	Inks[Index]->SetScalarParameterValue(TEXT("Alpha"), 1.f);
	Marks[Index]->SetVisibility(true);
	return Marks[Index];
}

void AArenaFx::Wipe(int32 Index)
{
	Stains[Index].Life = 0.f;
	Marks[Index]->SetVisibility(false);
}

void AArenaFx::Mop()
{
	for (int32 Index = 0; Index < Marks.Num(); ++Index) { Wipe(Index); }
	for (UMaterialInterface* Skin : { Gore.Get(), Spark.Get(), Splat.Get(), Trace.Get() }) // milim boyunda bir an çizilir: ilk vuruşta malzeme hazır olur
	{
		if (!Skin) { continue; }
		FBit Bit;
		Bit.Place = FVector(0, 0, 150);
		Bit.Size = FVector(0.001, 0.001, 0.001);
		Bit.Life = 4.f;
		Bit.bSplat = Skin == Splat || Skin == Trace;
		Add(Bit, Bit.bSplat ? Card : Skin == Spark ? Cube : Sphere, nullptr, Skin);
	}
}

void AArenaFx::Stain(const FVector& Where, const FVector& Way, float Size)
{
	if (Marks.Num() == 0) { return; }
	const int32 Index = NextStain;
	NextStain = (NextStain + 1) % FloorStains;
	const bool bLong = Way.Size2D() > 190.0; // yandan gelen damla yere kuyruklu yayılır
	const int32 Cell = FMath::Min(5, FMath::FloorToInt32(FMath::FRand() * 6.f)) + (bLong ? 6 : 0);
	UDecalComponent* Mark = Stamp(Index, Cell, Place == EArenaPlace::Travertines ? 3.f : 70.f); // travertende su alıp götürür
	Mark->SetWorldLocationAndRotation(FVector(Where.X, Where.Y, 0), FRotator(-90.0, bLong ? Way.Rotation().Yaw : Between(-180.f, 180.f), 0));
	Mark->SetWorldScale3D(FVector(9.0, Size, Size));
}

void AArenaFx::Smear(USkeletalMeshComponent* Body, FName Bone, int32 Who, const FVector& Where, const FVector& Into, const FVector& Way, float Size)
{
	if (!Body || Marks.Num() == 0 || ArenaOptions::BloodShare() <= 0.f) { return; }
	const int32 Slot = FMath::Clamp(Who, 0, 1), Index = FloorStains + Slot * BodyStains + NextSmear[Slot];
	NextSmear[Slot] = (NextSmear[Slot] + 1) % BodyStains;
	const double Yaw = Into.Rotation().Yaw;
	const FVector Aside = FRotator(0, Yaw, 0).RotateVector(FVector(0, 1, 0));
	const double Roll = FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(Way, Aside), Way.Z)); // leke kılıcın gittiği yöne uzar
	UDecalComponent* Mark = Stamp(Index, FMath::Min(5, FMath::FloorToInt32(FMath::FRand() * 6.f)) + 6, 1.0e6f);
	Mark->SetWorldLocationAndRotation(Where, FRotator(0, Yaw, Roll));
	Mark->SetWorldScale3D(FVector(13.0, Size, Size));
	Mark->AttachToComponent(Body, FAttachmentTransformRules::KeepWorldTransform, Bone);
}

void AArenaFx::Slash(const FVector (&Was)[2], const FVector (&Now)[2], float Power, float Step)
{
	if (!Trace) { return; }
	FBit Bit;
	Bit.Place = (Was[0] + Was[1] + Now[0] + Now[1]) * 0.25;
	Bit.Size = FVector(1, 1, 1);
	Bit.Life = 0.085f;
	Bit.bSplat = true;
	const int32 Before = Bits.Num();
	Add(Bit, Card, nullptr, Trace);
	if (Bits.Num() == Before) { return; } // havuz dolu
	UStaticMeshComponent* Piece = Pool[Bits[Before].Slot];
	Piece->SetBoundsScale(200.f);
	Piece->SetCustomPrimitiveDataFloat(1, Step / Bit.Life);
	Piece->SetCustomPrimitiveDataFloat(2, Power);
	const FVector Corners[] = { Was[0] - Bit.Place, Was[1] - Bit.Place, Now[0] - Bit.Place, Now[1] - Bit.Place };
	for (int32 Index = 0; Index < 4; ++Index)
	{
		Piece->SetCustomPrimitiveDataFloat(3 + Index * 4, static_cast<float>(Corners[Index].X));
		Piece->SetCustomPrimitiveDataFloat(4 + Index * 4, static_cast<float>(Corners[Index].Y));
		Piece->SetCustomPrimitiveDataFloat(5 + Index * 4, static_cast<float>(Corners[Index].Z));
	}
}

void AArenaFx::Blood(const FVector& Where, const FVector& Way, float Power, bool bBlunt)
{
	const float Much = ArenaOptions::BloodShare();
	if (Much <= 0.f || !Gore) { return; }
	const int32 Count = FMath::Max(2, FMath::RoundToInt32((9.f + 19.f * Power) * Much * (bBlunt ? 0.3f : 1.f)));
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FBit Bit;
		const bool bBack = Index % 4 == 3; // bir kısmı vurana doğru geri sıçrar
		const double Size = Between(0.005f, 0.013f) * (Index % 6 == 0 ? 1.6 : 1.0);
		const FVector Toward = (Way * (bBack ? -0.7 : 1.0) + FVector(Between(-0.55f, 0.55f), Between(-0.55f, 0.55f), Between(-0.35f, 0.7f))).GetSafeNormal();
		Bit.Place = Where + Toward * Between(1.f, 7.f);
		Bit.Velocity = Toward * (Between(130.f, 330.f + 270.f * Power) * (bBack ? 0.6 : 1.0)) + FVector(0, 0, Between(20.f, 120.f));
		Bit.Size = FVector(Size, Size, Size);
		Bit.Turn = Bit.Velocity.Rotation();
		Bit.Life = 1.8f;
		Bit.Gravity = 980.f;
		Bit.Drag = 0.5f;
		Bit.Floor = 0.6;
		Bit.Trail = Between(0.5f, 1.5f);
		Bit.bWet = true;
		Bit.bStain = FMath::FRand() < 0.42f;
		Add(Bit, Sphere, nullptr, Gore);
	}
	for (int32 Index = 0; !bBlunt && Splat && Index < (Power > 0.55f ? 2 : 1); ++Index) // yaradan çıkan ip ip kan
	{
		FBit Bit;
		const double Wide = (0.82 + 0.43 * Power) * (Index == 0 ? 1.0 : 0.72) * (0.75 + 0.25 * Much);
		const FVector Toward = (Way + (Index == 0 ? FVector::ZeroVector : FVector(Between(-0.6f, 0.6f), Between(-0.6f, 0.6f), Between(0.1f, 0.8f)))).GetSafeNormal();
		const FLinearColor Aim(static_cast<float>(Toward.X), static_cast<float>(Toward.Y), static_cast<float>(Toward.Z));
		Bit.Place = Where;
		Bit.Velocity = Toward * 40.0;
		Bit.Size = FVector(Wide, Wide, Wide);
		Bit.Life = Between(0.32f, 0.4f);
		Bit.bSplat = true;
		Add(Bit, Card, &Aim, Splat);
	}
	if (bBlunt || !Cloud) { return; }
	const FLinearColor Mist(0.15f, 0.004f, 0.004f);
	for (int32 Index = 0; Index < 3; ++Index)
	{
		FBit Bit;
		const double Wide = Between(0.08f, 0.15f) * (0.8 + 0.6 * Power);
		Bit.Place = Where + Way * Between(0.f, 9.f);
		Bit.Velocity = Way * Between(60.f, 200.f) + FVector(0, 0, Between(5.f, 45.f));
		Bit.Size = FVector(Wide, Wide, Wide);
		Bit.Life = Between(0.2f, 0.36f);
		Bit.Drag = 4.f;
		Bit.Shade = Between(0.34f, 0.55f) * FMath::Min(1.f, 0.5f + 0.5f * Much);
		Bit.Swell = Between(1.8f, 2.7f);
		Add(Bit, Card, &Mist, Cloud);
	}
}

void AArenaFx::Sparks(const FVector& Where, const FVector& Way, int32 Count, bool bWood)
{
	const FLinearColor Chip(0.34f, 0.21f, 0.10f);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FBit Bit;
		const FVector Toward = (Way + FVector(Between(-0.8f, 0.8f), Between(-0.8f, 0.8f), Between(-0.25f, 1.f))).GetSafeNormal();
		Bit.Place = Where;
		if (bWood) // kıymık
		{
			Bit.Velocity = Toward * Between(110.f, 330.f);
			Bit.Turn = FRotator(Between(-180.f, 180.f), Between(-180.f, 180.f), 0);
			Bit.Spin = FRotator(Between(-700.f, 700.f), Between(-700.f, 700.f), 0);
			Bit.Size = FVector(Between(0.012f, 0.04f), 0.008, 0.004);
			Bit.Life = Between(0.7f, 1.3f);
			Bit.Gravity = 900.f;
			Bit.Floor = 0.4;
			Add(Bit, Cube, &Chip);
			continue;
		}
		if (!Spark) { break; }
		const double Thin = Between(0.0018f, 0.0036f);
		Bit.Velocity = Toward * Between(260.f, 820.f);
		Bit.Turn = Bit.Velocity.Rotation();
		Bit.Size = FVector(0.022, Thin, Thin);
		Bit.Life = Between(0.12f, 0.38f);
		Bit.Gravity = 760.f;
		Bit.Drag = 2.2f;
		Bit.Floor = 0.6;
		Bit.Trail = 1.7f;
		Add(Bit, Cube, nullptr, Spark);
	}
}

void AArenaFx::Hurl(UStaticMesh* Shape, const FVector& From, const FVector& To, float Flight, FName Clang)
{
	FBit Bit;
	Bit.Place = From;
	Bit.Velocity = (To - From) / Flight;
	const FVector Way = Bit.Velocity.GetSafeNormal2D(), Aside(-Way.Y, Way.X, 0);
	Bit.Turn = Way.Rotation();
	Bit.Spin = FRotator(-620.0, 90.0, 140.0);
	Bit.Flight = Flight;
	Bit.After = Way * -Between(70.f, 120.f) + Aside * Between(-130.f, 130.f) + FVector(0, 0, 330.0);
	Bit.Clang = Clang;
	Bit.Life = 2.6f;
	Bit.Floor = 9.0;
	Add(Bit, Shape, nullptr);
}

void AArenaFx::Pierce(UStaticMesh* Shape, const FVector& Where, const FRotator& Turn, float Flight, float Rest, const FVector& Size)
{
	const FVector Shaft = Turn.RotateVector(FVector(0, 0, 1));
	FBit Bit;
	Bit.Size = Size;
	Bit.After = Where - Shaft * 5.0; // ucu gömülür
	Bit.Velocity = Shaft * -1500.0;
	Bit.Place = Bit.After - Bit.Velocity * Flight;
	Bit.Turn = Turn;
	Bit.Flight = Flight;
	Bit.Life = Flight + Rest;
	Bit.bStick = true;
	Bit.bRest = Flight <= 0.f;
	Add(Bit, Shape, nullptr);
	if (Bit.bRest) { Dust(Where, FLinearColor(0.30f, 0.26f, 0.21f), 3, 90.f); }
}

void AArenaFx::Toss(const UStaticMeshComponent* Held, const FVector& Velocity, FName Clang)
{
	UStaticMesh* Shape = Held ? Held->GetStaticMesh() : nullptr;
	if (!Shape) { return; }
	const FBoxSphereBounds Size = Shape->GetBounds();
	FBit Bit;
	Bit.Pivot = Size.Origin; // eşyanın sıfırı elin içindedir, havada kendi ortasında döner
	Bit.Turn = Held->GetComponentRotation();
	Bit.Place = Held->GetComponentLocation() + Bit.Turn.RotateVector(Size.Origin);
	Bit.Velocity = Velocity;
	Bit.Spin = FRotator(-260.0, 70.0, 110.0) * FMath::Clamp(Velocity.Size() / 300.0, 0.25, 1.0);
	Bit.Gravity = 980.f;
	Bit.Floor = FMath::Min(Size.BoxExtent.X, FMath::Min(Size.BoxExtent.Y, Size.BoxExtent.Z));
	Bit.Clang = Clang;
	Bit.Life = 2.4f;
	Add(Bit, Shape, nullptr);
}

// Aynı dalganın yüzeyi, yoksa boşta olan, o da yoksa en eskisi.
int32 AArenaFx::Take(int32 Id, const FVector& Where, double Reach)
{
	int32 Best = INDEX_NONE;
	for (int32 Index = 0; Index < Waters.Num(); ++Index)
	{
		if (Waters[Index].bLive && Waters[Index].Id == Id) { return Index; }
		if (Waters[Index].bLive && Waters[Index].bPond) { continue; }
		if (Best == INDEX_NONE || (Waters[Best].bLive && (!Waters[Index].bLive || Waters[Index].Age > Waters[Best].Age))) { Best = Index; }
	}
	if (Best == INDEX_NONE) { return Best; }
	FSheet& Water = Waters[Best];
	Water = FSheet();
	Water.Id = Id;
	Water.bLive = true;
	Water.Centre = FVector(Where.X, Where.Y, 0);
	Water.Reach = Reach;
	Sheets[Best]->SetWorldLocationAndRotation(Water.Centre, FRotator::ZeroRotator);
	Sheets[Best]->SetWorldScale3D(FVector((Reach + 60.0) / 100.0, (Reach + 60.0) / 100.0, 1.0));
	return Best;
}

bool AArenaFx::Wave(int32 Id, const FVector& Where, double Front, double Reach)
{
	const int32 Index = Take(Id, Where, Reach);
	if (Index == INDEX_NONE) { return false; }
	Waters[Index].Front = Front;
	Waters[Index].Idle = 0.f;
	return true;
}

bool AArenaFx::Pond(const FVector& Where, double Reach, const FVector& Bank, const FVector& Toward)
{
	const int32 Index = Take(-1, Where, Reach);
	if (Index == INDEX_NONE) { return false; }
	Waters[Index].bPond = true;
	Waters[Index].Bank = FVector(Toward.X, Toward.Y, FVector::DotProduct(Bank - Waters[Index].Centre, Toward));
	return true;
}

void AArenaFx::Stir(const FVector& Where, float Power)
{
	for (FSheet& Water : Waters)
	{
		if (!Water.bLive || !Water.bPond) { continue; }
		Water.Rings[Water.Next] = FVector(Where.X - Water.Centre.X, Where.Y - Water.Centre.Y, Power);
		Water.Since[Water.Next] = 0.f;
		Water.Next = (Water.Next + 1) % FSheet::Most;
	}
}

void AArenaFx::Flow(int32 Index, float Delta)
{
	FSheet& Water = Waters[Index];
	if (!Water.bLive) { return; }
	Water.Age += Delta;
	Water.Idle += Delta;
	double Level = 0.0, Crest = 0.0, Milk = 0.0, Deep = 0.0;
	if (Water.bPond)
	{
		Water.Front += Delta * FMath::Lerp(330.0, 620.0, FMath::Min(1.0, Water.Front / Water.Reach));
		const double Spread = FMath::Min(1.0, Water.Front / Water.Reach), Rise = FMath::Clamp(Water.Age / 2.2, 0.0, 1.0);
		Level = -2.0 + 4.6 * Rise * Rise * (3.0 - 2.0 * Rise);
		Crest = 7.5 * (1.0 - Spread);
		Milk = 0.55 * FMath::Clamp(1.0 - Water.Age / 2.6, 0.0, 1.0);
		const double Sunk = FMath::Clamp((Water.Age - 0.25) / 1.5, 0.0, 1.0);
		Deep = Sunk * Sunk * (3.0 - 2.0 * Sunk);
	}
	else
	{
		const double Left = FMath::Clamp(1.0 - Water.Front / Water.Reach, 0.0, 1.0), Gone = FMath::Clamp((Water.Idle - 0.03) / 0.95, 0.0, 1.0);
		if (Water.Idle > 0.03f) { Water.Front += Delta * 260.0 * (1.0 - Gone); }
		Level = 1.4 - 9.0 * Gone * Gone;
		Crest = (5.0 + 17.0 * Left) * FMath::Square(1.0 - Gone);
		Milk = 0.75 * (1.0 - Gone);
		if (Gone >= 1.0) { Water.bLive = false; }
	}
	Sheets[Index]->SetVisibility(Water.bLive);
	if (!Water.bLive) { return; }
	UMaterialInstanceDynamic* Paint = Paints[Index];
	Paint->SetVectorParameterValue(TEXT("Centre"), FLinearColor(static_cast<float>(Water.Centre.X), static_cast<float>(Water.Centre.Y), 0.f, 0.f));
	Paint->SetScalarParameterValue(TEXT("Front"), static_cast<float>(Water.Front));
	Paint->SetScalarParameterValue(TEXT("Reach"), static_cast<float>(Water.Reach));
	Paint->SetScalarParameterValue(TEXT("Level"), static_cast<float>(Level));
	Paint->SetScalarParameterValue(TEXT("Crest"), static_cast<float>(Crest));
	Paint->SetScalarParameterValue(TEXT("Milk"), static_cast<float>(Milk));
	Paint->SetScalarParameterValue(TEXT("Deep"), static_cast<float>(Deep));
	Paint->SetVectorParameterValue(TEXT("Bank"), FLinearColor(static_cast<float>(Water.Bank.X), static_cast<float>(Water.Bank.Y), static_cast<float>(Water.Bank.Z), Water.bPond ? 1.f : 0.f));
	const TCHAR* const Names[FSheet::Most] = { TEXT("Ring0"), TEXT("Ring1"), TEXT("Ring2"), TEXT("Ring3") };
	for (int32 Ring = 0; Ring < FSheet::Most; ++Ring)
	{
		Water.Since[Ring] = FMath::Min(9.f, Water.Since[Ring] + Delta);
		Paint->SetVectorParameterValue(Names[Ring], FLinearColor(static_cast<float>(Water.Rings[Ring].X), static_cast<float>(Water.Rings[Ring].Y), Water.Since[Ring], static_cast<float>(Water.Rings[Ring].Z)));
	}
}

void AArenaFx::Rubble(const FVector& Where, int32 Count, float Speed)
{
	UStaticMesh* Stone = Model(TEXT("Rubble"));
	const FLinearColor Grey(0.27f, 0.235f, 0.19f);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FBit Bit;
		const double Angle = FMath::FRand() * 2.0 * UE_PI;
		Bit.Place = Where + FVector(0, 0, Between(10.f, 120.f));
		Bit.Velocity = FVector(FMath::Cos(Angle), FMath::Sin(Angle), Between(0.5f, 1.4f)) * (Speed * Between(0.3f, 1.f));
		Bit.Spin = FRotator(Between(-400.f, 400.f), Between(-400.f, 400.f), Between(-400.f, 400.f));
		const double Size = Between(0.25f, 1.1f) * (Stone ? 1.0 : 0.25);
		Bit.Size = FVector(Size, Size, Size);
		Bit.Life = Between(4.f, 6.f);
		Bit.Gravity = 980.f;
		Add(Bit, Stone ? Stone : Cube.Get(), Stone ? nullptr : &Grey);
	}
}

void AArenaFx::Wall(const FVector& Foot, const FVector& Toward, float Hold)
{
	UStaticMesh* Stone = Model(TEXT("WallBlock"));
	const FLinearColor Grey(0.27f, 0.235f, 0.19f);
	const FVector Aside(-Toward.Y, Toward.X, 0);
	constexpr int32 Rows = 7, Columns = 6;
	constexpr double Long = 66.0, High = 40.0;
	for (int32 Row = 0; Row <= Rows; ++Row) // son sıra mazgal dişleri
	{
		for (int32 Column = 0; Column < Columns; ++Column)
		{
			if (Row == Rows && Column % 2) { continue; }
			FBit Bit;
			const double Side = (Column - (Columns - 1) * 0.5 + (Row % 2 ? 0.25 : -0.25)) * Long;
			const double Up = (Row + 0.5) * High;
			Bit.Place = Foot + Aside * Side + FVector(0, 0, Up);
			Bit.Turn = FRotator(0, Toward.Rotation().Yaw + (FMath::FRand() < 0.5f ? 180.0 : 0.0) + Between(-1.5f, 1.5f), 0); // aynı taş, iki yüzü
			Bit.Velocity = Toward * -(Up * Between(0.35f, 0.75f)) + Aside * (Side * Between(0.f, 0.5f)) + FVector(0, 0, Between(0.f, 90.f));
			Bit.Spin = FRotator(Between(-160.f, 60.f), Between(-70.f, 70.f), Between(-60.f, 60.f));
			Bit.Size = FVector(Between(0.92f, 1.08f), 1, 1);
			if (!Stone) { Bit.Size = FVector(0.5, 0.65, 0.39); }
			Bit.Wait = Hold;
			Bit.Sink = (Rows + 1) * High;
			Bit.Floor = 19.0;
			Bit.Life = Hold + 5.4f;
			Bit.Gravity = 980.f;
			Add(Bit, Stone ? Stone : Cube.Get(), Stone ? nullptr : &Grey);
		}
	}
}

void AArenaFx::Ripple(const FVector& Where, float Reach, float Life)
{
	FBit Bit;
	Bit.Place = FVector(Where.X, Where.Y, 0.5);
	Bit.Size = FVector(0.12, 0.12, 0.5);
	Bit.Life = Life;
	Bit.Grow = Reach / 12.f; // halka modelinin yarıçapı 1 m
	Add(Bit, Model(TEXT("Ring")), nullptr);
}

void AArenaFx::Throw(FName Name, const FVector& From, const FVector& Velocity, float Size, float Life, float Gravity)
{
	const FLinearColor Dark(0.03f, 0.02f, 0.02f);
	UStaticMesh* Shape = Model(Name);
	FBit Bit;
	Bit.Place = From;
	Bit.Velocity = Velocity;
	Bit.Turn = FVector(Velocity.X, Velocity.Y, 0).Rotation();
	const double Scale = Shape ? Size : Size * 0.1;
	Bit.Size = FVector(Scale, Scale, Scale);
	Bit.Life = Life;
	Bit.Gravity = Gravity;
	Add(Bit, Shape ? Shape : Sphere.Get(), Shape ? nullptr : &Dark);
}

void AArenaFx::Step(const FVector& Where)
{
	if (Place == EArenaPlace::Travertines)
	{
		Ripple(Where, 55.f, 0.9f);
		if (FMath::FRand() < 0.6f) { Sound(FMath::FRand() < 0.5f ? TEXT("Splash1") : TEXT("Splash2"), Where, 0.35f); }
		return;
	}
	const FName Steps[] = { TEXT("Step1"), TEXT("Step2"), TEXT("Step3"), TEXT("Step4") };
	Sound(Steps[FMath::Min(3, FMath::FloorToInt32(FMath::FRand() * 4.f))], Where, 0.6f);
}

void AArenaFx::Impact(const FVector& Where, float Strength)
{
	const FVector Floor(Where.X, Where.Y, 0);
	const bool bHuge = Strength >= 2.f;
	const FVector Outward = Floor.GetSafeNormal2D();
	switch (Place)
	{
	case EArenaPlace::Galata: // kepenkler sarsılır, martılar havalanır
		Puff(Floor, FLinearColor(0.36f, 0.31f, 0.26f), bHuge ? 14 : 6, bHuge ? 420.f : 220.f, bHuge ? 46.f : 30.f);
		if (bHuge && Set) { Set->Rattle(); }
		if (bHuge) { Sound(TEXT("Shutter"), Floor + Outward * 900.0); }
		if (bHuge && GullRest <= 0.f)
		{
			GullRest = 14.f;
			Sound(TEXT("Gulls"), Floor + FVector(0, 0, 900), 0.8f);
			for (int32 Index = 0; Index < 7; ++Index)
			{
				const FVector Away(Between(-1.f, 1.f), Between(-1.f, 1.f), 0);
				Throw(TEXT("Gull"), FVector(1500.0 + Between(-300.f, 300.f), Between(-900.f, 900.f), 500.0 + Between(0.f, 300.f)), Away * 420.0 + FVector(-260, 0, Between(200.f, 330.f)), 1.f, 6.f, 0.f);
			}
		}
		break;
	case EArenaPlace::GrandBazaar: // baharat tozu ve kumaş parçaları
	{
		const FLinearColor Spices[] = { FLinearColor(0.75f, 0.10f, 0.02f), FLinearColor(0.90f, 0.45f, 0.02f), FLinearColor(0.30f, 0.32f, 0.05f) };
		for (const FLinearColor& Spice : Spices) { Puff(Floor + Outward * (bHuge ? 160.0 : 0.0), Spice, bHuge ? 8 : 2, bHuge ? 460.f : 210.f, bHuge ? 44.f : 26.f); }
		if (bHuge)
		{
			for (int32 Index = 0; Index < 9; ++Index)
			{
				FBit Bit;
				Bit.Place = Floor + Outward * 220.0 + FVector(0, 0, Between(120.f, 260.f));
				Bit.Velocity = FVector(Between(-260.f, 260.f), Between(-260.f, 260.f), Between(60.f, 260.f));
				Bit.Spin = FRotator(Between(-220.f, 220.f), Between(-220.f, 220.f), Between(-220.f, 220.f));
				Bit.Size = FVector(Between(0.3f, 0.7f), Between(0.3f, 0.5f), 0.006);
				Bit.Life = Between(2.5f, 4.f);
				Bit.Gravity = 150.f;
				Bit.Drag = 1.2f;
				Add(Bit, Cube, &Spices[Index % 3]);
			}
			Sound(TEXT("Bell"), Floor, 0.6f);
		}
		break;
	}
	case EArenaPlace::Travertines: // su sıçrar, dalga yayılır
		Splash(Floor, bHuge ? 46 : 16, bHuge ? 620.f : 360.f);
		Ripple(Floor, bHuge ? 420.f : 190.f, bHuge ? 1.8f : 1.1f);
		if (bHuge) { Ripple(Floor, 260.f, 2.3f); }
		Sound(TEXT("Splash1"), Floor, bHuge ? 1.2f : 0.7f);
		break;
	default: // köprü: asfalt çatlar
		Puff(Floor, FLinearColor(0.20f, 0.20f, 0.21f), bHuge ? 14 : 5, bHuge ? 420.f : 210.f, bHuge ? 46.f : 28.f);
		if (bHuge)
		{
			const FLinearColor Crack(0.004f, 0.004f, 0.004f);
			for (int32 Arm = 0; Arm < 8; ++Arm)
			{
				double Angle = Arm * 45.0 + Between(-14.f, 14.f);
				FVector From = FVector(Floor.X, Floor.Y, 0.15);
				for (int32 Piece = 0; Piece < 4; ++Piece)
				{
					const double Length = Between(22.f, 48.f);
					const FRotator Turn(0, Angle, 0);
					const FVector Until = From + Turn.RotateVector(FVector(Length, 0, 0));
					FBit Bit;
					Bit.Place = (From + Until) * 0.5;
					Bit.Turn = Turn;
					Bit.Size = FVector(Length / 100.0 + 0.02, 0.026 - Piece * 0.005, 0.003);
					Bit.Life = 14.f;
					Bit.bRest = true;
					Add(Bit, Cube, &Crack);
					From = Until;
					Angle += Between(-38.f, 38.f);
				}
			}
			Rubble(Floor, 6, 320.f);
		}
		break;
	}
}

void AArenaFx::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const float Delta = FMath::Min(DeltaSeconds, 0.05f);
	GullRest = FMath::Max(0.f, GullRest - Delta);
	for (int32 Index = 0; Index < Waters.Num(); ++Index) { Flow(Index, Delta); }
	for (int32 Index = 0; Index < Stains.Num(); ++Index) // kan kurudukça koyulaşır, ömrü bitince solar
	{
		FStain& One = Stains[Index];
		if (One.Life <= 0.f) { continue; }
		One.Age += Delta;
		if (One.Age >= One.Life) { Wipe(Index); continue; }
		if (One.Age < 9.f) { Inks[Index]->SetScalarParameterValue(TEXT("Age"), One.Age / 9.f); }
		if (One.Life - One.Age < 1.5f) { Inks[Index]->SetScalarParameterValue(TEXT("Alpha"), (One.Life - One.Age) / 1.5f); }
	}
	for (int32 Index = Bits.Num() - 1; Index >= 0; --Index)
	{
		FBit& Bit = Bits[Index];
		UStaticMeshComponent* Piece = Pool[Bit.Slot];
		Bit.Age += Delta;
		if (Bit.Age >= Bit.Life)
		{
			Piece->SetVisibility(false);
			Free.Add(Bit.Slot);
			Bits.RemoveAtSwap(Index);
			continue;
		}
		if (Bit.Age < Bit.Wait)
		{
			const double Left = 1.0 - FMath::Clamp(Bit.Age / 0.55, 0.0, 1.0);
			Piece->SetWorldLocationAndRotation(Bit.Place - FVector(0, 0, Bit.Sink * Left * Left), Bit.Turn);
			Piece->SetWorldScale3D(Bit.Size);
			continue;
		}
		const double Share = Bit.Age / Bit.Life;
		if (Bit.Flight > 0.f && Bit.Age >= Bit.Flight) // çarptı
		{
			Bit.Flight = 0.f;
			if (Bit.bStick)
			{
				const FVector Where = Bit.Place = Bit.After;
				Bit.bRest = true;
				Piece->SetWorldLocationAndRotation(Where, Bit.Turn);
				Sound(TEXT("Ok"), Where, 0.8f);
				Dust(Where, FLinearColor(0.30f, 0.26f, 0.21f), 3, 90.f); // yeni parça ekler: Bit bundan sonra geçersiz
				continue;
			}
			Bit.Velocity = Bit.After;
			Bit.Gravity = 980.f;
			Sound(Bit.Clang, Bit.Place, 1.f);
			Bit.Clang = NAME_None;
		}
		if (!Bit.bRest)
		{
			Bit.Velocity = Bit.Velocity * FMath::Max(0.0, 1.0 - Bit.Drag * Delta);
			Bit.Velocity.Z -= Bit.Gravity * Delta;
			Bit.Place = Bit.Place + Bit.Velocity * Delta;
			Bit.Turn = FRotator(Bit.Turn.Pitch + Bit.Spin.Pitch * Delta, Bit.Turn.Yaw + Bit.Spin.Yaw * Delta, Bit.Turn.Roll + Bit.Spin.Roll * Delta);
			if (Bit.Trail > 0.f) { Bit.Turn = Bit.Velocity.Rotation(); }
			if (Bit.bWet && Bit.Place.Z < Bit.Floor) // damla yere değdi
			{
				if (Bit.bStain) { Stain(Bit.Place, Bit.Velocity, Between(10.f, 22.f) * static_cast<float>(0.6 + Bit.Size.Y * 40.0)); }
				Bit.Age = Bit.Life;
				Piece->SetVisibility(false);
				continue;
			}
			if (Bit.Gravity > 0.f && Bit.Place.Z < Bit.Floor && Bit.Velocity.Z < 0.0)
			{
				Bit.Place.Z = Bit.Floor;
				if (Bit.Clang != NAME_None) { Sound(Bit.Clang, Bit.Place, 0.9f); Bit.Clang = NAME_None; }
				if (Bit.Velocity.Z > -90.0) { Bit.bRest = true; }
				else { Bit.Velocity = FVector(Bit.Velocity.X * 0.5, Bit.Velocity.Y * 0.5, -Bit.Velocity.Z * 0.28); Bit.Spin = FRotator(Bit.Spin.Pitch * 0.4, Bit.Spin.Yaw * 0.4, Bit.Spin.Roll * 0.4); }
			}
		}
		if (Bit.bSplat)
		{
			Piece->SetWorldLocationAndRotation(Bit.Place, Bit.Turn);
			Piece->SetCustomPrimitiveDataFloat(0, static_cast<float>(Share));
			continue;
		}
		if (Bit.Shade > 0.f)
		{
			const double Wide = 1.0 + (Bit.Swell - 1.0) * FMath::Sqrt(Share);
			Piece->SetWorldLocationAndRotation(Bit.Place, Bit.Turn);
			Piece->SetWorldScale3D(Bit.Size * Wide);
			Piece->SetCustomPrimitiveDataFloat(0, static_cast<float>(Bit.Shade * FMath::Min(1.0, Share * 9.0) * FMath::Square(1.0 - Share)));
			Piece->SetCustomPrimitiveDataFloat(5, static_cast<float>(Bit.Size.X * Wide * 100.0));
			continue;
		}
		// Büyüyen halka incelir; diğer parçalar ömrünün sonunda küçülerek kaybolur.
		const double Fade = FMath::Min(1.0, (1.0 - Share) * 4.0);
		const double Wide = Bit.Grow > 1.f ? 1.0 + (Bit.Grow - 1.0) * FMath::Sqrt(Share) : Fade;
		Piece->SetWorldLocationAndRotation(Bit.Place - Bit.Turn.RotateVector(Bit.Pivot) * Wide, Bit.Turn);
		const double Long = Bit.Trail > 0.f ? 1.0 + Bit.Trail * Bit.Velocity.Size() / 400.0 : 1.0;
		Piece->SetWorldScale3D(FVector(Bit.Size.X * Wide * Long, Bit.Size.Y * Wide, FMath::Max(0.001, Bit.Size.Z * Fade)));
	}
}
