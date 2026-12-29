#include "ArenaGameMode.h"
#include "ArenaOptions.h"
#include "ArenaPads.h"
#include "ArenaAssets.h"
#include "ArenaFighter.h"
#include "ArenaFx.h"
#include "ArenaHorde.h"
#include "ArenaHUD.h"
#include "FighterLook.h"
#include "ArenaSet.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
const FVector ArrowSize(2.1, 2.1, 1.3); // oklar dövüş kamerasından seçilsin
constexpr double FixedStep = 1.0 / 60.0;
constexpr float IntroShot = 2.2f, IntroCall = 1.4f; // bir dövüşçünün ortak tanıtım çekimi, ardından meydana çağrı
constexpr float WallRise = 0.15f, WallHit = 1.6f, WallFall = 1.8f; // sur yükselir, rakip çarpar, sur yıkılır
constexpr double CopyContact = 0.65; // Art/moves_keloglan.py, special: değnek kaydın bu payında uzanır
constexpr double SavurPeak = 0.14, HeavyPeak = 0.26; // Art/savas.py: savurma sesinin en gür anı
constexpr double RideSpeed = 15.0, RideAhead = 1.0; // ArenaCombat.cpp: atın hızı, dövüşçünün ne kadar önünde doğduğu
constexpr double RideLead = 0.22, RideAside = 1.15, RideSettle = 0.15; // at hücumdan bu kadar önce, yana bu kadar açıktan gelir; hücumun bu ânında çizgiye oturur
constexpr float CorpsMoments[2] = { 1.75f, 2.37f }, SlapMoment = 3.72f; // Art/nida.py: ocağın iki "Allah!" nidası, ardından tokat

enum EHero { Keloglan, Hoca, Battal, Attila, Yeniceri }; // Arena::Roster() sırası
constexpr float FinisherTime(int32 Hero) { return Hero == EHero::Yeniceri ? 6.4f : 5.2f; }

const TCHAR* FinisherName(int32 Hero)
{
	const TCHAR* const Names[] = { TEXT("GÖKTEN ÜÇ ELMA"), TEXT("YA TUTARSA"), TEXT("SURLARIN SONU"), TEXT("KIYAMET SÜVARİLERİ"), TEXT("OSMANLI TOKADI") };
	return Names[Hero];
}

FName MoveKey(Arena::EMove Move, int32 Combo)
{
	switch (Move)
	{
	case Arena::EMove::Light: return FName(*FString::Printf(TEXT("Light%d"), Combo + 1));
	case Arena::EMove::Heavy: return TEXT("Heavy");
	case Arena::EMove::S1: return TEXT("S1");
	case Arena::EMove::S2: return TEXT("S2");
	case Arena::EMove::Special: return TEXT("Special");
	default: return TEXT("Dodge");
	}
}
}

AArenaGameMode::AArenaGameMode()
{
	PrimaryActorTick.bCanEverTick = true;
	DefaultPawnClass = nullptr;
	HUDClass = AArenaHUD::StaticClass();
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereAsset(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> MaterialAsset(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeAsset(TEXT("/Engine/BasicShapes/Cube.Cube"));
	Cube = CubeAsset.Object;
	Sphere = SphereAsset.Object;
	BaseMaterial = MaterialAsset.Object;
}

void AArenaGameMode::BeginPlay()
{
	Super::BeginPlay();
	ArenaOptions::Load();
	HorseMesh = LoadArena<UStaticMesh>(TEXT("Props"), TEXT("Horse"));
	ArrowMesh = LoadArena<UStaticMesh>(TEXT("Fighters/Attila/Kostum"), TEXT("SM_AttilaOk"));
	Fx = GetWorld()->SpawnActor<AArenaFx>();
	bCustomMap = static_cast<bool>(TActorIterator<ADirectionalLight>(GetWorld()));
	if (!bCustomMap)
	{
		Set = GetWorld()->SpawnActor<AArenaSet>();
		Set->Build(static_cast<EArenaPlace>(Place));
		Fx->Set = Set;
		Fx->Enter(static_cast<EArenaPlace>(Place));
	}
	Camera = GetWorld()->SpawnActor<ACameraActor>();
	UCameraComponent* Lens = Camera->GetCameraComponent();
	Lens->SetConstraintAspectRatio(false);
	FPostProcessSettings& Post = Lens->PostProcessSettings;
	Post.bOverride_VignetteIntensity = true;            Post.VignetteIntensity = 0.55f;
	Post.bOverride_BloomIntensity = true;               Post.BloomIntensity = 0.7f;
	Post.bOverride_MotionBlurAmount = true;             Post.MotionBlurAmount = 0.35f;
	Post.bOverride_FilmGrainIntensity = true;           Post.FilmGrainIntensity = 0.18f;
	Post.bOverride_DepthOfFieldFstop = true;            Post.DepthOfFieldFstop = 4.f;
	Post.bOverride_DepthOfFieldFocalDistance = true;    Post.DepthOfFieldFocalDistance = 400.f;
	Post.bOverride_AutoExposureBias = true;             Post.AutoExposureBias = -0.4f;
	Post.bOverride_ColorContrast = true;                Post.ColorContrast = FVector4(1.08, 1.08, 1.08, 1.0);
	Grade();

	EffectRoot = GetWorld()->SpawnActor<AActor>();
	USceneComponent* Anchor = NewObject<USceneComponent>(EffectRoot);
	EffectRoot->SetRootComponent(Anchor);
	Anchor->RegisterComponent();
	MagicLight = NewObject<UPointLightComponent>(EffectRoot);
	MagicLight->SetupAttachment(Anchor);
	MagicLight->SetMobility(EComponentMobility::Movable);
	MagicLight->SetIntensityUnits(ELightUnits::Candelas);
	MagicLight->SetAttenuationRadius(1100.f);
	MagicLight->SetIntensity(0.f);
	MagicLight->RegisterComponent();
	Portrait = NewObject<URectLightComponent>(EffectRoot); // kahraman yakın çekimlerinde yüzü okutan yumuşak ışık
	Portrait->SetupAttachment(Anchor);
	Portrait->SetMobility(EComponentMobility::Movable);
	Portrait->SetIntensityUnits(ELightUnits::Candelas);
	Portrait->SetSourceWidth(130.f);
	Portrait->SetSourceHeight(130.f);
	Portrait->SetAttenuationRadius(600.f);
	Portrait->SetLightColor(FLinearColor(1.f, 0.90f, 0.80f));
	Portrait->SetVolumetricScatteringIntensity(0.f);
	Portrait->SetIntensity(0.f);
	Portrait->RegisterComponent();
	Rim = NewObject<URectLightComponent>(EffectRoot); // arkadan vuran, baş ve omuz çizgisini ayıran sıcak ışık
	Rim->SetupAttachment(Anchor);
	Rim->SetMobility(EComponentMobility::Movable);
	Rim->SetIntensityUnits(ELightUnits::Candelas);
	Rim->SetSourceWidth(60.f);
	Rim->SetSourceHeight(120.f);
	Rim->SetAttenuationRadius(420.f);
	Rim->SetLightColor(FLinearColor(1.f, 0.55f, 0.24f));
	Rim->SetVolumetricScatteringIntensity(0.f);
	Rim->SetIntensity(0.f);
	Rim->RegisterComponent();
	Soft = NewObject<URectLightComponent>(EffectRoot); // kameranın yanından gelen dolgu ışığı: koyu zırhın pulları karanlıkta kaybolmaz
	Soft->SetupAttachment(Anchor);
	Soft->SetMobility(EComponentMobility::Movable);
	Soft->SetIntensityUnits(ELightUnits::Candelas);
	Soft->SetSourceWidth(180.f);
	Soft->SetSourceHeight(180.f);
	Soft->SetAttenuationRadius(480.f);
	Soft->SetLightColor(FLinearColor(1.f, 0.93f, 0.85f));
	Soft->SetSpecularScale(0.6f);
	Soft->SetCastShadows(false);
	Soft->SetVolumetricScatteringIntensity(0.f);
	Soft->SetIntensity(0.f);
	Soft->RegisterComponent();
	SpawnFighters();
}

// Hazır seviyenin kendi renk ayarı vardır; kamera yalnız odağı ve hareket bulanıklığını belirler.
void AArenaGameMode::Grade()
{
	FPostProcessSettings& Post = Camera->GetCameraComponent()->PostProcessSettings;
	const bool bOwn = !bCustomMap && !(Set && Set->HasScene());
	Post.bOverride_VignetteIntensity = Post.bOverride_BloomIntensity = Post.bOverride_FilmGrainIntensity = Post.bOverride_AutoExposureBias = Post.bOverride_ColorContrast = bOwn;
	SceneBias = -0.4f;
	for (TActorIterator<APostProcessVolume> Volume(GetWorld()); !bOwn && Volume; ++Volume) { if (Volume->Settings.bOverride_AutoExposureBias) { SceneBias = Volume->Settings.AutoExposureBias; } }
	Post.AutoExposureBias = SceneBias;
	SceneLift = 0.f;
}

void AArenaGameMode::SpawnFighters()
{
	for (AArenaFighter* Actor : Actors) { if (Actor) { Actor->Destroy(); } }
	Actors.Reset();
	if (Fx) { Fx->Clear(); }
	if (Player == EHero::Attila || Rival == EHero::Attila)
	{
		if (!Horde) { Horde = GetWorld()->SpawnActor<AArenaHorde>(); }
		Horde->Prepare();
	}
	else if (Horde) { Horde->Dismiss(); }
	Match = Arena::MakeWorld(Player, Rival, [] { return static_cast<double>(FMath::FRand()); });
	for (const Arena::FFighter& State : Match.F)
	{
		AArenaFighter* Actor = GetWorld()->SpawnActor<AArenaFighter>();
		Actor->Setup(*State.Def);
		if (UFighterLook* Look = Actor->GetLook()) { Kept.AddUnique(Look); }
		Actor->Fx = Fx;
		Actors.Add(Actor);
	}
	for (int32 Index = 0; Index < 2; ++Index) { if (bWounded[Index]) { Actors[Index]->Wound(); } } // önceki güreşin yarası durur
	for (int32 Index = 0; Index < 2; ++Index)
	{
		LastStep[Index] = AArenaFighter::ToWorld(Match.F[Index].X, Match.F[Index].Z);
		Walked[Index] = 0;
		Mounts[Index] = FMount();
	}
	bScene = false;
	if (Set) { Set->Dim(0.f); }
	bSnapCamera = true;
}

void AArenaGameMode::StartMatch()
{
	bWounded[0] = bWounded[1] = false; // yeni maç: yaralar ve kan temizlenir
	Fx->Mop();
	Wins[0] = Wins[1] = 0;
	Round = 1;
	CallNext = nullptr;
	Fx->Hush();
	StartRound();
}

void AArenaGameMode::StartRound()
{
	SpawnFighters();
	Brain = MakeUnique<Arena::FBrain>(Difficulty, [] { return static_cast<double>(FMath::FRand()); });
	Stage = EArenaStage::Intro;
	StageTime = Round == 1 ? IntroTime(0) + IntroTime(1) + IntroCall : 1.8f;
	Introducing = -1;
	Cut = Round == 1 ? 3 : 0;
	CutSpare = 12;
	Later.Reset();
	Accumulator = 0;
	Pressed = PressedFoe = Arena::EMove::None;
	LookTurn = LookRise = 0;
	bLookBack = false;
	bFirstBlood = bToldLow[0] = bToldLow[1] = bToldReady[0] = bToldReady[1] = false;
	Chain[0] = Chain[1] = 0;
	CalloutTime = 0.f;
	Banner = Round == 1 ? FString() : FString(Round == 2 ? TEXT("İKİNCİ GÜREŞ") : TEXT("SON GÜREŞ"));
	if (Round > 1)
	{
		Fx->Sound(TEXT("DavulTek"), FVector(0, 0, 300), 0.7f);
		Fx->Sound(TEXT("CrowdStart"), FVector(0, 0, 300), 0.8f);
		Call(TEXT("Basla"), 4.f, true, 0.5f);
	}
}

void AArenaGameMode::Call(const TCHAR* What, float Rest, bool bCut, float Wait)
{
	if (!bCut && (CallRest > 0.f || CallNext)) { return; }
	CallRest = Wait + Rest;
	CallWait = Wait;
	CallNext = Wait > 0.f ? What : nullptr;
	if (!CallNext) { Fx->Shout(What); }
}

void AArenaGameMode::CallState(float DeltaSeconds)
{
	for (float& Rest : PainRest) { Rest = FMath::Max(0.f, Rest - DeltaSeconds); }
	CallRest = FMath::Max(0.f, CallRest - DeltaSeconds);
	CallWait -= DeltaSeconds;
	if (CallNext && CallWait <= 0.f) { Fx->Shout(CallNext); CallNext = nullptr; }
	ChainRest -= DeltaSeconds;
	if (ChainRest <= 0.f) { Chain[0] = Chain[1] = 0; }
	if (Stage != EArenaStage::Fight) { return; }
	for (int32 Index = 0; Index < 2 && CallRest <= 0.f; ++Index)
	{
		const Arena::FFighter& State = Match.F[Index];
		if (!bToldLow[Index] && State.Hp > 0 && State.Hp < State.Def->Hp * 0.2) { bToldLow[Index] = true; Call(TEXT("Azcan"), 6.f); }
		else if (!bToldReady[Index] && State.Energy >= State.Def->Special.Cost) { bToldReady[Index] = true; Call(TEXT("Hazir"), 7.f); }
	}
}

// Kan, silahın değdiği yerden gidişine doğru sıçrar. Çelik keser; tahta silah ile at yalnız ezer.
void AArenaGameMode::Suffer(int32 Who, double Damage)
{
	AArenaFighter& Hurt = *Actors[Who];
	const int32 Hero = Who == 0 ? Player : Rival, Foe = Who == 0 ? Rival : Player;
	FVector Spot, Way;
	const bool bTouched = Actors[1 - Who]->Contact(Hurt, Spot, Way), bHard = Damage > 9, bBlunt = Wooden(1 - Who) || (!bTouched && Foe == EHero::Battal);
	const float Power = static_cast<float>(FMath::Clamp(Damage / 16.0, 0.3, 1.0));
	const FVector Away = (Hurt.GetActorLocation() - Actors[1 - Who]->GetActorLocation()).GetSafeNormal2D();
	FVector Spray = Away * 0.7 + Way * 0.6;
	Spray.Z = FMath::Max(Spray.Z, 0.0) + 0.25; // yukarıdan inen darbede de yere değil, vurulanın arkasına sıçrar
	Fx->Blood(Spot, Spray.GetSafeNormal(), Power, bBlunt);
	if (!bBlunt) { Hurt.Bleed(Spot, Away, Way, Who, 13.f + 9.f * Power); }
	Hurt.Flinch(Way, 0.4f + 0.6f * Power);
	Kick = Way * (bHard ? 13.0 : 5.0);
	if (bHard) { Punch = FMath::Max(Punch, 0.09f); }
	Buzz(Who, bHard ? 0.9f : 0.55f, bHard ? 0.28f : 0.16f);
	Buzz(1 - Who, bHard ? 0.4f : 0.22f, 0.09f);
	const TCHAR* const Voices[] = { TEXT("AciKeloglan"), TEXT("AciHoca"), TEXT("AciBattal"), TEXT("AciAttila") };
	if (Hero >= 0 && Hero < 4 && PainRest[Who] <= 0.f && (bHard || FMath::FRand() < 0.55f))
	{
		PainRest[Who] = bHard ? 0.9f : 0.7f;
		Fx->Sound(bHard ? FName(*FString::Printf(TEXT("%sAgir"), Voices[Hero])) : FName(Voices[Hero]), Hurt.GetActorLocation() + FVector(0, 0, 160), 1.f);
	}
	if (!bWounded[Who] && ArenaOptions::BloodShare() > 0.f && Match.F[Who].Hp < Match.F[Who].Def->Hp * 0.5)
	{
		bWounded[Who] = true;
		Hurt.Wound();
	}
}

void AArenaGameMode::CallHit(int32 Hurt, double Damage)
{
	++Chain[Hurt];
	Chain[1 - Hurt] = 0;
	ChainRest = 1.5f;
	if (!bFirstBlood) { bFirstBlood = true; Call(TEXT("Siftah"), 5.f, true); }
	else if (Chain[Hurt] == 3) { Call(TEXT("Seri"), 6.f); }
	else if (Damage > 9 && FMath::FRand() < 0.6f) { Call(TEXT("Agir"), 6.f); }
}

float AArenaGameMode::IntroTime(int32 Index) const
{
	const float Own = Actors[Index]->IntroSeconds();
	return Own > 0.f ? Own : IntroShot;
}

// Karşı tarafın seçtiği istenirse ikisi yer değiştirir: herkes hem kahraman hem rakip olabilir.
void AArenaGameMode::Pick(int32& Slot, int32& Other, int32 Next)
{
	if (Next == Slot) { return; }
	const int32 Was = Player;
	if (Next == Other) { Other = Slot; }
	Slot = Next;
	SpawnFighters();
	Greet(Player != Was);
}

void AArenaGameMode::Greet(bool bLoud)
{
	GreetIn = 16.f; // menüde bekleyen kahraman donuk durmaz, arada yineler
	Actors[0]->PlayMove(TEXT("Select"), 0, false, 0, 0, bLoud ? 0.f : 0.73f); // yinelemede sahneye yürüyüş atlanır, yoksa kahraman geriye sıçrar
	const UFighterLook* Look = Actors[0]->GetLook();
	const TObjectPtr<USoundBase>* Sound = Look && bLoud ? Look->Sounds.Find(TEXT("Select")) : nullptr;
	if (Sound && *Sound) { Fx->Solo(*Sound, Actors[0]->GetActorLocation() + FVector(0, 0, 130)); }
}

void AArenaGameMode::Cycle(int32& Slot, int32& Other, int32 Direction)
{
	const int32 Count = static_cast<int32>(Arena::Roster().size());
	Pick(Slot, Other, (Slot + Direction + Count) % Count);
}

void AArenaGameMode::Travel(int32 Next)
{
	if (!Set || Next == Place) { return; }
	Place = Next;
	Set->Build(static_cast<EArenaPlace>(Place));
	Fx->Enter(static_cast<EArenaPlace>(Place));
	Grade();
}

// ---------- menü

TArray<FArenaRow> AArenaGameMode::Rows() const
{
	TArray<FArenaRow> Lines;
	const auto Put = [&Lines](EArenaRow Kind, const TCHAR* Title, int32 Value, const TArray<FString>& Items)
	{
		FArenaRow Line;
		Line.Kind = Kind;
		Line.Title = Title;
		Line.Value = Value;
		Line.Items = Items;
		Lines.Add(Line);
	};
	if (Stage == EArenaStage::MatchEnd) { Put(EArenaRow::After, TEXT(""), -1, { TEXT("Tekrar dövüş"), TEXT("Ana menü") }); return Lines; }
	if (Page == EArenaPage::Options)
	{
		Put(EArenaRow::Quality, TEXT("Görüntü"), ArenaOptions::Quality(), { ArenaOptions::QualityName(0), ArenaOptions::QualityName(1), ArenaOptions::QualityName(2) });
		Put(EArenaRow::Screen, TEXT("Ekran"), ArenaOptions::Fullscreen() ? 0 : 1, { TEXT("Tam ekran"), TEXT("Pencere") });
		TArray<FString> Steps;
		for (int32 Step = 0; Step <= 10; ++Step) { Steps.Add(FString::FromInt(Step)); }
		Put(EArenaRow::Volume, TEXT("Ses"), ArenaOptions::Volume(), Steps);
		Put(EArenaRow::Music, TEXT("Müzik"), ArenaOptions::Music(), Steps);
		Put(EArenaRow::Blood, TEXT("Kan"), ArenaOptions::Blood(), { TEXT("Kapalı"), TEXT("Az"), TEXT("Gerçekçi"), TEXT("Bol") });
		Put(EArenaRow::Rate, TEXT("Kare sayacı"), ArenaOptions::ShowRate() ? 1 : 0, { TEXT("Kapalı"), TEXT("Açık") });
		Put(EArenaRow::Mouse, TEXT("Fare hızı"), ArenaOptions::MouseSpeed(), Steps);
		Put(EArenaRow::Camera, TEXT("Kamera"), ArenaOptions::SideCamera() ? 1 : 0, { TEXT("Arkadan"), TEXT("Yandan") });
	}
	if (Page != EArenaPage::Home) { Put(EArenaRow::Back, TEXT(""), -1, { TEXT("Geri") }); return Lines; }
	if (bPaused)
	{
		Put(EArenaRow::Resume, TEXT(""), -1, { TEXT("Devam et") });
		Put(EArenaRow::Moves, TEXT(""), -1, { TEXT("Hareketler") });
		Put(EArenaRow::Options, TEXT(""), -1, { TEXT("Ayarlar") });
		Put(EArenaRow::Restart, TEXT(""), -1, { TEXT("Maça baştan başla") });
		Put(EArenaRow::Leave, TEXT(""), -1, { TEXT("Ana menü") });
		return Lines;
	}
	TArray<FString> Names, Levels, Places;
	for (const Arena::FFighterDef& Def : Arena::Roster()) { Names.Add(UTF8_TO_TCHAR(Def.Name)); }
	for (int32 Index = 0; Index < 3; ++Index) { Levels.Add(UTF8_TO_TCHAR(Arena::Level(Index).Name)); }
	for (int32 Index = 0; Index < static_cast<int32>(EArenaPlace::Count); ++Index) { Places.Add(AArenaSet::PlaceName(Index)); }
	Places[static_cast<int32>(EArenaPlace::Bridge)] = TEXT("Fatih Köprüsü"); // tam adı sığmıyor
	Put(EArenaRow::Hero, TEXT("KAHRAMANINI SEÇ"), Player, Names);
	Put(EArenaRow::Rival, TEXT("RAKİBİNİ SEÇ"), Rival, Names);
	Levels.Add(TEXT("Arkadaşın"));
	Put(EArenaRow::Level, TEXT("USTALIK"), bDuo ? 3 : Difficulty, Levels);
	if (Set) { Put(EArenaRow::Place, TEXT("ARENA"), Place, Places); }
	Put(EArenaRow::Start, TEXT(""), -1, { TEXT("Dövüşe başla") });
	Put(EArenaRow::More, TEXT(""), -1, { TEXT("Hareketler"), TEXT("Ayarlar"), TEXT("Çıkış") });
	return Lines;
}

void AArenaGameMode::Open(EArenaPage Next)
{
	Page = Next;
	Row = Button = 0;
}

void AArenaGameMode::Pause(bool bOn)
{
	bPaused = bOn;
	ArenaPads::Rest();
	Pressed = PressedFoe = Arena::EMove::None;
	Open(EArenaPage::Home);
	Fx->Hold(bOn);
	UGameplayStatics::SetGlobalTimeDilation(this, bOn ? 0.0001f : 1.f); // hareketler ve kumaş da dursun
}

void AArenaGameMode::GoHome()
{
	Stage = EArenaStage::Menu;
	ArenaPads::Rest();
	CallNext = nullptr;
	Fx->Hush();
	bWounded[0] = bWounded[1] = false;
	Fx->Mop();
	Introducing = -1;
	CalloutTime = 0.f;
	Banner.Reset();
	SpawnFighters();
	Greet(true);
	Open(EArenaPage::Home);
}

void AArenaGameMode::Choose(EArenaRow Kind, int32 Value)
{
	Fx->Sound(TEXT("MenuSec"), FVector(0, 0, 300), 0.7f, true);
	switch (Kind)
	{
	case EArenaRow::Hero: Pick(Player, Rival, Value); break;
	case EArenaRow::Rival: Pick(Rival, Player, Value); break;
	case EArenaRow::Level:
		bDuo = Value == 3;
		if (!bDuo) { Difficulty = Value; }
		break;
	case EArenaRow::Place: Travel(Value); break;
	case EArenaRow::Start: StartMatch(); break;
	case EArenaRow::More:
		if (Value == 2) { UKismetSystemLibrary::QuitGame(this, GetWorld()->GetFirstPlayerController(), EQuitPreference::Quit, false); }
		else { Open(Value == 0 ? EArenaPage::Moves : EArenaPage::Options); }
		break;
	case EArenaRow::Quality: ArenaOptions::SetQuality(Value); break;
	case EArenaRow::Screen: ArenaOptions::SetFullscreen(Value == 0); break;
	case EArenaRow::Volume: ArenaOptions::SetVolume(Value); break;
	case EArenaRow::Music: ArenaOptions::SetMusic(Value); break;
	case EArenaRow::Blood:
		ArenaOptions::SetBlood(Value);
		if (Value == 0) { Fx->Mop(); }
		break;
	case EArenaRow::Rate: ArenaOptions::SetShowRate(Value != 0); break;
	case EArenaRow::Mouse: ArenaOptions::SetMouseSpeed(Value); break;
	case EArenaRow::Camera: ArenaOptions::SetSideCamera(Value != 0); break;
	case EArenaRow::Back: Open(EArenaPage::Home); break;
	case EArenaRow::Resume: Pause(false); break;
	case EArenaRow::Moves: Open(EArenaPage::Moves); break;
	case EArenaRow::Options: Open(EArenaPage::Options); break;
	case EArenaRow::Restart: Pause(false); StartMatch(); break;
	case EArenaRow::Leave: Pause(false); GoHome(); break;
	case EArenaRow::After:
		if (Value == 0) { StartMatch(); } else { GoHome(); }
		break;
	}
}

// Son kullanılan aygıt ve fare imleci.
void AArenaGameMode::ReadDevice(APlayerController* PC)
{
	const FKey Pads[] = { EKeys::Gamepad_FaceButton_Bottom, EKeys::Gamepad_FaceButton_Right, EKeys::Gamepad_FaceButton_Left, EKeys::Gamepad_FaceButton_Top, EKeys::Gamepad_LeftShoulder, EKeys::Gamepad_RightShoulder,
		EKeys::Gamepad_DPad_Left, EKeys::Gamepad_DPad_Right, EKeys::Gamepad_DPad_Up, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_Special_Right, EKeys::Gamepad_RightTrigger };
	bool bNow = false;
	for (const FKey& Stick : { EKeys::Gamepad_LeftX, EKeys::Gamepad_LeftY, EKeys::Gamepad_RightX, EKeys::Gamepad_RightY }) { bNow |= FMath::Abs(PC->GetInputAnalogKeyState(Stick)) > 0.3f; }
	for (const FKey& Key : Pads) { bNow |= PC->WasInputKeyJustPressed(Key); }
	if (bNow) { bPad = true; }
	else if (PC->WasInputKeyJustPressed(EKeys::AnyKey)) { bPad = false; }
	if (InMenu() == bCursor) { return; }
	bCursor = InMenu();
	PC->bShowMouseCursor = bCursor;
	if (bCursor)
	{
		FInputModeGameAndUI Both;
		Both.SetHideCursorDuringCapture(false);
		PC->SetInputMode(Both);
	}
	else { PC->SetInputMode(FInputModeGameOnly()); }
}

void AArenaGameMode::ReadMenu(APlayerController* PC)
{
	const TArray<FArenaRow> Lines = Rows();
	const auto Tapped = [PC](std::initializer_list<FKey> Keys) { for (const FKey& Key : Keys) { if (PC->WasInputKeyJustPressed(Key)) { return true; } } return false; };
	const auto Turned = [&Tapped](std::initializer_list<FKey> Less, std::initializer_list<FKey> More) { return Tapped(More) ? 1 : Tapped(Less) ? -1 : 0; };
	Row = FMath::Clamp(Row, 0, Lines.Num() - 1);

	int32 OverRow = -1, OverItem = -1;
	float X = -1.f, Y = -1.f;
	const AArenaHUD* Hud = PC->GetHUD<AArenaHUD>();
	if (Hud && PC->GetMousePosition(X, Y) && Hud->SpotAt(X, Y, OverRow, OverItem) && Lines.IsValidIndex(OverRow))
	{
		if (X != MouseX || Y != MouseY)
		{
			if (OverRow * 32 + OverItem != Hovered) { Fx->Sound(TEXT("MenuGez"), FVector(0, 0, 300), 0.5f); }
			Row = OverRow;
			Button = Lines[OverRow].Value < 0 ? OverItem : 0;
		}
		if (Tapped({ EKeys::LeftMouseButton })) { bPad = false; Choose(Lines[OverRow].Kind, OverItem); return; }
	}
	MouseX = X;
	MouseY = Y;
	Hovered = OverRow < 0 ? -1 : OverRow * 32 + OverItem;

	if (const int32 Step = Turned({ EKeys::W, EKeys::Up, EKeys::Gamepad_DPad_Up }, { EKeys::S, EKeys::Down, EKeys::Gamepad_DPad_Down }))
	{
		Row = (Row + Step + Lines.Num()) % Lines.Num();
		Button = 0;
		Fx->Sound(TEXT("MenuGez"), FVector(0, 0, 300), 0.5f);
	}
	const FArenaRow& Line = Lines[Row];
	const int32 Count = Line.Items.Num();
	if (const int32 Step = Turned({ EKeys::A, EKeys::Left, EKeys::Gamepad_DPad_Left }, { EKeys::D, EKeys::Right, EKeys::Gamepad_DPad_Right }))
	{
		if (Line.Kind == EArenaRow::Volume || Line.Kind == EArenaRow::Music || Line.Kind == EArenaRow::Mouse) { Choose(Line.Kind, FMath::Clamp(Line.Value + Step, 0, Count - 1)); }
		else if (Line.Value >= 0) { Choose(Line.Kind, (Line.Value + Step + Count) % Count); }
		else if (Count > 1) { Button = (Button + Step + Count) % Count; Fx->Sound(TEXT("MenuGez"), FVector(0, 0, 300), 0.5f); }
	}
	const bool bHome = Stage == EArenaStage::Menu && Page == EArenaPage::Home;
	if (bHome) // kısa yollar
	{
		if (const int32 Step = Turned({ EKeys::Q, EKeys::Gamepad_LeftShoulder }, { EKeys::E, EKeys::Gamepad_RightShoulder })) { Cycle(Rival, Player, Step); }
		if (Tapped({ EKeys::R, EKeys::Tab, EKeys::Gamepad_FaceButton_Top })) { Travel((Place + 1) % static_cast<int32>(EArenaPlace::Count)); }
	}
	if (Tapped({ EKeys::Enter, EKeys::Gamepad_FaceButton_Bottom }))
	{
		if (Line.Value < 0) { Choose(Line.Kind, FMath::Clamp(Button, 0, Count - 1)); }
		else if (bHome) { StartMatch(); }
	}
	else if (Tapped({ EKeys::Escape, EKeys::M, EKeys::Gamepad_FaceButton_Right }))
	{
		if (Stage == EArenaStage::MatchEnd) { GoHome(); }
		else if (Page != EArenaPage::Home) { Open(EArenaPage::Home); }
		else if (bPaused) { Pause(false); }
	}
	else if (bPaused && Tapped({ EKeys::P, EKeys::Gamepad_Special_Right })) { Pause(false); }
}
bool AArenaGameMode::SideOn() const { return bDuo || ArenaOptions::SideCamera(); }

int32 AArenaGameMode::Hand(int32 Who) const
{
	if (bDuo) { return Seat[Who] != INDEX_NONE ? 1 : Who == 1 ? 4 : bMouse ? 2 : 3; }
	return bPad ? 1 : bMouse ? 2 : 0;
}

// İki kol varsa herkes koluyla, tek kol varsa sağdaki koluyla, kol yoksa ikisi aynı klavyede oynar.
void AArenaGameMode::TakeSeats()
{
	const int32 Pads = ArenaPads::Count();
	Seat[0] = Pads > 1 ? ArenaPads::Nth(0) : INDEX_NONE;
	Seat[1] = Pads > 1 ? ArenaPads::Nth(1) : Pads == 1 ? ArenaPads::Nth(0) : INDEX_NONE;
}

void AArenaGameMode::Buzz(int32 Who, float Power, float Seconds)
{
	const int32 Pad = bDuo ? Seat[Who] : Who == 0 && bPad ? ArenaPads::Nth(0) : INDEX_NONE;
	if (Pad != INDEX_NONE) { ArenaPads::Rumble(Pad, Power, Power * 0.6f, Seconds); }
}

// Soldaki W A S D ile F G ve fare; sağdaki oklar ile J K L M ya da sayı tuşları. Kolu olan klavyeyi de kullanabilir.
void AArenaGameMode::ReadDuo(APlayerController* PC)
{
	struct FTwin { FKey Key, Other; uint16 Button; Arena::EMove Move; };
	const FTwin Keys[2][6] = {
		{ { EKeys::F, EKeys::LeftMouseButton, ArenaPads::X, Arena::EMove::Light }, { EKeys::G, EKeys::RightMouseButton, ArenaPads::Y, Arena::EMove::Heavy }, { EKeys::SpaceBar, EKeys::SpaceBar, ArenaPads::A, Arena::EMove::Dodge },
			{ EKeys::Q, EKeys::Q, ArenaPads::LB, Arena::EMove::S1 }, { EKeys::E, EKeys::E, ArenaPads::RB, Arena::EMove::S2 }, { EKeys::R, EKeys::R, ArenaPads::B, Arena::EMove::Special } },
		{ { EKeys::J, EKeys::NumPadOne, ArenaPads::X, Arena::EMove::Light }, { EKeys::K, EKeys::NumPadTwo, ArenaPads::Y, Arena::EMove::Heavy }, { EKeys::M, EKeys::NumPadZero, ArenaPads::A, Arena::EMove::Dodge },
			{ EKeys::U, EKeys::NumPadFour, ArenaPads::LB, Arena::EMove::S1 }, { EKeys::O, EKeys::NumPadFive, ArenaPads::RB, Arena::EMove::S2 }, { EKeys::I, EKeys::NumPadSix, ArenaPads::B, Arena::EMove::Special } } };
	for (int32 Who = 0; Who < 2; ++Who)
	{
		const uint16 Hit = ArenaPads::Get(Seat[Who]).Hit;
		for (const FTwin& One : Keys[Who])
		{
			if (PC->WasInputKeyJustPressed(One.Key) || PC->WasInputKeyJustPressed(One.Other) || (Hit & One.Button) != 0) { (Who == 0 ? Pressed : PressedFoe) = One.Move; }
		}
	}
	if (PC->WasInputKeyJustPressed(EKeys::LeftMouseButton) || PC->WasInputKeyJustPressed(EKeys::RightMouseButton)) { bMouse = true; }
	if (PC->WasInputKeyJustPressed(EKeys::F) || PC->WasInputKeyJustPressed(EKeys::G)) { bMouse = false; }
}

// Kamera soldakinin sağından bakar: ekranda sağa gitmek ona göre ileri, ekranın içine gitmek soldur; sağdaki için tersi.
Arena::FInput AArenaGameMode::DuoInput(APlayerController* PC, int32 Who) const
{
	const ArenaPads::FPad& Pad = ArenaPads::Get(Seat[Who]);
	const auto Held = [PC](const FKey& Key) { return PC->IsInputKeyDown(Key) ? 1.0 : 0.0; };
	const auto Cross = [&Pad](uint16 Button) { return (Pad.Held & Button) != 0 ? 1.0 : 0.0; };
	const double Side = Who == 0 ? 1.0 : -1.0;
	const double Across = (Who == 0 ? Held(EKeys::D) - Held(EKeys::A) : Held(EKeys::Right) - Held(EKeys::Left)) + Pad.X + Cross(ArenaPads::Right) - Cross(ArenaPads::Left);
	const double Deep = (Who == 0 ? Held(EKeys::W) - Held(EKeys::S) : Held(EKeys::Up) - Held(EKeys::Down)) + Pad.Y + Cross(ArenaPads::Up) - Cross(ArenaPads::Down);
	Arena::FInput In;
	In.My = FMath::Clamp(Across, -1.0, 1.0) * Side;
	In.Mx = -FMath::Clamp(Deep, -1.0, 1.0) * Side;
	In.bBlock = Pad.RightTrigger > 0.4f || (Who == 0 ? Held(EKeys::LeftControl) + Held(EKeys::LeftShift) : Held(EKeys::L) + Held(EKeys::NumPadThree)) > 0.0;
	return In;
}

void AArenaGameMode::ReadPresses(APlayerController* PC)
{
	struct FBinding { FKey Key; Arena::EMove Move; }; // ilk sıra sağ elle klavye, ikincisi sağ el faredeyken
	const FBinding Keys[] = {
		{ EKeys::J, Arena::EMove::Light }, { EKeys::K, Arena::EMove::Heavy }, { EKeys::SpaceBar, Arena::EMove::Dodge },
		{ EKeys::U, Arena::EMove::S1 }, { EKeys::O, Arena::EMove::S2 }, { EKeys::I, Arena::EMove::Special },
		{ EKeys::LeftMouseButton, Arena::EMove::Light }, { EKeys::RightMouseButton, Arena::EMove::Heavy }, { EKeys::Q, Arena::EMove::S1 }, { EKeys::E, Arena::EMove::S2 }, { EKeys::R, Arena::EMove::Special },
		{ EKeys::Gamepad_FaceButton_Left, Arena::EMove::Light }, { EKeys::Gamepad_FaceButton_Top, Arena::EMove::Heavy }, { EKeys::Gamepad_FaceButton_Bottom, Arena::EMove::Dodge },
		{ EKeys::Gamepad_LeftShoulder, Arena::EMove::S1 }, { EKeys::Gamepad_RightShoulder, Arena::EMove::S2 }, { EKeys::Gamepad_FaceButton_Right, Arena::EMove::Special } };
	for (const FBinding& Binding : Keys)
	{
		if (PC->WasInputKeyJustPressed(Binding.Key)) { Pressed = Binding.Move; }
	}
	for (const FKey& Key : { EKeys::J, EKeys::K, EKeys::L, EKeys::U, EKeys::O, EKeys::I }) { if (PC->WasInputKeyJustPressed(Key)) { bMouse = false; } }
	for (const FKey& Key : { EKeys::LeftMouseButton, EKeys::RightMouseButton, EKeys::Q, EKeys::E, EKeys::R, EKeys::LeftControl }) { if (PC->WasInputKeyJustPressed(Key)) { bMouse = true; } }
}

double AArenaGameMode::BodyYaw(int32 Index) const { return FMath::RadiansToDegrees(FMath::Atan2(FMath::Cos(Match.F[Index].Face), FMath::Sin(Match.F[Index].Face))); }

// Fare ve sağ çubuk görüşü çevirir, kahraman da baktığın yöne döner. Fareye dokunmayanın kamerası rakibi izler; vuran ve blok yapan yeniden rakibine bakar.
void AArenaGameMode::ReadLook(APlayerController* PC, float DeltaSeconds)
{
	const double Line = FMath::RadiansToDegrees(FMath::Atan2(Match.F[1].Z - Match.F[0].Z, Match.F[1].X - Match.F[0].X));
	const bool bAway = LookTurn != 0 || LookRise != 0;
	if (bAway) { LookTurn = FMath::UnwindDegrees(LookTurn + LineYaw - Line); } // rakip yürürken görüş olduğu yerde kalır
	LineYaw = Line;

	float X = 0.f, Y = 0.f;
	PC->GetInputMouseDelta(X, Y);
	const double Pace = ArenaOptions::MouseSpeed() * 0.2; // 5: fareyi üç santim sürmek yaklaşık 60 derece
	const auto Stick = [PC](const FKey& Axis) { const double Value = PC->GetInputAnalogKeyState(Axis); return FMath::Abs(Value) > 0.2 ? Value : 0.0; };
	const double Side = X * Pace + Stick(EKeys::Gamepad_RightX) * 190.0 * DeltaSeconds + Nudge[0], Rise = Y * Pace * 0.7 + Stick(EKeys::Gamepad_RightY) * 100.0 * DeltaSeconds + Nudge[1];
	Nudge[0] = Nudge[1] = 0;
	const double Swept = FMath::Abs(Side) + FMath::Abs(Rise);
	if (FMath::Abs(X) + FMath::Abs(Y) > 0.5f) { bMouse = true; bPad = false; }
	LookRest = Swept > 0.01 ? 0.0 : LookRest + DeltaSeconds;
	if (Swept > 0.01)
	{
		LookTurn = FMath::UnwindDegrees(LookTurn + Side);
		LookRise = FMath::Clamp(LookRise + Rise, -35.0, 20.0);
		if (Swept > 45.0 * DeltaSeconds) { bLookBack = false; } // tıklarken titreyen fare dönüşü bozmaz
	}
	const bool bStrike = Pressed != Arena::EMove::None && Pressed != Arena::EMove::Dodge;
	if (bStrike || HeldInput(PC).bBlock || PC->WasInputKeyJustPressed(EKeys::MiddleMouseButton) || PC->WasInputKeyJustPressed(EKeys::Gamepad_RightThumbstick)) { bLookBack = true; }
	if (LookRest > 0.6 && FMath::Abs(LookTurn) < 8.0 && FMath::Abs(LookRise) < 6.0) { bLookBack = true; } // fareye çarpan rakibini gözden kaçırmasın
	if (!bLookBack) { return; }
	const double Left = FMath::Exp(-DeltaSeconds * 7.0);
	LookTurn *= Left;
	LookRise *= Left;
	if (FMath::Abs(LookTurn) < 0.5 && FMath::Abs(LookRise) < 0.5) { LookTurn = LookRise = 0; bLookBack = false; }
}

Arena::FInput AArenaGameMode::HeldInput(APlayerController* PC) const
{
	const auto Held = [PC](const FKey& A, const FKey& B) { return PC->IsInputKeyDown(A) || PC->IsInputKeyDown(B) ? 1.0 : 0.0; };
	const auto Stick = [PC](const FKey& Axis) { const double Value = PC->GetInputAnalogKeyState(Axis); return FMath::Abs(Value) > 0.2 ? Value : 0.0; };
	Arena::FInput In;
	In.Mx = FMath::Clamp(Held(EKeys::D, EKeys::Right) - Held(EKeys::A, EKeys::Left) + Stick(EKeys::Gamepad_LeftX), -1.0, 1.0);
	In.My = FMath::Clamp(Held(EKeys::W, EKeys::Up) - Held(EKeys::S, EKeys::Down) + Stick(EKeys::Gamepad_LeftY), -1.0, 1.0);
	In.bBlock = PC->IsInputKeyDown(EKeys::L) || PC->IsInputKeyDown(EKeys::LeftControl) || PC->IsInputKeyDown(EKeys::Gamepad_RightTrigger);
	return In;
}

void AArenaGameMode::Simulate(APlayerController* PC, float DeltaSeconds)
{
	Accumulator += DeltaSeconds;
	while (Accumulator >= FixedStep)
	{
		Accumulator -= FixedStep;
		Arena::FInput Inputs[2];
		if (Stage == EArenaStage::Fight)
		{
			Inputs[0] = bDuo ? DuoInput(PC, 0) : HeldInput(PC);
			if (!bDuo && SideOn()) { const double Across = Inputs[0].Mx; Inputs[0].Mx = -Inputs[0].My; Inputs[0].My = Across; } // yandan bakışta sağ tuş rakibe yürütür
			Inputs[0].Press = Pressed;
			if (LookTurn != 0) // tuşlar ekrana göre yürütür: W hep kameranın baktığı yöndür
			{
				const double Off = FMath::DegreesToRadians(LineYaw + LookTurn - BodyYaw(0)), Mx = Inputs[0].Mx, My = Inputs[0].My;
				Inputs[0].Mx = Mx * FMath::Cos(Off) + My * FMath::Sin(Off);
				Inputs[0].My = My * FMath::Cos(Off) - Mx * FMath::Sin(Off);
				Inputs[0].Turn = -FMath::DegreesToRadians(LookTurn); // çekirdekte açı ters yönde artar
			}
			if (!bPuppet) { Inputs[1] = bDuo ? DuoInput(PC, 1) : Brain->Think(Match, 1, FixedStep); }
			if (!bPuppet && bDuo) { Inputs[1].Press = PressedFoe; }
			Pressed = PressedFoe = Arena::EMove::None;
			for (int32 Index = 0; Index < 2; ++Index)
			{
				if (bDriven[Index]) { Inputs[Index].Mx = Drive[Index][0]; Inputs[Index].My = Drive[Index][1]; }
				if (Forced[Index] != Arena::EMove::None) { Inputs[Index].Press = Forced[Index]; Forced[Index] = Arena::EMove::None; }
			}
		}
		const bool bHeld = Match.Freeze > 0;
		Arena::Step(Match, Inputs, FixedStep);
		HandleEvents();
		if (bHeld) { continue; }
		PlayLater();
		for (FMount& Mount : Mounts) { Mount.Rear += FixedStep; }
	}
}

void AArenaGameMode::HandleEvents()
{
	const auto Say = [this](const FString& Text) { Callout = Text; CalloutTime = 1.f; };
	for (const Arena::FEvent& Event : Match.Events)
	{
		if (Event.Type == Arena::EEvent::Over)
		{
			if (Event.Who >= 0) { ++Wins[Event.Who]; }
			if (Event.Who >= 0 && !Match.bTimeUp && Wins[Event.Who] >= 2) { StartFinisher(); continue; }
			Stage = EArenaStage::RoundEnd;
			StageTime = 3.f;
			if (Event.Who >= 0 && !Match.bTimeUp)
			{
				const Arena::FFighter& Fallen = Match.F[1 - Event.Who];
				Fx->Sound(TEXT("Ko"), AArenaFighter::ToWorld(Fallen.X, Fallen.Z, 0.5));
				Fx->Impact(AArenaFighter::ToWorld(Fallen.X, Fallen.Z), 2.f);
			}
			Banner = Event.Who < 0 ? TEXT("YENİŞEMEDİLER") : Match.bTimeUp ? TEXT("VAKİT DOLDU") : TEXT("SIRTI YERE GELDİ");
			Fx->Sound(TEXT("DavulTek"), FVector(0, 0, 300));
			Fx->Sound(Event.Who < 0 || Match.bTimeUp ? TEXT("CrowdAww") : TEXT("CrowdCheer"), FVector(0, 0, 300), 1.f);
			Call(Event.Who < 0 ? TEXT("Berabere") : Match.bTimeUp ? TEXT("Vakit") : TEXT("Serdi"), 4.f, true, 0.35f);
			continue;
		}
		const Arena::FFighter& State = Match.F[Event.Who];
		AArenaFighter* Actor = Actors[Event.Who];
		const FVector Chest = AArenaFighter::ToWorld(State.X, State.Z, 1.25);
		switch (Event.Type)
		{
		case Arena::EEvent::Light:
		case Arena::EEvent::Heavy:
		{
			const Arena::FMoveDef& Move = Arena::MoveOf(*State.Def, Event.Move, Event.Combo);
			Actor->PlayMove(MoveKey(Event.Move, Event.Combo), Move.Windup + Move.Active + Move.Recover, false, Move.Kind == Arena::EKind::Melee ? Move.Windup + 0.025 : 0.0); // silah, isabetin sayıldığı anda değer
			Fx->Sound(Armed(Event.Who, Event.Type == Arena::EEvent::Light ? TEXT("Light") : TEXT("Heavy")), Chest);
			break;
		}
		case Arena::EEvent::Dodge:
			Actor->PlayMove(TEXT("Dodge"), 0.36);
			Cue(Event.Who, TEXT("Dodge"), Chest);
			break;
		case Arena::EEvent::Skill:
		{
			const Arena::FMoveDef& Move = Arena::MoveOf(*State.Def, Event.Move);
			int32 Whose = 0;
			Arena::EMove Slot = Event.Move;
			const Arena::FMoveDef& Real = Running(Event.Who, Event.Move, Whose, Slot);
			const bool bCopy = Move.Kind == Arena::EKind::Copy, bLands = Real.Kind != Arena::EKind::Counter; // taklitte değnek, asıl becerinin vurduğu anda uzanır
			Actor->PlayMove(MoveKey(Event.Move, 0), Real.Windup + Real.Active + Real.Recover, false, bCopy && bLands ? Real.Windup + 0.03 : 0.0, CopyContact);
			Forget(Event.Who);
			SkillSounds(Event.Who, Real, Whose, Slot, Event.Move == Arena::EMove::Special, Chest);
			Say(UTF8_TO_TCHAR(Move.Name));
			if (Event.Move == Arena::EMove::Special) { Punch = 0.7f; }
			break;
		}
		case Arena::EEvent::Hit:
			Forget(Event.Who);
			Actor->PlayMove(TEXT("Hit"), State.Dur);
			Cue(Event.Who, Event.Damage > 9 ? TEXT("HitHeavy") : TEXT("Hit"), Chest);
			if (!Wooden(1 - Event.Who) && (Match.F[1 - Event.Who].State == Arena::EState::Light || Match.F[1 - Event.Who].State == Arena::EState::Heavy)) { Fx->Sound(TEXT("Kesik"), Chest, 0.7f); } // çelik değdi
			if (Event.Damage > 9 && CrowdRest <= 0.f) { CrowdRest = 4.5f; Fx->Sound(TEXT("CrowdOoh"), FVector(0, 0, 300), 0.45f); }
			if (Event.Damage > 9) { Fx->Impact(Chest, 1.f); }
			Shake = FMath::Max(Shake, Event.Damage > 9 ? 1.f : 0.35f);
			Suffer(Event.Who, Event.Damage);
			CallHit(Event.Who, Event.Damage);
			break;
		case Arena::EEvent::Whiff:
			if (FMath::FRand() < 0.3f) { Call(TEXT("Bosa"), 7.f); }
			break;
		case Arena::EEvent::Miss:
			if (FMath::FRand() < 0.5f) { Call(TEXT("Bosa"), 7.f); }
			break;
		case Arena::EEvent::Block:
		{
			FVector Spot, Way;
			Actors[1 - Event.Who]->Contact(*Actor, Spot, Way);
			const bool bWood = Wooden(0) || Wooden(1);
			if ((Event.Who == 0 ? Player : Rival) == EHero::Battal) { Fx->Sound(Armed(1 - Event.Who, TEXT("Kalkan")), Chest); } // demir göbekli kalkan
			else if (!Actor->PlayCue(TEXT("Block"), Chest)) { Fx->Sound(bWood ? TEXT("BlockTahta") : TEXT("Block"), Chest, 0.8f); }
			Fx->Sparks(Spot, -Way, bWood ? 5 : 14, bWood);
			Actor->Flinch(Way, 0.22f);
			Shake = FMath::Max(Shake, 0.25f);
			break;
		}
		case Arena::EEvent::Break:
			Actor->PlayMove(TEXT("Hit"), State.Dur);
			Cue(Event.Who, TEXT("HitHeavy"), Chest);
			Say(TEXT("Siperi dağıldı!"));
			{
				FVector Spot, Way;
				Actors[1 - Event.Who]->Contact(*Actor, Spot, Way);
				Fx->Sparks(Spot, Way, Wooden(0) || Wooden(1) ? 9 : 22, Wooden(0) || Wooden(1));
				Actor->Flinch(Way, 1.f);
				if ((Event.Who == 0 ? Player : Rival) == EHero::Battal) { Fx->Sound(Armed(1 - Event.Who, TEXT("Kalkan")), Chest, 1.2f); }
			}			Shake = 0.8f;
			break;
		case Arena::EEvent::Parry:
			if (Match.F[1 - Event.Who].State == Arena::EState::Stun) { Forget(1 - Event.Who); }
			Fx->Sound(Wooden(0) || Wooden(1) ? TEXT("ParryTahta") : TEXT("Parry"), Chest);
			Say(TEXT("Maşallah!"));
			{
				FVector Spot, Way;
				Actors[1 - Event.Who]->Contact(*Actor, Spot, Way);
				Fx->Sparks(Spot, -Way, Wooden(0) || Wooden(1) ? 8 : 26, Wooden(0) || Wooden(1));
				Shake = FMath::Max(Shake, 0.5f);
			}			Call(TEXT("Savus"), 5.f);
			if (CrowdRest <= 0.f) { CrowdRest = 5.f; Fx->Sound(TEXT("CrowdOoh"), FVector(0, 0, 300), 0.7f); }
			break;
		case Arena::EEvent::Countered:
			if (Event.Move != Arena::EMove::None) { Fx->Sound(TEXT("Kazan"), Chest, 0.6f); } // uzaktan gelene karşılık: yavru kazan çekirdekte mermidir, SyncEffects çizer
			else { Cue(Event.Who, TEXT("Parry"), Chest); }
			Say(TEXT("Karşılık!"));
			Actor->PlayMove(TEXT("Counter"), 0.6);
			if (UStaticMesh* Thing = Event.Move == Arena::EMove::None ? Actor->Thrown(TEXT("Counter")) : nullptr) // kazan doğurur, yavrusu rakibe çarpar
			{
				const Arena::FFighter& Foe = Match.F[1 - Event.Who];
				const FVector To = AArenaFighter::ToWorld(Foe.X, Foe.Z, 1.2), Way = (To - Chest).GetSafeNormal2D();
				Fx->Hurl(Thing, Chest + Way * 58.0, To - Way * 24.0, 0.13f, TEXT("Kazan"));
			}
			break;
		case Arena::EEvent::Pulse:
			for (const Arena::FRing& Ring : Match.Rings)
			{
				if (Ring.Owner != Event.Who || !Ring.bOn || Ring.T > FixedStep * 1.5) { continue; }
				const FVector Foot = AArenaFighter::ToWorld(Ring.X, Ring.Z);
				const int32 Whose = Ring.Def == &Match.F[1 - Event.Who].Def->Special || Ring.Def == &Match.F[1 - Event.Who].Def->S2 ? 1 - Event.Who : Event.Who; // taklit edilen dalganın sesi sahibininkidir
				if (Ring.Def == &Match.F[Whose].Def->Special) // kepçenin değdiği yerden su sıçrar
				{
					Fx->Splash(Foot + Actor->GetActorForwardVector() * 58.0, 16, 300.f);
					if (!Actors[Whose]->PlayCue(TEXT("SpecialPulse"), Foot)) { Fx->Sound(TEXT("Splash1"), Foot, 0.8f); }
				}
				else
				{
					Fx->Gust(Foot, static_cast<float>(Ring.Def->MaxRadius * 100.0));
					Actors[Whose]->PlayCue(TEXT("S2Pulse"), Chest);
				}
			}
			break;
		case Arena::EEvent::Slip:
			Say(TEXT("Hoop!"));
			break;
		case Arena::EEvent::Crash:
			Shake = 1.6f;
			Fx->Sound(TEXT("Crash"), Chest);
			CrowdRest = 2.5f;
			Fx->Sound(TEXT("CrowdGasp"), FVector(0, 0, 300), 0.9f);
			Say(TEXT("Vay anam vay!"));
			Fx->Impact(Chest, 2.f);
			break;
		case Arena::EEvent::Cast:
		{
			int32 Whose = 0;
			Arena::EMove Slot = Event.Move;
			Running(Event.Who, Event.Move, Whose, Slot);
			if (const Arena::FMoveDef& Shot = Arena::MoveOf(*Match.F[Whose].Def, Slot); Shot.Kind == Arena::EKind::Drop) // yaylar göğe boşalır, oklar ıslık çalarak iner
			{
				Fx->Sound(TEXT("YayAt"), Chest);
				for (int32 Pass = 0; Pass < 3; ++Pass) { After(Event.Who, TEXT("OkGec"), 0.25 + Pass * 0.3, 0.8f); }
			}
			if (Slot != Arena::EMove::S1) { break; }
			Actors[Whose]->PlayCue(TEXT("S1Cast"), Chest); // sapan, taş elden çıkınca şaklar
			if ((Whose == 0 ? Player : Rival) == EHero::Yeniceri) // tüfek ancak ateş alınca patlar
			{
				Fx->Sound(TEXT("Musket"), Chest);
				Fx->Puff(Chest + Actor->GetActorForwardVector() * 80.0, FLinearColor(0.55f, 0.55f, 0.53f), 9, 170.f, 34.f);
			}
			break;
		}
		case Arena::EEvent::Splat: // gökten inen ok yere saplanır
			if (const Arena::FMoveDef* Spell = Match.F[1 - Event.Who].Spell; Spell && Spell->Kind == Arena::EKind::Drop) { Fx->Sound(TEXT("Ok"), Chest, 0.7f); }
			break;
		case Arena::EEvent::Empty:
			if (Event.Who == 0) { Say(TEXT("Takat yetmiyor")); }
			break;
		default:
			break;
		}
	}
	Match.Events.clear();
}

void AArenaGameMode::ShowPiece(TSet<int32>& Live, int32 Id, UStaticMesh* Shape, const FLinearColor& Color, const FVector& Where, const FRotator& Turn, const FVector& Size)
{
	Live.Add(Id);
	TObjectPtr<UStaticMeshComponent>& Piece = Pieces.FindOrAdd(Id);
	if (!Piece)
	{
		Piece = NewObject<UStaticMeshComponent>(EffectRoot);
		Piece->SetupAttachment(EffectRoot->GetRootComponent());
		Piece->SetMobility(EComponentMobility::Movable);
		Piece->SetStaticMesh(Shape);
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		if (Shape == Sphere || Shape == Cube) // hazır modellerin kendi malzemesi var
		{
			UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(BaseMaterial, this);
			Material->SetVectorParameterValue(TEXT("Color"), Color);
			Piece->SetMaterial(0, Material);
		}
		Piece->RegisterComponent();
	}
	Piece->SetWorldLocationAndRotation(Where, Turn);
	Piece->SetWorldScale3D(Size);
}

// Aşkar: çağırmanın sonunda arkadan gelir, hücumda koşar, çarpınca şaha kalkar, tozla kaybolur.
// Yeri de adımı da çekirdeğin saatinden çıkar: vuruş donunca ve ağır çekimde toynak yerle birlikte durur.
void AArenaGameMode::SyncMounts()
{
	const FLinearColor Dusty(0.40f, 0.36f, 0.30f);
	const Arena::FCharge& Horse = Match.Charge;
	const bool bLive = Stage == EArenaStage::Fight || Stage == EArenaStage::RoundEnd;
	for (int32 Index = 0; Index < 2; ++Index)
	{
		AArenaFighter* Actor = Actors[Index];
		if (!Actor->HasMount()) { continue; }
		FMount& Mount = Mounts[Index];
		const Arena::FFighter& State = Match.F[Index];
		const bool bMine = Horse.bActive && Horse.Owner == Index;
		const double Due = State.State == Arena::EState::Call && !State.bHit && State.Spell ? State.T + FixedStep - State.Spell->Windup : -1.0; // hücumun saati, başlamadan eksi
		const ERide Was = Mount.Phase;
		if (!bLive) { Mount.Phase = ERide::Away; }
		else if (Due >= -RideLead) { Mount.Phase = ERide::Come; }
		else if (bMine && !Horse.bDone) { Mount.Phase = ERide::Run; }
		else if (Was == ERide::Rear ? Mount.Rear < Actor->MountEnd() : bMine && Was != ERide::Away) { Mount.Phase = ERide::Rear; }
		else { Mount.Phase = ERide::Away; }

		const bool bCome = Mount.Phase == ERide::Come, bCalled = bCome && Was != ERide::Come;
		if (Was != ERide::Away && (Mount.Phase == ERide::Away || bCalled)) { Fx->Puff(Mount.Spot, Dusty, 10, 240.f, 60.f); }
		if (Mount.Phase == ERide::Away)
		{
			if (Was != ERide::Away) { Actor->Unmount(); }
			continue;
		}
		const double Before = Mount.Gait;
		if (Mount.Phase == ERide::Rear) { if (Was != ERide::Rear) { Mount.Rear = Horse.T; } }
		else
		{
			Mount.Gait = bCome ? Due : Horse.T;
			Mount.Side = RideAside * (1.0 - FMath::SmoothStep(0.0, RideSettle, Mount.Gait)); // dövüşçünün içinden geçmesin
		}
		if (bCome || bMine) // sonrasında durduğu yerde kalır
		{
			Mount.Way = bCome ? FVector(FMath::Sin(State.Face), FMath::Cos(State.Face), 0) : FVector(Horse.Dx, Horse.Dz, 0);
			const FVector Line = bCome ? AArenaFighter::ToWorld(State.X, State.Z) + Mount.Way * ((RideAhead + RideSpeed * Mount.Gait) * 100.0) : AArenaFighter::ToWorld(Horse.X, Horse.Z);
			Mount.Spot = Line + FVector(Mount.Way.Y, -Mount.Way.X, 0) * (Mount.Side * 100.0); // kamera sağ omuzda, at soldan gelir
		}
		if (bCalled) { Fx->Puff(Mount.Spot, Dusty, 8, 200.f, 60.f); }
		else if (const int32 Hoof = Mount.Phase == ERide::Rear ? INDEX_NONE : Actor->MountStep(Before, Mount.Gait); Hoof != INDEX_NONE)
		{
			Fx->Puff(Mount.Spot, Dusty, 2, 90.f, 26.f);
			if (Hoof == 0) { Fx->Sound(TEXT("Dortnal"), Mount.Spot); }
		}
		Actor->Ride(Mount.Spot, Mount.Way.Rotation().Yaw, Mount.Gait, Mount.Phase == ERide::Rear ? Mount.Rear : -1.0);
	}
}

void AArenaGameMode::SyncEffects()
{
	for (int32 Who = 0; Who < 2 && Stage == EArenaStage::Fight; ++Who)
	{
		FVector Was[2], Now[2];
		const float Step = Actors[Who] ? Actors[Who]->Swung(Was, Now) : 0.f;
		if (Step > 0.f) { Fx->Slash(Was, Now, Wooden(Who) ? 0.55f : 1.f, Step); }
	}
	TSet<int32> Live;
	float Light = 0.f;
	const FLinearColor Glow(1.f, 0.55f, 0.15f);
	for (const Arena::FShot& Shot : Match.Shots)
	{
		if (Shot.bFall && !Shot.bSet) { continue; }
		FLinearColor Color(0.35f, 0.32f, 0.30f);
		FVector Size(0.18, 0.18, 0.18);
		switch (Shot.Shape)
		{
		case Arena::EShape::Whip: Color = FLinearColor(0.12f, 0.05f, 0.02f); Size = FVector(1.8, 0.06, 0.06); break;
		case Arena::EShape::Arrow: Color = FLinearColor(0.10f, 0.08f, 0.07f); Size = FVector(0.05, 0.05, 0.8); break;
		default: break;
		}
		const double Drop = Shot.bFall ? FMath::Max(0.0, (0.15 - Shot.T) / 0.5) : 0.0;
		const bool bArrow = Shot.Shape == Arena::EShape::Arrow && ArrowMesh;
		const FRotator Slant(24.0, Actors[Shot.Owner]->GetActorRotation().Yaw + (Shot.Id % 5) * 7.0 - 14.0, 0.0); // oklar Attila'nın arkasından, hep aynı yönden gelir
		const FVector Where = bArrow ? AArenaFighter::ToWorld(Shot.X, Shot.Z, 0.0) + Slant.RotateVector(FVector(0, 0, 1)) * (Drop * 950.0) : AArenaFighter::ToWorld(Shot.X, Shot.Z, Shot.bFall ? 0.15 + Drop * Drop * 5.0 : 1.25);
		const FRotator Turn = Shot.bFall ? FRotator(12.0, 0.0, 0.0) : FVector(Shot.Dx, Shot.Dz, 0).Rotation();
		if (UStaticMesh* Small = Shot.Def->Kind == Arena::EKind::Counter ? Pup() : nullptr)
		{
			PupWay = FVector(Shot.Dx, Shot.Dz, 0);
			ShowPiece(Live, Shot.Id, Small, Color, Where, FRotator(-620.0 * Shot.T, PupWay.Rotation().Yaw + 90.0 * Shot.T, 140.0 * Shot.T), FVector(1, 1, 1));
			continue;
		}
		if (Shot.Shape == Arena::EShape::Whip && Actors[Shot.Owner]->Lash(Where)) // atış ipin ucudur
		{
			if (const int32 Beat = FMath::FloorToInt32(Shot.T / 0.03); Beat != LashBeat[Shot.Owner]) { LashBeat[Shot.Owner] = Beat; Fx->Puff(Where, FLinearColor(0.62f, 0.54f, 0.42f), 1, 45.f, 11.f); } // ucun geçtiği yerde ince toz izi
			continue;
		}
		ShowPiece(Live, Shot.Id, bArrow ? ArrowMesh.Get() : Sphere.Get(), Color, Where, bArrow ? Slant : Turn, bArrow ? ArrowSize : Size);
	}
	for (const Arena::FTrap& Trap : Match.Traps)
	{
		ShowPiece(Live, Trap.Id, Sphere, FLinearColor(0.9f, 0.7f, 0.05f), AArenaFighter::ToWorld(Trap.X, Trap.Z, 0.03), FRotator::ZeroRotator, FVector(0.42, 0.42, 0.06));
	}
	if (Match.Charge.bActive && !Actors[Match.Charge.Owner]->HasMount()) // kendi atı olmayanın hücumu
	{
		const Arena::FCharge& Horse = Match.Charge;
		const double Leap = HorseMesh ? 0.12 * FMath::Abs(FMath::Sin(Horse.T * 11.0)) : 0.95;
		if (const int32 Beat = FMath::FloorToInt32(Horse.T * 11.0 / UE_PI); !Horse.bDone && Beat != Gallop) { Gallop = Beat; Fx->Sound(TEXT("Dortnal"), AArenaFighter::ToWorld(Horse.X, Horse.Z)); } // ayakları yere değdiği an
		ShowPiece(Live, Horse.Id, HorseMesh ? HorseMesh.Get() : Cube.Get(), FLinearColor(0.16f, 0.07f, 0.03f), AArenaFighter::ToWorld(Horse.X, Horse.Z, Leap), FVector(Horse.Dx, Horse.Dz, 0).Rotation(), HorseMesh ? FVector(1, 1, 1) : FVector(2.3, 0.6, 1.5));
	}
	else { Gallop = -1; }
	for (auto It = Pieces.CreateIterator(); It; ++It)
	{
		if (UStaticMesh* Small = !Live.Contains(It.Key()) && It.Value() && Stage != EArenaStage::Intro && Stage != EArenaStage::Menu ? Pup() : nullptr; Small && It.Value()->GetStaticMesh() == Small)
		{
			const FVector Here = It.Value()->GetComponentLocation();
			Fx->Hurl(Small, Here - PupWay * 4.0, Here, 0.02f, TEXT("Kazan")); // çarptı: çınlar, seker, yere düşer
		}
		else if (!Live.Contains(It.Key()) && It.Value() && ArrowMesh && It.Value()->GetStaticMesh() == ArrowMesh && (Stage == EArenaStage::Fight || Stage == EArenaStage::RoundEnd)) // inen ok yerde saplı kalır
		{
			const FVector Here = It.Value()->GetComponentLocation();
			const FRotator Slant = It.Value()->GetComponentRotation();
			Fx->Pierce(ArrowMesh, FVector(Here.X, Here.Y, 0.0), Slant, 0.f, 1.4f, ArrowSize);
			for (int32 Extra = 0; Extra < 2; ++Extra) // yağmur sık görünsün diye çevreye düşen oklar; vuruşu kurallardaki ok yapar
			{
				const double Angle = It.Key() * 2.4 + Extra * 3.3, Far = 45.0 + ((It.Key() * 37 + Extra * 53) % 60);
				Fx->Pierce(ArrowMesh, FVector(Here.X + FMath::Cos(Angle) * Far, Here.Y + FMath::Sin(Angle) * Far, 0.0), FRotator(Slant.Pitch - 3.0 + Extra * 5.0, Slant.Yaw, 0.0), 0.10f + Extra * 0.11f, 1.3f, ArrowSize);
			}
		}
		if (!Live.Contains(It.Key())) { if (It.Value()) { It.Value()->DestroyComponent(); } It.RemoveCurrent(); }
	}
	for (const Arena::FRing& Ring : Match.Rings)
	{
		if (Ring.T < 0) { continue; }
		const bool bWave = Ring.Def->Count > 1; // düdüğün tozu Pulse anında savrulur, maya dalgası burada ilerler
		if (bWave ? Fx->Wave(Ring.Id, AArenaFighter::ToWorld(Ring.X, Ring.Z), Ring.R * 100.0, Ring.Def->MaxRadius * 100.0) : Fx->HasCloud()) { continue; }
		MagicLight->SetWorldLocation(AArenaFighter::ToWorld(Ring.X, Ring.Z, 1.0));
		Light = FMath::Max(Light, static_cast<float>(160.0 * (1.0 - Ring.R / Ring.Def->MaxRadius)));
	}
	MagicLight->SetLightColor(Glow);
	MagicLight->SetIntensity(Light);
	if (MagicLight->IsVisible() != (Light > 0.f)) { MagicLight->SetVisibility(Light > 0.f); }
}

// Dövüşçünün kendi sesi varsa onu, yoksa ortak sesi çalar.
void AArenaGameMode::Cue(int32 Who, FName Key, const FVector& Where, float Volume)
{
	if (!Actors[Who]->PlayCue(Key, Where)) { Fx->Sound(Key, Where, Volume); }
}

bool AArenaGameMode::Wooden(int32 Who) const { return (Who == 0 ? Player : Rival) <= EHero::Hoca; }

FName AArenaGameMode::Armed(int32 Who, const TCHAR* Key) const { return Wooden(Who) ? FName(*FString::Printf(TEXT("%sTahta"), Key)) : FName(Key); }

void AArenaGameMode::After(int32 Who, FName Key, double Wait, float Volume) { Later.Add({ Who, FMath::Max(0.0, Wait), Key, Volume }); }

void AArenaGameMode::Forget(int32 Who) { Later.RemoveAll([Who](const FLater& One) { return One.Who == Who; }); }

void AArenaGameMode::PlayLater()
{
	for (int32 Index = Later.Num() - 1; Index >= 0; --Index)
	{
		Later[Index].Wait -= FixedStep;
		if (Later[Index].Wait > 0) { continue; }
		const FLater Now = Later[Index];
		Later.RemoveAt(Index);
		Fx->Sound(Now.Key, AArenaFighter::ToWorld(Match.F[Now.Who].X, Match.F[Now.Who].Z, 1.25), Now.Volume);
	}
}

const Arena::FMoveDef& AArenaGameMode::Running(int32 Who, Arena::EMove Asked, int32& Whose, Arena::EMove& Slot) const
{
	const Arena::FFighter& State = Match.F[Who];
	const Arena::FMoveDef* Now = State.State == Arena::EState::Skill ? State.Move : State.Spell;
	Whose = Who;
	Slot = Asked;
	for (const int32 One : { 0, 1 })
	{
		for (const Arena::EMove Key : { Arena::EMove::S1, Arena::EMove::S2, Arena::EMove::Special })
		{
			if (Now && Now == &Arena::MoveOf(*Match.F[One].Def, Key)) { Whose = One; Slot = Key; }
		}
	}
	return Now ? *Now : Arena::MoveOf(*State.Def, Asked);
}

// Her savurmanın en gür anı, çekirdekte vuruşun işlediği âna denk gelir.
void AArenaGameMode::SkillSounds(int32 Who, const Arena::FMoveDef& Real, int32 Whose, Arena::EMove Slot, bool bSpecial, const FVector& Chest)
{
	const bool bOwn = Actors[Whose]->PlayCue(MoveKey(Slot, 0), Chest);
	if (bSpecial && !bOwn) // özel hareketin vurgusu: biri başlarken, biri vururken
	{
		Fx->Sound(TEXT("Vurgu"), Chest, 0.7f);
		if (Real.Kind != Arena::EKind::Counter) { After(Who, TEXT("Vurgu"), Real.Windup, 1.f); }
	}
	if (Real.Kind == Arena::EKind::Melee)
	{
		if (Real.Hits == 0) { After(Who, Armed(Who, TEXT("Heavy")), Real.Windup + 0.05 - HeavyPeak); }
		for (int32 Turn = 0; Turn < Real.Hits; ++Turn) { After(Who, Armed(Who, TEXT("Savur")), Real.Windup + Turn * Real.Active / Real.Hits * 0.9 - SavurPeak); }
	}
	else if (!bOwn && Real.Kind == Arena::EKind::Shot) { After(Who, TEXT("Savur"), Real.Windup - SavurPeak); }
}

UStaticMesh* AArenaGameMode::Pup() const
{
	for (const AArenaFighter* Actor : Actors) { if (UStaticMesh* Small = Actor ? Actor->Thrown(TEXT("Counter")) : nullptr) { return Small; } }
	return nullptr;
}

void AArenaGameMode::SyncSteps()
{
	for (int32 Index = 0; Index < 2; ++Index)
	{
		const Arena::FFighter& State = Match.F[Index];
		const FVector Here = AArenaFighter::ToWorld(State.X, State.Z);
		const bool bWalking = Stage == EArenaStage::Fight && (State.State == Arena::EState::Idle || State.State == Arena::EState::Block);
		if (bWalking) { Walked[Index] += FVector::Dist2D(Here, LastStep[Index]); }
		LastStep[Index] = Here;
		if (Walked[Index] > 85.0) { Walked[Index] = 0; Fx->Step(Here); }
	}
}

void AArenaGameMode::EndMatch()
{
	Stage = EArenaStage::MatchEnd;
	Open(EArenaPage::Home);
	ArenaPads::Rest();
	const bool bWon = bDuo || Wins[0] > Wins[1]; // iki kişilikte kazanan hep ekranın başındadır
	Banner = bWon ? TEXT("ER MEYDANI SENİN") : TEXT("KISMET BAŞKA SEFERE");
	Fx->Sound(bWon ? TEXT("Zafer") : TEXT("DavulTek"), FVector(0, 0, 300), 0.85f);
	Fx->Sound(bWon ? TEXT("CrowdWin") : TEXT("CrowdAww"), FVector(0, 0, 300), 0.95f);
	Call(bWon ? TEXT("Kazandi") : TEXT("Kaybetti"), 6.f, true, 1.f);
}

void AArenaGameMode::StartFinisher()
{
	Stage = EArenaStage::Finisher;
	SceneTime = 0.f;
	Later.Reset();
	bScene = true;
	Match.Shots.clear();
	Match.Traps.clear();
	Match.Rings.clear();
	Match.Charge.bActive = false;
	Banner.Reset();
	Callout = FinisherName(Match.Winner == 0 ? Player : Rival);
	CalloutTime = 2.6f;
	Punch = 0.7f;
	Actors[Match.Winner]->PlayMove(TEXT("Finisher"), 0);
	if ((Match.Winner == 0 ? Player : Rival) == EHero::Attila) // kamera dövüş açısından dönmez, doğrudan yüzüne kesilir; kesme anında araları açılır: kılıç rakibe değmesin, atlılara yer kalsın
	{
		bSnapCamera = true;
		constexpr double Room = 3.2;
		Arena::FFighter& Star = Match.F[Match.Winner];
		Arena::FFighter& Prey = Match.F[1 - Match.Winner];
		const double Dx = Prey.X - Star.X, Dz = Prey.Z - Star.Z, Far = FMath::Max(0.01, FMath::Sqrt(Dx * Dx + Dz * Dz)), Back = FMath::Max(0.0, Room - Far);
		Prey.X += Dx / Far * Back;
		Prey.Z += Dz / Far * Back;
		const double Edge = FMath::Sqrt(Prey.X * Prey.X + Prey.Z * Prey.Z);
		if (Edge > Arena::Limit) { Prey.X *= Arena::Limit / Edge; Prey.Z *= Arena::Limit / Edge; }
		const double Left = FMath::Max(0.0, Room - FMath::Sqrt(FMath::Square(Prey.X - Star.X) + FMath::Square(Prey.Z - Star.Z))); // rakibin arkasında yer yoksa Attila geriler
		Star.X -= Dx / Far * Left;
		Star.Z -= Dz / Far * Left;
	}
	if ((Match.Winner == 0 ? Player : Rival) == EHero::Yeniceri)
	{
		Callout = TEXT("BİSMİŞAH!");
		CalloutTime = CorpsMoments[0];
		Fx->Sound(TEXT("VoEndYeniceri"), FVector(0, 0, 300), 1.f, true);
	}
	else { Fx->Sound(TEXT("Special"), AArenaFighter::ToWorld(Match.F[Match.Winner].X, Match.F[Match.Winner].Z, 1.0), 0.7f); }
}

Arena::FFighter AArenaGameMode::Shown(int32 Index, double& Height) const
{
	Arena::FFighter State = Match.F[Index];
	if (!bScene) { return State; }
	const int32 Hero = Match.Winner == 0 ? Player : Rival;
	const double T = SceneTime;
	State.T = T;
	if (Index == Match.Winner && Hero == EHero::Yeniceri && T < SlapMoment + 0.6) // elini kaldırır, bekler, yapıştırır
	{
		State.State = Arena::EState::Heavy;
		State.Move = &State.Def->Special;
		State.T = T < SlapMoment ? FMath::Min(T, State.Move->Windup * 0.95) : State.Move->Windup + (T - SlapMoment) * 0.25;
		return State;
	}
	if (Index == Match.Winner && Hero == EHero::Battal && T < 1.6) // kalkanıyla yüklenir
	{
		State.State = Arena::EState::Heavy;
		State.Move = &State.Def->S2;
		State.T = T < 1.0 ? FMath::Min(T, State.Move->Windup * 0.95) : State.Move->Windup + (T - 1.0) * 0.45;
		return State;
	}
	if (Index == Match.Winner) { State.State = T > 3.4 ? Arena::EState::Win : Arena::EState::Idle; return State; }
	const Arena::FFighter& Star = Match.F[Match.Winner];
	const double Dx = State.X - Star.X, Dz = State.Z - Star.Z, Far = FMath::Max(0.01, FMath::Sqrt(Dx * Dx + Dz * Dz));
	const double Fall = Hero == EHero::Battal ? WallFall : Hero == EHero::Yeniceri ? SlapMoment : 2.5;
	State.State = T < Fall || Hero == EHero::Hoca ? Arena::EState::Stun : Arena::EState::Ko;
	State.Dur = FinisherTime(Hero);
	double Back = 0;
	switch (Hero)
	{
	case EHero::Keloglan: Back = 1.6 * FMath::Clamp((T - 2.5) / 0.35, 0.0, 1.0); break;
	case EHero::Hoca: Height = -2.1 * FMath::Square(FMath::Clamp((T - 1.0) / 2.6, 0.0, 1.0)); break; // göle batar
	case EHero::Battal: Back = 3.0 * FMath::Clamp((T - 1.0) / 0.6, 0.0, 1.0); break;
	case EHero::Yeniceri: // tokadın şiddetiyle havada savrulur
	{
		const double Flight = FMath::Clamp((T - SlapMoment) / 0.75, 0.0, 1.0);
		Back = 4.2 * Flight;
		Height = 1.3 * 4.0 * Flight * (1.0 - Flight);
		State.Face += Flight * 9.0;
		break;
	}
	default: break;
	}
	State.X += Dx / Far * Back;
	State.Z += Dz / Far * Back;
	const double Edge = FMath::Sqrt(State.X * State.X + State.Z * State.Z); // sahne de dövüş alanında kalır
	if (Edge > Arena::Limit) { State.X *= Arena::Limit / Edge; State.Z *= Arena::Limit / Edge; }
	return State;
}

// Bitiriciler olay olay ilerler. Karakter animasyonları gelince "Finisher" montajı aynı süreye oturtulur.
void AArenaGameMode::PlayFinisher(float DeltaSeconds)
{
	const float Before = SceneTime;
	SceneTime += DeltaSeconds;
	const auto At = [this, Before](float Moment) { return Before < Moment && SceneTime >= Moment; };
	const int32 Hero = Match.Winner == 0 ? Player : Rival;
	double Unused = 0;
	const Arena::FFighter Loser = Shown(1 - Match.Winner, Unused);
	const Arena::FFighter& Star = Match.F[Match.Winner];
	const FVector Fallen = AArenaFighter::ToWorld(Loser.X, Loser.Z), From = AArenaFighter::ToWorld(Star.X, Star.Z);
	const FVector Toward = (Fallen - From).GetSafeNormal2D(), Aside(-Toward.Y, Toward.X, 0);
	if (At(Hero == EHero::Battal ? WallFall + 0.5f : Hero == EHero::Yeniceri ? SlapMoment + 0.75f : Hero == EHero::Hoca ? 3.5f : 2.5f)) { Fx->Sound(TEXT("CrowdCheer"), FVector(0, 0, 300), 1.f); Call(TEXT("Serdi"), 4.f, true, 0.35f); } // rakip serilince meydan coşar
	const auto Blow = [this, &Fallen](float Power)
	{
		Shake = 1.6f;
		Fx->Sound(TEXT("HitHeavy"), Fallen + FVector(0, 0, 100));
		if (Power >= 2.f) { Fx->Sound(TEXT("Ko"), Fallen); }
		Fx->Impact(Fallen, Power);
	};
	switch (Hero)
	{
	case EHero::Keloglan: // iki elma başa düşer, üçüncüsü değnekle vurulur
		if (At(0.4f)) { Fx->Throw(TEXT("Apple"), Fallen + FVector(0, 0, 620), FVector(0, 0, -200), 1.6f, 2.5f, 980.f); }
		if (At(1.2f)) { Fx->Throw(TEXT("Apple"), Fallen + FVector(0, 0, 620), FVector(0, 0, -200), 1.6f, 2.5f, 980.f); }
		if (At(1.17f) || At(1.97f)) { Fx->Sound(TEXT("Hit"), Fallen + FVector(0, 0, 170)); Shake = 0.5f; }
		if (At(1.5f)) { Fx->Throw(TEXT("Apple"), From + Toward * 55.0 + FVector(0, 0, 480), FVector(0, 0, -100), 1.6f, 0.78f, 980.f); }
		if (At(2.02f)) { Fx->Sound(TEXT("HeavyTahta"), From, 1.f, true); } // değnek elmaya 2,28'de değer
		if (At(2.28f))
		{
			Fx->Sound(TEXT("Hit"), From + Toward * 55.0 + FVector(0, 0, 130));
			Fx->Throw(TEXT("Apple"), From + Toward * 55.0 + FVector(0, 0, 130), Toward * FMath::Max(200.0, (FVector::Dist2D(From, Fallen) - 55.0) / 0.22), 1.6f, 0.22f, 0.f);
		}
		if (At(2.5f)) { Fx->Dust(Fallen + FVector(0, 0, 120), FLinearColor(0.6f, 0.03f, 0.02f), 14, 320.f); Blow(2.f); }
		break;
	case EHero::Hoca: // zemin göle döner, rakip batar
	{
		const FVector Ladle = From + Toward * 60.0;
		if (At(0.5f)) { bLake = Fx->Pond(Ladle, 940.0, From + Toward * 48.0, Toward); Fx->Splash(Ladle, 12, 240.f); }
		for (int32 Wave = 0; Wave < 9; ++Wave)
		{
			if (At(0.5f + Wave * 0.38f))
			{
				if (bLake) { Fx->Stir(Wave < 2 ? Ladle : Fallen, Wave < 2 ? 1.1f : 2.0f); }
				else { Fx->Ripple(Wave < 2 ? From + Toward * (90.0 + Wave * 60.0) : Fallen, Wave < 2 ? 140.f : 230.f, 1.5f); }
				if (Wave > 1) { Fx->Splash(Fallen, 8, 190.f); }
				Fx->Sound(Wave % 2 ? TEXT("Splash1") : TEXT("Splash2"), Fallen, 0.8f);
			}
		}
		if (At(3.5f)) { Fx->Splash(Fallen, 44, 470.f); if (bLake) { Fx->Stir(Fallen, 4.5f); } else { Fx->Ripple(Fallen, 420.f, 2.f); } Shake = 0.7f; }
		if (bLake && (At(4.1f) || At(4.7f))) { Fx->Stir(Fallen, 1.f); } // son kabarcıklar
		break;
	}
	case EHero::Battal: // sur yükselir, rakip ona çarpar, sur üstüne yıkılır
		if (At(WallRise))
		{
			const float Now = SceneTime;
			SceneTime = WallHit; // rakibin duracağı yer
			const Arena::FFighter Last = Shown(1 - Match.Winner, Unused);
			SceneTime = Now;
			const FVector Foot = AArenaFighter::ToWorld(Last.X, Last.Z) + Toward * 58.0;
			Fx->Wall(Foot, Toward, WallFall - WallRise);
			Fx->Puff(Foot, FLinearColor(0.40f, 0.36f, 0.30f), 14, 300.f, 44.f);
			Fx->Sound(TEXT("Ko"), Foot, 0.7f);
			Shake = 0.8f;
		}
		if (At(1.0f)) { Fx->Sound(TEXT("Block"), Fallen, 1.2f); Shake = 1.f; }
		if (At(WallHit)) { Blow(1.f); Fx->Rubble(Fallen + Toward * 25.0 + FVector(0, 0, 90), 8, 260.f); }
		if (At(WallFall))
		{
			Fx->Sound(TEXT("Crash"), Fallen);
			Fx->Rubble(Fallen + Toward * 40.0 + FVector(0, 0, 160), 20, 360.f);
		}
		if (At(WallFall + 0.5f))
		{
			Blow(2.f);
			Fx->Puff(Fallen + FVector(0, 0, 60), FLinearColor(0.40f, 0.36f, 0.30f), 24, 520.f, 60.f);
		}
		break;
	case EHero::Yeniceri: // ağa haykırır, ocak karşılık verir, tokat iner
		if (At(CorpsMoments[0])) { Callout = TEXT("ALLAH! ALLAH!"); CalloutTime = SlapMoment - CorpsMoments[0]; }
		if (At(CorpsMoments[0]) || At(CorpsMoments[1])) { Shake = 0.7f; }
		if (At(SlapMoment))
		{
			Callout = FinisherName(Hero);
			CalloutTime = 2.2f;
			Shake = 2.4f;
			Punch = 0.7f;
			Fx->Sound(TEXT("Slap"), Fallen + FVector(0, 0, 160));
			Fx->Puff(Fallen + FVector(0, 0, 160), FLinearColor(0.75f, 0.72f, 0.65f), 10, 420.f, 26.f);
		}
		if (At(SlapMoment + 0.75f)) { Fx->Sound(TEXT("Ko"), Fallen); Fx->Impact(Fallen, 2.f); Shake = 1.6f; }
		break;
	default: // hava kararır, gölge atlılar geçer
		if (Set) { Set->Dim(0.72f * FMath::Clamp(SceneTime * 1.25f, 0.f, 1.f) * FMath::Clamp((4.6f - SceneTime) * 1.6f, 0.f, 1.f)); }
		if (At(1.f)) { Fx->Sound(TEXT("Thunder"), Fallen, 0.8f); Shake = 0.45f; }
		if (At(1.55f)) { Horde->Charge(Fallen, Toward, Aside * (Set && FVector::DotProduct(Aside, Set->Sunward()) < 0.0 ? -1.0 : 1.0)); } // ilki 2,5'te düşenin yanından geçer
		Horde->Advance(DeltaSeconds);
		for (int32 Rider = 0; Rider < AArenaHorde::Count; ++Rider)
		{
			if (Horde->Hoof(Rider)) { Fx->Sound(TEXT("Dortnal"), Horde->Spot(Rider), 0.55f); Fx->Puff(Horde->Spot(Rider), FLinearColor(0.30f, 0.26f, 0.21f), 2, 150.f, 18.f); }
			if (Horde->Passed(Rider)) { Fx->Puff(Horde->Spot(Rider), FLinearColor(0.30f, 0.26f, 0.21f), 6, 360.f, 36.f); Shake = 0.8f; }
		}
		if (At(1.9f)) // atlılardan önce okları iner
		{
			for (int32 Arrow = 0; Arrow < 9; ++Arrow)
			{
				const double Angle = Arrow * 2.4, Far = 60.0 + (Arrow % 3) * 62.0;
				Fx->Pierce(ArrowMesh, Fallen + FVector(FMath::Cos(Angle) * Far, FMath::Sin(Angle) * Far, 0.0), FRotator(14.0, Aside.Rotation().Yaw + Arrow * 7.0, 0.0), 0.38f + Arrow * 0.05f, 2.2f, ArrowSize);
			}
		}
		if (At(2.5f)) { Blow(2.f); Fx->Sound(TEXT("Thunder"), Fallen); }
		break;
	}
}

void AArenaGameMode::MoveCamera(float DeltaSeconds)
{
	const FVector A = AArenaFighter::ToWorld(Match.F[0].X, Match.F[0].Z);
	const FVector B = AArenaFighter::ToWorld(Match.F[1].X, Match.F[1].Z);
	const FVector Forward = (B - A).GetSafeNormal2D();
	const FVector Right(-Forward.Y, Forward.X, 0.0);
	const double Distance = FVector::Dist2D(A, B);
	const bool bWinnerShot = ((Stage == EArenaStage::RoundEnd || Stage == EArenaStage::MatchEnd) && Match.Winner >= 0) || (Stage == EArenaStage::Intro && Introducing >= 0);
	FVector Want, Look;
	const bool bPortrait = Stage == EArenaStage::Menu || bWinnerShot;
	const auto Glow = [DeltaSeconds](URectLightComponent* Light, float Power) // sönen ışık kapanır: parlaklığı sıfırken de gölgesi hesaplanıyor, ikisi dövüşte kareyi 2,6 ms uzatıyordu
	{
		Light->SetIntensity(FMath::FInterpTo(Light->Intensity, Power, DeltaSeconds, 3.f));
		const bool bLit = Power > 0.f || Light->Intensity > 0.05f;
		if (Light->IsVisible() != bLit) { Light->SetVisibility(bLit); }
	};
	Glow(Portrait, !bPortrait ? 0.f : Stage == EArenaStage::Menu ? 24.f : 11.f);
	const UFighterLook* Entering = Stage == EArenaStage::Intro && Actors.IsValidIndex(Introducing) && Actors[Introducing] ? Actors[Introducing]->GetLook() : nullptr;
	const bool bRider = Entering && Entering->Mates.Contains(TEXT("Intro"));
	if (bRider) { Rim->SetIntensity(0.f); } // çekim değişti: sönmesi beklenmez
	Glow(Rim, bPortrait && !bRider ? 60.f : 0.f); // hayvanlı girişte arka ışık yanmaz: tüylerin gölgesiyle birlikte kareyi 3 ms uzatıyordu
	if (bPortrait)
	{
		const int32 Star = Stage == EArenaStage::Intro ? Introducing : bWinnerShot ? Match.Winner : 0;
		const FVector Face = Star == 0 ? Forward : -Forward;
		const FVector Side(-Face.Y, Face.X, 0.0);
		const FVector Base = Star == 0 ? A : B;
		const FVector Key = Base + Face * 190.0 + Side * 150.0 + FVector(0, 0, 215);
		Portrait->SetWorldLocationAndRotation(Key, (Base + FVector(0, 0, 140) - Key).Rotation());
		const FVector Back = Base - Face * 130.0 + Side * 125.0 + FVector(0, 0, 205);
		Rim->SetWorldLocationAndRotation(Back, (Base + FVector(0, 0, 135) - Back).Rotation());
		const double Eye = bWinnerShot ? FMath::Clamp(Actors[Star]->HeadHeight() - 35.0, 80.0, 130.0) : 130.0;
		Want = Base + Face * 410.0 - Side * 134.0 + FVector(0, 0, Eye - 6.0); // Galata'da silüet ve güneş kahramanın soluna düşer, yazılar için yer kalır
		Look = Base + Side * (bWinnerShot ? 0.0 : 102.0) + FVector(0, 0, Eye);
		if (Stage == EArenaStage::Intro) // ayaktan yüze yükselen yavaş çekim
		{
			const double Rise = FMath::Clamp(IntroClock / IntroShot, 0.0, 1.0);
			Want = Base + Face * (424.0 - 127.0 * Rise) + Side * (212.0 - 297.0 * Rise) + FVector(0, 0, 45.0 + 107.0 * Rise);
			Look = Base + FVector(0, 0, 75.0 + 72.0 * Rise);
			if (Actors[Star]->IntroSeconds() > 0.f) // dövüşçünün kendi çekimi; ışıklar kameraya göre durur
			{
				Actors[Star]->IntroView(IntroClock, Want, Look);
				const FVector Near = (Want - Look).GetSafeNormal2D(), Across(-Near.Y, Near.X, 0);
				const FVector Front = Look + Near * 200.0 + Across * 110.0 + FVector(0, 0, 80.0), Behind = Look - Near * 165.0 - Across * 90.0 + FVector(0, 0, 75.0);
				Portrait->SetWorldLocationAndRotation(Front, (Look - Front).Rotation());
				Rim->SetWorldLocationAndRotation(Behind, (Look - Behind).Rotation());
			}
		}
	}
	else if (Stage == EArenaStage::Finisher) // ikisinin çevresinde alçaktan dönen kamera
	{
		const FVector Middle = (A + B) * 0.5;
		const FVector Out = FRotator(0, -38.0 + SceneTime * 17.0, 0).RotateVector(Right);
		Want = Middle + Out * FMath::Max(400.0, Distance * 1.25) + FVector(0, 0, 105.0 + SceneTime * 9.0);
		Look = Middle + FVector(0, 0, 95);
		if ((Match.Winner == 0 ? Player : Rival) == EHero::Battal) // surun önünde kalır, çarpan rakibi izler
		{
			const double Way = Match.Winner == 0 ? 1.0 : -1.0;
			Want = Middle + FRotator(0, Way * (28.0 + SceneTime * 7.0), 0).RotateVector(Right) * FMath::Max(480.0, Distance * 1.25) + FVector(0, 0, 130.0 + SceneTime * 9.0);
			Look = Middle + Forward * Way * (Distance * 0.5 + 60.0) + FVector(0, 0, 110);
		}
		if ((Match.Winner == 0 ? Player : Rival) == EHero::Hoca) // gölün üstünden: önce Hoca'nın yüzü ve kaşığı, sonra batan rakip, sonunda kazana kurulan Hoca
		{
			const FVector Star = Match.Winner == 0 ? A : B, Ahead = Forward * (Match.Winner == 0 ? 1.0 : -1.0);
			const FVector Lit = Right * (Set && FVector::DotProduct(Right, Set->Sunward()) < 0.0 ? -1.0 : 1.0);
			const double Open = FMath::SmoothStep(0.35, 1.3, static_cast<double>(SceneTime)), Close = FMath::SmoothStep(3.2, 4.5, static_cast<double>(SceneTime));
			const double Turn = FMath::DegreesToRadians(FMath::Lerp(FMath::Lerp(16.0, 24.0, Open), 46.0, Close));
			const double Far = FMath::Lerp(FMath::Lerp(365.0, FMath::Max(640.0, Distance * 1.4), Open), 340.0, Close);
			const FVector Spot = FMath::Lerp(FMath::Lerp(Star + Ahead * 30.0, Middle, Open), Star, Close);
			Look = Spot + FVector(0, 0, FMath::Lerp(FMath::Lerp(111.0, 104.0, Open), 80.0, Close));
			Want = Spot + (Lit * FMath::Cos(Turn) + Ahead * FMath::Sin(Turn)) * Far + FVector(0, 0, FMath::Lerp(FMath::Lerp(116.0, 135.0, Open), 108.0, Close));
		}
		if ((Match.Winner == 0 ? Player : Rival) == EHero::Attila) // önce Attila'nın yüzü, sonra omzunun ardından geçen atlılar, sonunda yine kendisi
		{
			const FVector Star = Match.Winner == 0 ? A : B, Ahead = Forward * (Match.Winner == 0 ? 1.0 : -1.0);
			const FVector Lit = Right * (Set && FVector::DotProduct(Right, Set->Sunward()) < 0.0 ? -1.0 : 1.0);
			const double Open = FMath::SmoothStep(0.95, 1.75, static_cast<double>(SceneTime)), Close = FMath::SmoothStep(3.7, 5.0, static_cast<double>(SceneTime));
			const double Turn = FMath::DegreesToRadians(FMath::Lerp(FMath::Lerp(46.0, -42.0, Open), 30.0, Close)), Far = FMath::Lerp(FMath::Lerp(300.0, 400.0, Open), 330.0, Close);
			Want = Star + (Lit * FMath::Cos(Turn) + Ahead * FMath::Sin(Turn)) * Far + FVector(0, 0, FMath::Lerp(FMath::Lerp(118.0, 150.0, Open), 112.0, Close));
			Look = Star + Ahead * FMath::Lerp(FMath::Lerp(10.0, Distance * 0.7, Open), 10.0, Close) + FVector(0, 0, FMath::Lerp(FMath::Lerp(122.0, 128.0, Open), 112.0, Close));
		}
	}
	else if (SideOn()) // yandan: birinci hep solda, ikinci hep sağda; araları açılınca uzaklaşır
	{
		const double Wanted = Right.Rotation().Yaw;
		SideYaw = bSnapCamera ? Wanted : FMath::UnwindDegrees(SideYaw + FMath::UnwindDegrees(Wanted - SideYaw) * (1.0 - FMath::Exp(-DeltaSeconds * 5.0)));
		const double Far = FMath::Clamp(Distance * 0.83 + 190.0, 430.0, 1150.0);
		const FVector Middle = (A + B) * 0.5;
		Want = Middle + FRotator(0, SideYaw, 0).RotateVector(FVector(Far, 0, 0)) + FVector(0, 0, 132.0 + (Far - 430.0) * 0.1);
		Look = Middle + FVector(0, 0, 102);
	}
	else // omuz arkası dövüş kamerası
	{
		const double Near = FMath::Clamp((420.0 - Distance) / 260.0, 0.0, 1.0); // yakında biraz daha yandan ve yukarıdan: kahraman rakibi örtmesin
		const FVector Ahead = FRotator(0, Stage == EArenaStage::Fight ? LookTurn : 0.0, 0).RotateVector(Forward), Aside(-Ahead.Y, Ahead.X, 0.0); // fare kamerayı kahramanın çevresinde döndürür
		Want = A - Ahead * (330.0 - 20.0 * Near) + Aside * (125.0 + 95.0 * Near) + FVector(0, 0, 195.0 + 12.0 * Near);
		Look = A + Ahead * Distance * FMath::Min(0.6, 160.0 / FMath::Max(1.0, Distance) + 0.25) + FVector(0, 0, 112);
		if (LookRise != 0 && Stage == EArenaStage::Fight) // yukarı bakınca kamera alçalır
		{
			const FVector Chest = A + FVector(0, 0, 118);
			const double Sin = FMath::Sin(FMath::DegreesToRadians(LookRise)), Cos = FMath::Cos(FMath::DegreesToRadians(LookRise));
			for (FVector* Spot : { &Want, &Look })
			{
				const FVector Arm = *Spot - Chest;
				const double Long = FVector::DotProduct(Arm, Ahead);
				*Spot = *Spot + Ahead * (Long * Cos - Arm.Z * Sin - Long) + FVector(0, 0, Long * Sin + Arm.Z * Cos - Arm.Z);
			}
			Want.Z = FMath::Max(Want.Z, 45.0);
		}
	}
	const double Radius = Want.Size2D();
	if (Radius > 1000.0) { Want.X *= 1000.0 / Radius; Want.Y *= 1000.0 / Radius; Want.Z += (Radius - 1000.0) * 0.4; }
	if (Watched >= 0) // deneme kamerası
	{
		const FVector Base = Actors[Watched]->GetActorLocation();
		Want = Base + FRotator(0, Actors[Watched]->GetActorRotation().Yaw + Watch[0], 0).RotateVector(FVector(Watch[1], 0, 0)) + FVector(0, 0, Watch[2]);
		Look = Base + FVector(0, 0, Watch[3]);
		bSnapCamera = true;
	}
	// Sahnedeki kahramanın kendi ışığı: kameranın yanından dolgu, sahnelerde biraz daha açık görüntü.
	const bool bShow = bPortrait || Stage == EArenaStage::Finisher;
	const int32 Shown = Stage == EArenaStage::Menu ? 0 : Stage == EArenaStage::Intro ? Introducing : Match.Winner;
	const UFighterLook* Worn = bShow && Actors.IsValidIndex(Shown) && Actors[Shown] ? Actors[Shown]->GetLook() : nullptr;
	Glow(Soft, Worn ? Worn->IntroShot.Fill : 0.f);
	if (Worn && Worn->IntroShot.Fill > 0.f)
	{
		const FVector Chest = Actors[Shown]->GetActorLocation() + FVector(0, 0, 112), Near = (Want - Chest).GetSafeNormal2D(), Across(-Near.Y, Near.X, 0);
		const FVector Lamp = Chest + Near * 205.0 - Across * 45.0 + FVector(0, 0, 12);
		Soft->SetWorldLocationAndRotation(Lamp, (Chest - Lamp).Rotation());
	}
	const float Lift = Worn && Worn->IntroShot.Lift > 0.f && Stage != EArenaStage::Menu ? Worn->IntroShot.Lift + (Stage == EArenaStage::Finisher ? 0.45f : 0.f) : 0.f; // bitirici sokağın gölgeli yanına bakar, biraz daha açılır
	SceneLift = bSnapCamera ? Lift : FMath::FInterpTo(SceneLift, Lift, DeltaSeconds, 4.f);
	FPostProcessSettings& Film = Camera->GetCameraComponent()->PostProcessSettings;
	Film.bOverride_AutoExposureBias = SceneLift > 0.001f || Film.bOverride_VignetteIntensity;
	Film.AutoExposureBias = SceneBias + SceneLift;
	const float Rate = Stage != EArenaStage::Fight ? 4.f : LookTurn != 0 || LookRise != 0 ? 24.f : 9.f; // fareyi gecikmeden izler
	CameraPlace = bSnapCamera ? Want : FMath::VInterpTo(CameraPlace, Want, DeltaSeconds, Rate);
	CameraLook = bSnapCamera ? Look : FMath::VInterpTo(CameraLook, Look, DeltaSeconds, Rate);
	const bool bWasSnapped = bSnapCamera;
	bSnapCamera = false;

	Shake = FMath::Max(0.f, Shake - DeltaSeconds * 4.f);
	Punch = FMath::Max(0.f, Punch - DeltaSeconds);
	Kick = Kick * FMath::Exp(-DeltaSeconds * 11.0);
	const FVector Jitter = FMath::VRand() * Shake * 5.0 + Kick;
	FVector Seen = CameraPlace + Jitter;
	const double Wide = Seen.Size2D(), Most = FMath::Max(1000.0, CameraPlace.Size2D()); // itme kamerayı alanın duvarına sokmasın
	if (Wide > Most) { Seen.X *= Most / Wide; Seen.Y *= Most / Wide; }
	Camera->SetActorLocationAndRotation(Seen, (CameraLook - CameraPlace).Rotation());
	UCameraComponent* Lens = Camera->GetCameraComponent();
	LensAngle = bWasSnapped ? (bPortrait ? 46.f : 62.f) : FMath::FInterpTo(LensAngle, bPortrait ? 46.f : 62.f, DeltaSeconds, Rate);
	Lens->PostProcessSettings.DepthOfFieldFstop = bPortrait ? 1.8f : 4.f;
	Lens->SetFieldOfView(LensAngle - 9.f * FMath::Sin(FMath::Min(1.f, Punch / 0.7f) * UE_PI));
	const float Focus = static_cast<float>(FVector::Dist(CameraPlace, CameraLook));
	FocusDistance = FMath::FInterpTo(FocusDistance, Focus, DeltaSeconds, 8.f);
	Lens->PostProcessSettings.DepthOfFieldFocalDistance = FocusDistance;
}

double AArenaGameMode::TitleShare() const
{
	const double Wait = Introducing >= 0 ? Actors[Introducing]->IntroTitle() : 0.0;
	return Wait > 0.0 ? FMath::Clamp((IntroClock - Wait) / 0.45, 0.0, 1.0) : 1.0;
}

void AArenaGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !Camera || Actors.Num() < 2) { return; }
	if (PC->GetViewTarget() != Camera.Get()) { PC->SetViewTarget(Camera); }
	const float Delta = FMath::Min(DeltaSeconds, 0.05f);
	const float Passing = Stage == EArenaStage::Intro || Stage == EArenaStage::Finisher ? DeltaSeconds : Delta; // sahnelerin saati hareketlerle aynı akar: takılan karede kamera ve sesler geride kalmaz

	const bool bInMatch = Stage == EArenaStage::Intro || Stage == EArenaStage::Fight;
	ReadDevice(PC);
	if (bDuo || bPad) { ArenaPads::Poll(DeltaSeconds); }
	if (bDuo) { TakeSeats(); }
	const bool bStart = bDuo && ((ArenaPads::Get(Seat[0]).Hit | ArenaPads::Get(Seat[1]).Hit) & ArenaPads::Start) != 0;
	if (bPaused) { ReadMenu(PC); return; }
	if (bInMatch && (bStart || PC->WasInputKeyJustPressed(EKeys::P) || PC->WasInputKeyJustPressed(EKeys::Escape) || PC->WasInputKeyJustPressed(EKeys::Gamepad_Special_Right))) { Pause(true); return; }

	CalloutTime = FMath::Max(0.f, CalloutTime - Delta);
	StageTime -= Passing;
	CrowdRest = FMath::Max(0.f, CrowdRest - Delta);
	CallState(Delta);
	Fx->Murmur(Stage == EArenaStage::Menu ? 0.f : Stage == EArenaStage::Fight ? 1.f : 1.4f);
	Fx->Song(Stage == EArenaStage::Menu ? 1.f - FMath::Square(1.f - ArenaOptions::Music() / 10.f) : 0.f); // kulak basamakları eşit duysun: 8 neredeyse tam güç
	switch (Stage)
	{
	case EArenaStage::Menu:
		GreetIn -= Delta;
		if (GreetIn <= 0.f) { Greet(false); }
		ReadMenu(PC);
		break;
	case EArenaStage::MatchEnd:
		ReadMenu(PC);
		break;
	case EArenaStage::Intro:
		if (Cut > 0) // dövüşçülerin kurulduğu uzun kare hareketi sesten öne geçiriyordu: kareler düzelince başlanır
		{
			Cut = DeltaSeconds > 0.04f && CutSpare-- > 0 ? 2 : Cut - 1;
			if (Cut > 0) { StageTime += Passing; break; }
		}
		if (Round == 1)
		{
			if (StageTime > IntroCall && (PC->WasInputKeyJustPressed(EKeys::Enter) || PC->WasInputKeyJustPressed(EKeys::SpaceBar) || PC->WasInputKeyJustPressed(EKeys::Gamepad_FaceButton_Bottom))) { StageTime = IntroCall; CallNext = nullptr; Fx->Hush(); }
			const int32 Star = StageTime > IntroCall + IntroTime(1) ? 0 : StageTime > IntroCall ? 1 : -1;
			const double Clock = Star < 0 ? 0.0 : IntroTime(Star) - (StageTime - IntroCall - (Star == 0 ? IntroTime(1) : 0.f));
			if (Star >= 0 && Star == Introducing && Actors[Star]->IntroStep(IntroClock, Clock)) { Fx->Sound(FMath::FRand() < 0.5f ? TEXT("Nal1") : TEXT("Nal2"), Actors[Star]->GetActorLocation(), 0.8f); }
			IntroClock = Clock;
			if (Star != Introducing)
			{
				if (Introducing >= 0) { Actors[Introducing]->EndIntro(); }
				Introducing = Star;
				bSnapCamera = true;
				if (Star >= 0)
				{
					Actors[Star]->PlayMove(TEXT("Intro"), 0);
					Actors[Star]->PlayCue(TEXT("Intro"), Actors[Star]->GetActorLocation() + FVector(0, 0, 130)); // Hoca'nın eşeği anırır
					if (Star == 0) { Fx->Sound((Player == EHero::Yeniceri || Rival == EHero::Yeniceri) ? TEXT("Mehter") : TEXT("Davul"), FVector(0, 0, 300), 0.7f); }
					Fx->Sound(TEXT("CrowdHail"), FVector(0, 0, 300), 0.85f);
				}
				else { Banner = TEXT("ER MEYDANINA!"); Fx->Sound(TEXT("DavulTek"), FVector(0, 0, 300), 0.7f); Fx->Sound(TEXT("CrowdStart"), FVector(0, 0, 300), 0.8f); Call(TEXT("Basla"), 4.f, true, 0.3f); }
			}
		}
		if (StageTime <= 0.f) { Stage = EArenaStage::Fight; Banner.Reset(); }
		break;
	case EArenaStage::Fight:
		if (bDuo) { ReadDuo(PC); }
		else { ReadPresses(PC); }
		if (SideOn()) { LookTurn = LookRise = 0; } // yandan bakışta fare kamerayı döndürmez
		else { ReadLook(PC, Delta); }
		Simulate(PC, Delta);
		break;
	case EArenaStage::Finisher:
		PlayFinisher(Passing);
		if (SceneTime >= FinisherTime(Match.Winner == 0 ? Player : Rival)) { EndMatch(); }
		break;
	case EArenaStage::RoundEnd:
		Simulate(PC, StageTime > 2.2f && !Match.bTimeUp ? Delta * 0.3f : Delta);
		if (StageTime <= 0.f)
		{
			if (Wins[0] >= 2 || Wins[1] >= 2) { EndMatch(); }
			else { ++Round; StartRound(); }
		}
		break;
	}
	for (int32 Index = 0; Index < 2; ++Index)
	{
		double Height = 0;
		const Arena::FFighter State = Shown(Index, Height);
		const Arena::FCharge& Horse = Match.Charge;
		const bool bSwept = !bScene && Horse.bActive && Horse.bCarry && Horse.Owner != Index;
		Actors[Index]->FoeGap = FMath::Sqrt(FMath::Square(Match.F[1].X - Match.F[0].X) + FMath::Square(Match.F[1].Z - Match.F[0].Z)) * 100.0;
		Actors[Index]->Sync(State, Delta, Match.Freeze > 0 && !bScene, Height, bSwept ? FVector(Horse.Dx, Horse.Dz, 0) : FVector::ZeroVector);
	}
	SyncSteps();
	SyncMounts();
	SyncEffects();
	if (Set && Set->TakeThunder()) { Fx->Sound(TEXT("Thunder"), FVector(0, 0, 2000), 0.8f); }
	MoveCamera(Delta);
}

void AArenaGameMode::Try(const TArray<FString>& Words)
{
	const FString What = Words.Num() > 0 ? Words[0] : FString();
	const int32 Number = Words.Num() > 1 ? FCString::Atoi(*Words[1]) : 0;
	if (What == TEXT("basla")) { StartMatch(); }
	else if (What == TEXT("kahraman")) { if (Stage == EArenaStage::Menu) { Choose(EArenaRow::Hero, FMath::Clamp(Number, 0, 4)); } }
	else if (What == TEXT("rakip")) { if (Stage == EArenaStage::Menu) { Choose(EArenaRow::Rival, FMath::Clamp(Number, 0, 4)); } }
	else if (What == TEXT("guc")) { for (Arena::FFighter& One : Match.F) { One.Energy = 100.0; } }
	else if (What == TEXT("can")) { Match.F[1].Hp = FMath::Max(1, Number); }
	else if (What == TEXT("kukla")) { bPuppet = Number != 0; }
	else if (What == TEXT("iki")) { if (Stage == EArenaStage::Menu) { Choose(EArenaRow::Level, Number ? 3 : Difficulty); } }
	else if (What == TEXT("kol")) // numara, basılı tuşlar, sol çubuk x ve y %, sağ tetik %; yalnız numara verilirse kolu çeker
	{
		const auto Read = [&Words](int32 Index) { return Words.Num() > Index ? FCString::Atoi(*Words[Index]) : 0; };
		ArenaPads::Fake(Number, Words.Num() > 2, static_cast<uint16>(Read(2)), Read(3) / 100.0, Read(4) / 100.0, Read(5) / 100.f);
	}
	else if (What == TEXT("fare")) { Nudge[0] += Number; Nudge[1] += Words.Num() > 2 ? FCString::Atoi(*Words[2]) : 0; }
	else if (What == TEXT("yuru")) // kim, sağa %, rakibe doğru %; ikisi de 0 ise bırakır
	{
		const int32 Who = Number ? 1 : 0;
		for (int32 Axis = 0; Axis < 2; ++Axis) { Drive[Who][Axis] = Words.Num() > Axis + 2 ? FCString::Atoi(*Words[Axis + 2]) / 100.0 : 0.0; }
		bDriven[Who] = Drive[Who][0] != 0.0 || Drive[Who][1] != 0.0;
	}
	else if (What == TEXT("bak"))
	{
		Watched = FMath::Clamp(Number, -1, 1);
		for (int32 Index = 0; Index < 4 && Index + 2 < Words.Num(); ++Index) { Watch[Index] = FCString::Atoi(*Words[Index + 2]); }
	}
	else if (What == TEXT("hamle") && Words.Num() > 2)
	{
		const TCHAR* const Names[] = { TEXT("Light"), TEXT("Heavy"), TEXT("Dodge"), TEXT("S1"), TEXT("S2"), TEXT("Special") }; // EMove sırası, None atlanır
		for (int32 Index = 0; Index < 6; ++Index) { if (Words[2] == Names[Index]) { Forced[Number ? 1 : 0] = static_cast<Arena::EMove>(Index + 1); } }
	}
}

#if !UE_BUILD_SHIPPING
static FAutoConsoleCommandWithWorldAndArgs TryCommand(TEXT("TA.Dene"), TEXT("Deneme: guc | can 5 | kukla 1 | hamle 1 Heavy | yuru 1 0 -100"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Words, UWorld* World)
	{
		if (AArenaGameMode* Mode = World ? World->GetAuthGameMode<AArenaGameMode>() : nullptr) { Mode->Try(Words); }
	}));
#endif
