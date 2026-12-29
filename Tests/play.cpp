// Oyunun Unreal katmanını taklit motorla baştan sona oynatır: her kahraman, her arena, bitiriciler dahil.
#define private public
#define protected public
#include "AnimSequencerInstance.h"
#include "ArenaPads.h"
#include "ArenaAnimInstance.h"
#include "ArenaFaceInstance.h"
#include "ArenaGameMode.h"
#include "ArenaFighter.h"
#include "ArenaFx.h"
#include "ArenaHorde.h"
#include "ArenaHUD.h"
#include "ArenaOptions.h"
#include "ArenaRobeInstance.h"
#include "ArenaSet.h"
#include "ArenaWhip.h"
#include "FighterLook.h"
#undef private
#undef protected
#include <cstdio>
#include <fstream>
FAttachmentTransformRules FAttachmentTransformRules::SnapToTargetNotIncludingScale;

// Motorun animasyon iş parçacığında çalışan bölümler. Burada iskelet yok; pozlar oyunda denenir.
void FArenaPoseNode::Initialize_AnyThread(const FAnimationInitializeContext&) {}
void FArenaPoseNode::CacheBones_AnyThread(const FAnimationCacheBonesContext&) {}
void FArenaPoseNode::Update_AnyThread(const FAnimationUpdateContext&) {}
void FArenaPoseNode::Evaluate_AnyThread(FPoseContext&) {}
void FArenaPoseNode::GatherDebugData(FNodeDebugData&) {}
void FArenaAnimProxy::PreUpdate(UAnimInstance*, float) {}
void UArenaAnimInstance::NativePostEvaluateAnimation() {}
void UArenaAnimInstance::Dress(UFighterLook* InLook, UStaticMeshComponent* InWeapon) { Look = InLook; Weapon = InWeapon; }
void FArenaFaceNode::PreUpdate(const UAnimInstance*) {}
void FArenaFaceNode::Evaluate_AnyThread(FPoseContext&) {}
void UArenaFaceInstance::NativeUpdateAnimation(float) {}
void FArenaRobeNode::Evaluate_AnyThread(FPoseContext&) {}
void FArenaRobeNode::GatherDebugData(FNodeDebugData&) {}
void FArenaRobeProxy::PreUpdate(UAnimInstance*, float) {}

// Ayarlar gerçek oyunda Unreal'ın ayar dosyasına yazılır; burada yalnızca bellekte durur.
static int gOption[6] = { 1, 1, 8, 0, 5, 8 };
static int32 gBlood = 2;
namespace ArenaOptions
{
void Load() {}
int32 Quality() { return gOption[0]; }
void SetQuality(int32 Level) { gOption[0] = Level; }
const TCHAR* QualityName(int32) { return TEXT("Dengeli"); }
bool Fullscreen() { return gOption[1] != 0; }
void SetFullscreen(bool bOn) { gOption[1] = bOn; }
int32 Volume() { return gOption[2]; }
void SetVolume(int32 Level) { gOption[2] = Level; }
int32 Music() { return gOption[5]; }
void SetMusic(int32 Level) { gOption[5] = Level; }
int32 Blood() { return gBlood; }
void SetBlood(int32 Level) { gBlood = Level; }
float BloodShare() { return gBlood ? 1.f : 0.f; }
static bool gSide = false;
bool SideCamera() { return gSide; }
void SetSideCamera(bool bOn) { gSide = bOn; }
bool ShowRate() { return gOption[3] != 0; }
void SetShowRate(bool bOn) { gOption[3] = bOn; }
int32 MouseSpeed() { return gOption[4]; }
void SetMouseSpeed(int32 Level) { gOption[4] = Level; }
}

UArenaAnimInstance::FStrike UArenaAnimInstance::StrikeOf(const UAnimMontage*) { return { 0.4, 140.0 }; } // kayıtlar taklit motorda yok
namespace ArenaPads // kollar: Fake ile takılır, basılan tuş bir sonraki Poll'da görünür
{
static FPad GMock[4];
static uint16 GMockWas[4] = {};
void Poll(float) { for (int32 I = 0; I < 4; ++I) { GMock[I].Hit = static_cast<uint16>(GMock[I].Held & ~GMockWas[I]); GMockWas[I] = GMock[I].Held; } }
const FPad& Get(int32 Index) { static const FPad None; return Index >= 0 && Index < 4 ? GMock[Index] : None; }
int32 Count() { int32 Sum = 0; for (const FPad& Pad : GMock) { Sum += Pad.bOn ? 1 : 0; } return Sum; }
int32 Nth(int32 Order) { for (int32 I = 0; I < 4; ++I) { if (GMock[I].bOn && Order-- == 0) { return I; } } return INDEX_NONE; }
void Rumble(int32, float, float, float) {}
void Rest() {}
void Fake(int32 Index, bool bOn, uint16 Held, double Across, double Deep, float Trigger) { FPad& Pad = GMock[Index]; Pad = FPad(); Pad.bOn = bOn; if (bOn) { Pad.Held = Held; Pad.X = Across; Pad.Y = Deep; Pad.RightTrigger = Trigger; } }
}

bool gLooks = false; // gerçek Keloğlan, gerçek Hoca, atlı Battal, kırbaçlı Attila ve süvarileri, efekt malzemeleri ve hazır Galata seviyesi varmış gibi
static const bool gStock = std::ifstream("Import/Sounds/Dortnal.wav").good(); // acik depoda ses ve model dosyalari yok: o zaman varmis gibi sayilir, dosya denetimi yapilmaz
bool FPackageName::DoesPackageExist(const FString& S)
{
	if (S.s.find(u"/Fighters/") != W16::npos) { return gLooks && (S.s.find(u"DA_Keloglan") != W16::npos || S.s.find(u"DA_Hoca") != W16::npos || S.s.find(u"DA_Battal") != W16::npos || S.s.find(u"DA_Attila") != W16::npos || S.s.find(u"SM_AttilaOk") != W16::npos || S.s.find(u"_Askar") != W16::npos); }
	if (S.s.find(u"/GolgeAtli") != W16::npos) { return gLooks; }
	if (S.s.find(u"/Maps/") != W16::npos || S.s.find(u"/Scan/") != W16::npos) { return gLooks; }
	if (!gAssets) { return false; }
	std::string P(S.s.begin(), S.s.end());
	if (!gStock && P.find("/Yara/") != std::string::npos) { return P.find("Yeniceri") == std::string::npos; }
	if (!gStock && P.find("/Ui/") != std::string::npos) { return true; }
	if (P.find("/Ui/") != std::string::npos) { const bool bThere = std::ifstream("Content/" + P.substr(6) + ".uasset").good(); if (!bThere) { gMissing.insert(S.s); } return bThere; } // kartlardaki yüzler
	if (P.find("/Yara/") != std::string::npos) { const bool bThere = std::ifstream("Content/" + P.substr(6) + ".uasset").good(); if (!bThere && P.find("Yeniceri") == std::string::npos) { gMissing.insert(S.s); } return bThere; } // Yeniçeri'nin yaralı yüzü henüz yok
	if (!gStock) { return P.find("KeloglanHat") == std::string::npos && P.find("AttilaHat") == std::string::npos; }
	P = "Import/" + P.substr(12);
	const bool bFound = std::ifstream(P + ".glb").good() || std::ifstream(P + ".wav").good();
	const bool bBare = P.find("KeloglanHat") != std::string::npos || P.find("AttilaHat") != std::string::npos; // başlıksız kahramanlar
	if (!bFound && !bBare) { gMissing.insert(S.s); }
	return bFound;
}
static bool InSight(const AActor* Mate) { return !Mate->bHidden && Mate->Relative.Z > -1000.0; } // sırasını bekleyen eşek zeminin altında durur

// Hoca kazanı açıkken Keloğlan hangi beceriye basarsa bassın karşılığını yer, Hoca'ya bir şey olmaz.
bool PotAnswers()
{
	for (const Arena::EMove Key : { Arena::EMove::S1, Arena::EMove::S2, Arena::EMove::Special })
	{
		for (const double Gap : { 1.2, 1.8, 2.6 })
		{
			Arena::FWorldState W = Arena::MakeWorld(0, 1, [] { return .5; });
			W.F[0].X = -Gap / 2; W.F[1].X = Gap / 2; W.F[0].Energy = W.F[1].Energy = 100;
			for (int Frame = 0; Frame < 180; ++Frame)
			{
				Arena::FInput In[2]; if (Frame == 5) { In[1].Press = Arena::EMove::S1; } if (Frame == 17) { In[0].Press = Key; }
				Arena::Step(W, In, 1. / 60); W.Events.clear();
			}
			if (W.F[0].Hp != W.F[0].Def->Hp - W.F[1].Def->S1.Damage || W.F[1].Hp != W.F[1].Def->Hp) { std::printf("kazan karsilik vermedi: beceri %d, mesafe %.1f, kayip %.0f / %.0f\n", static_cast<int>(Key), Gap, W.F[0].Def->Hp - W.F[0].Hp, W.F[1].Def->Hp - W.F[1].Hp); return false; }
		}
	}
	return true;
}

// Fare görüşü çevirir: kahraman o yöne döner, W oraya yürütür, vurunca ikisi de rakibe döner ve vuruş boşa gitmez.
template<class TFrame> bool MouseLooks(AArenaGameMode* Mode, UWorld& World, const TFrame& Frame)
{
	const auto Yaw = [&] { return (Mode->CameraLook - Mode->CameraPlace).Rotation().Yaw; };
	const auto Gap = [](double A, double B) { return std::abs(FMath::UnwindDegrees(A - B)); };
	const auto Slide = [&](float X, float Y, int Frames) { World.PC.SlideX = X; World.PC.SlideY = Y; for (int I = 0; I < Frames; ++I) { Frame(); } World.PC.SlideX = World.PC.SlideY = 0; };
	Mode->bPuppet = true; Mode->StartMatch();
	for (int I = 0; I < 1500 && Mode->Stage != EArenaStage::Fight; ++I) { Frame(); }
	for (int I = 0; I < 60; ++I) { Frame(); }
	const double Was = Yaw(), Body = Mode->BodyYaw(0);
	for (int I = 0; I < 60; ++I) { Frame(); }
	if (Gap(Yaw(), Was) > .5) { std::puts("fareye dokunmadan kamera dondu"); return false; }
	Slide(3.f, 0.f, 40); for (int I = 0; I < 60; ++I) { Frame(); }
	if (Mode->LookTurn < 100 || Gap(Yaw(), Was) < 90 || Gap(Mode->BodyYaw(0), Body) < 90) { std::printf("fare gorusu cevirmiyor: %f %f %f\n", Mode->LookTurn, Gap(Yaw(), Was), Gap(Mode->BodyYaw(0), Body)); return false; }
	const double X = Mode->Match.F[0].X, Z = Mode->Match.F[0].Z; gHold = { "W" }; for (int I = 0; I < 15; ++I) { Frame(); } gHold.clear();
	const double Way = FMath::RadiansToDegrees(FMath::Atan2(Mode->Match.F[0].Z - Z, Mode->Match.F[0].X - X));
	if (std::hypot(Mode->Match.F[0].X - X, Mode->Match.F[0].Z - Z) < .4 || Gap(Way, Mode->LineYaw + Mode->LookTurn) > 12) { std::printf("W kameranin baktigi yone yurutmuyor: %f\n", Gap(Way, Mode->LineYaw + Mode->LookTurn)); return false; }
	Slide(0.f, 30.f, 5); Frame(); if (Mode->CameraPlace.Z < 44 || Mode->LookRise != 20) { std::puts("yukari bakis siniri yanlis"); return false; }
	Slide(0.f, -30.f, 5); if (Mode->LookRise != -35) { std::puts("asagi bakis siniri yanlis"); return false; }
	for (const char* Key : { "LeftMouseButton", "RightMouseButton", "Q" }) // rakip arkadayken basılan vuruş ona döner
	{
		Mode->Match.F[0].X = -.7; Mode->Match.F[1].X = .7; Mode->Match.F[0].Z = Mode->Match.F[1].Z = 0; Mode->Match.F[1].Hp = Mode->Match.F[1].Def->Hp; Mode->Match.F[0].Energy = 100; Mode->LineYaw = 0; Mode->LookTurn = 0;
		for (int I = 0; I < 60; ++I) { Frame(); }
		Slide(5.f, 0.f, 36); for (int I = 0; I < 30; ++I) { Frame(); }
		if (std::abs(Mode->LookTurn) < 150) { std::printf("arkaya donmedi: %f\n", Mode->LookTurn); return false; }
		gTap = { Key }; Frame(); for (int I = 0; I < 110; ++I) { Frame(); }
		if (Mode->LookTurn != 0 || Mode->Match.F[1].Hp >= Mode->Match.F[1].Def->Hp) { std::printf("%s rakibe donmedi: aci %f, can %f\n", Key, Mode->LookTurn, Mode->Match.F[1].Hp); return false; }
	}
	ArenaOptions::SetMouseSpeed(0); Slide(9.f, 0.f, 30); if (Mode->LookTurn != 0) { std::puts("kapali fare gorusu cevirdi"); return false; } ArenaOptions::SetMouseSpeed(5);
	Mode->bPuppet = false; Mode->GoHome(); return true;
}

static int gSteed[4] = {}; // Aşkar'ın göründüğü kareler: geliş, koşu, bitiş; sonuncusu atı olmayanın eski modeli
static bool Riding(const AArenaFighter* One) { return One->Mount && !One->Mount->bHidden && One->Mount->P.Z > -1000.0; } // bekleyen at zeminin altında ya da gizlidir
// At yalnız dövüşte ve sırası gelince görünür; kendi atı olanın eski modeli hiç çizilmez, olmayanınki hep çizilir.
static bool SteedRight(const AArenaGameMode* Mode)
{
	for (int32 I = 0; I < 2; ++I)
	{
		const AArenaFighter* One = Mode->Actors[I]; const int Phase = static_cast<int>(Mode->Mounts[I].Phase);
		if (Riding(One) != (Phase != 0) || (Phase && Mode->Stage != EArenaStage::Fight && Mode->Stage != EArenaStage::RoundEnd)) { std::printf("at yanlis yerde: hal %d, sahne %d\n", Phase, static_cast<int>(Mode->Stage)); return false; }
		if (Phase) { ++gSteed[Phase - 1]; }
	}
	const Arena::FCharge& Run = Mode->Match.Charge; const bool bOld = Run.bActive && Mode->Pieces.Contains(Run.Id);
	if (Run.bActive && bOld == Mode->Actors[Run.Owner]->HasMount()) { std::puts("eski at yanlis yerde"); return false; }
	gSteed[3] += bOld; return true;
}

// Aşkar çağrının sonunda arkadan gelir, Battal'a değmeden önüne geçer, toynağı yerle birlikte akar, çarpınca şaha kalkar, sonunda gider. Çağrı kesilince, hücum silinince, tur ve maç bitince ortada kalmaz.
template<class TFrame> bool HorseRides(AArenaGameMode* Mode, UWorld& World, const TFrame& Frame)
{
	using ERide = AArenaGameMode::ERide;
	const auto Say = [&](std::initializer_list<const TCHAR*> List) { TArray<FString> Words; for (const TCHAR* One : List) { Words.Add(One); } Mode->Try(Words); };
	const auto Begin = [&](int32 Foe) { Mode->Player = 2; Mode->Rival = Foe; Mode->bPuppet = true; Mode->StartMatch(); for (int I = 0; I < 1500 && Mode->Stage != EArenaStage::Fight; ++I) { Frame(); } };
	const auto Call = [&](const TCHAR* Who) { for (auto& One : Mode->Match.F) { One.Hp = One.Def->Hp; } Say({ TEXT("guc") }); Say({ TEXT("hamle"), Who, TEXT("Special") }); };
	const auto Until = [&](ERide Phase) { for (int I = 0; I < 200; ++I) { Frame(); if (Mode->Mounts[0].Phase == Phase) { return true; } } std::printf("at su hale gelmedi: %d\n", static_cast<int>(Phase)); return false; };
	const auto Rest = [&](int Frames) { for (int I = 0; I < Frames; ++I) { Frame(); if (!SteedRight(Mode)) { return false; } } return true; };
	const auto Neighs = [] { int Sum = 0; for (const auto& [Name, Count] : gSounds) { if (Name.find(u"/Dortnal") != W16::npos) { Sum += Count; } } return Sum; };
	Begin(4);
	AArenaFighter* Hero = Mode->Actors[0];
	if (Hero->HasMount() != gLooks || Riding(Hero) || (gLooks && (!Hero->Mount->bHidden || Hero->MountBody->bTicks))) { std::puts("bekleyen at yanlis"); return false; }
	const int Heard = Neighs(); int Times[4] = {}; FVector Was; double Gait = 0; Call(TEXT("0"));
	for (int I = 0; I < 260; ++I)
	{
		Frame(); if (!SteedRight(Mode)) { return false; }
		const auto& Mount = Mode->Mounts[0]; const int Phase = static_cast<int>(Mount.Phase); if (!Phase) { continue; }
		const FVector Here = Hero->Mount->P, From = Here - Hero->P; const double Along = FVector::DotProduct(From, Mount.Way), Aside = From.X * Mount.Way.Y - From.Y * Mount.Way.X;
		auto& Tracks = Cast<UAnimSequencerInstance>(Hero->MountBody->GetAnimInstance())->Tracks; const bool bFirst = !Times[Phase]++;
		if (!Hero->MountBody->bTicks || Hero->Mount->bJumped != (bFirst && Phase == 1)) { std::puts("at sicramasi yanlis"); return false; }
		if (bFirst && Phase == 1 && (Along > -200 || std::abs(Aside - 115) > 1)) { std::printf("at arkadan gelmiyor: %f %f\n", Along, Aside); return false; }
		if (Phase < 3)
		{
			const double Beat = std::abs(Tracks[0].At - FMath::Frac(Mount.Gait / .43) * .43);
			if (Tracks[1].Weight != 0 || std::min(Beat, .43 - Beat) > .001) { std::puts("dortnal saati yanlis"); return false; }
			if (!(bFirst && Phase == 1) && std::abs(FVector::DotProduct(Here - Was, Mount.Way) - (Mount.Gait - Gait) * 1500) > .5 || (!(bFirst && Phase == 1) && Mount.Gait - Gait > .018)) { std::printf("toynak yerde kayiyor: %f %f\n", FVector::DotProduct(Here - Was, Mount.Way), Mount.Gait - Gait); return false; }
			if (std::abs(Along) < 120 && Aside < 75) { std::printf("at Battal'in icinden geciyor: %f %f\n", Along, Aside); return false; }
			if (Phase == 2 && Mount.Gait > .15 && Mount.Side != 0) { std::puts("at cizgiye oturmadi"); return false; }
		}
		else if ((!bFirst && (Here - Was).Size() > .01) || std::abs(Tracks[1].At - Mount.Rear) > .001 || std::abs(Tracks[0].Weight + Tracks[1].Weight - 1) > .001 || (Mount.Rear > .13 && Tracks[1].Weight != 1)) { std::puts("saha kalkis yanlis"); return false; }
		Was = Here; Gait = Mount.Gait;
	}
	if (gAssets && Neighs() == Heard) { std::puts("dortnal sesi yok"); return false; }
	if (gLooks)
	{
		if (Times[1] < 11 || Times[1] > 15 || Times[2] < 20 || Times[3] < 70 || Times[3] > 90 || Neighs() - Heard > 3 || Hero->MountBody->bTicks) { std::printf("at suresi yanlis: %d %d %d, ses %d\n", Times[1], Times[2], Times[3], Neighs() - Heard); return false; }
		Call(TEXT("0")); if (!Until(ERide::Come)) { return false; }
		Mode->Match.F[0].State = Arena::EState::Hit; Mode->Match.F[0].T = 0; Mode->Match.F[0].Dur = .3; Mode->Match.F[0].Spell = nullptr; const int Dust = Mode->Fx->Bits.Num();
		Frame(); if (Riding(Hero) || Mode->Fx->Bits.Num() <= Dust || !Rest(60)) { std::puts("kesilen cagrida at kaldi"); return false; }
		Call(TEXT("0")); if (!Until(ERide::Run)) { return false; } Mode->Match.Charge.bActive = false; Frame(); if (Riding(Hero) || !Rest(60)) { std::puts("silinen hucumda at kaldi"); return false; }
		Call(TEXT("0")); if (!Until(ERide::Rear)) { return false; } Call(TEXT("0")); if (!Until(ERide::Come) || !Hero->Mount->bJumped || !Until(ERide::Run) || !Rest(200) || Riding(Hero)) { std::puts("ikinci hucumda at yeniden gelmedi"); return false; }
		for (const int32 Won : { 0, 1, 2 }) // tur biterken koşusunu bitirir; bitiricide hemen gider, koşarken de şaha kalkmışken de
		{
			Mode->Wins[0] = std::min(Won, 1); Call(TEXT("0")); if (!Until(Won == 2 ? ERide::Rear : ERide::Run)) { return false; } Mode->Match.F[1].Hp = Won == 2 ? 0 : 1; int Late = 0;
			for (int I = 0; I < 200 && Mode->Stage != EArenaStage::Intro; ++I) { Frame(); if (!SteedRight(Mode)) { return false; } Late += Mode->Stage != EArenaStage::Fight && Riding(Mode->Actors[0]); }
			if ((Late > 0) != (Won == 0)) { std::printf("mac biterken at yanlis: %d %d\n", Won, Late); return false; }
			Begin(4); Hero = Mode->Actors[0];
		}
		Begin(2); Call(TEXT("0")); Say({ TEXT("hamle"), TEXT("1"), TEXT("Special") }); if (!Until(ERide::Come)) { return false; } // iki Battal, iki ayrı at
		if (!Riding(Mode->Actors[0]) || !Riding(Mode->Actors[1]) || (Mode->Actors[0]->Mount->P - Mode->Actors[1]->Mount->P).Size() < 200 || !Rest(260) || Riding(Mode->Actors[0]) || Riding(Mode->Actors[1])) { std::puts("iki Battal'in atlari karisti"); return false; }
		Call(TEXT("0")); if (!Until(ERide::Run)) { return false; }
	}
	Mode->bPuppet = false; Mode->Player = 0; Mode->Rival = 1; Mode->GoHome(); Frame();
	for (AActor* Actor : World.All) { const AArenaFighter* One = Actor->gone ? nullptr : dynamic_cast<AArenaFighter*>(Actor); if (One && Riding(One)) { std::puts("at menude kaldi"); return false; } }
	return true;
}

int main()
{
	if (!PotAnswers()) { return 1; }
#ifdef _MSC_VER
	_set_error_mode(_OUT_TO_STDERR); _set_abort_behavior(0, _WRITE_ABORT_MSG | _CALL_REPORTFAULT); // hata penceresi açılmasın
#endif
	UStaticMesh Apple, Sling;
	UFighterLook* const Look = LoadObject<UFighterLook>(nullptr, u"/Game/Arena/Fighters/DA_Keloglan.DA_Keloglan");
	Look->Mesh = new USkeletalMesh; Look->Weapon = new UStaticMesh; Look->bHideHat = true; Look->Loops.Add(u"Idle", {});
	Look->MoveProps.Add(u"Win", &Apple); Look->MoveProps.Add(u"S1", &Sling);
	for (const char16_t* Key : { u"Light1", u"Light2", u"Light3", u"Light4", u"Heavy", u"S1", u"S2", u"Special", u"Dodge", u"Hit", u"Stun", u"Ko", u"Win", u"Intro", u"Finisher" }) { UAnimMontage* Clip = new UAnimMontage; Clip->n = Key; Look->Moves.Add(Key, Clip); }
	UStaticMesh Pot, Pup, Kettle; int Beast = 0; // Hoca: kalkan kazan, yavrusu, oturduğu kazan, eşek
	UFighterLook* const Sage = LoadObject<UFighterLook>(nullptr, u"/Game/Arena/Fighters/DA_Hoca.DA_Hoca");
	Sage->Mesh = new USkeletalMesh; Sage->Weapon = new UStaticMesh; Sage->Hat = new UStaticMesh; Sage->Loops.Add(u"Idle", {}); Sage->Moves = Look->Moves; { UAnimMontage* Clip = new UAnimMontage; Clip->n = u"Counter"; Sage->Moves.Add(u"Counter", Clip); }
	Sage->MoveProps.Add(u"S1", &Pot); Sage->MoveProps.Add(u"Counter", &Pot); Sage->FloorProps.Add(u"Win", &Kettle); Sage->Thrown.Add(u"Counter", &Pup); Sage->Tossed.Add(u"S1", FVector(-330, -70, 250)); Sage->Tossed.Add(u"Counter", FVector(-330, -70, 250));
	FArenaMate Ride; Ride.Actor.C = reinterpret_cast<UClass*>(&Beast); Ride.Saddle = 30.f; Ride.Drop = 28.f; Ride.Steps = { .3f, .6f, .9f }; Sage->Mates.Add(u"Intro", Ride);
	UAnimSequence Canter, Rampant; Canter.Long = .43f; Rampant.Long = 1.2f; // Battal: dörtnala gelen, sonunda şaha kalkan at
	UFighterLook* const Knight = LoadObject<UFighterLook>(nullptr, u"/Game/Arena/Fighters/DA_Battal.DA_Battal");
	Knight->Mesh = new USkeletalMesh; Knight->Weapon = new UStaticMesh; Knight->Hat = new UStaticMesh; Knight->Loops.Add(u"Idle", {}); Knight->Moves = Look->Moves;
	FArenaMate Steed; Steed.Actor.C = reinterpret_cast<UClass*>(&Beast); Steed.Clip = &Canter; Steed.End = &Rampant; Steed.Steps = { .02f, .11f, .2f, .29f }; Knight->Mates.Add(u"Charge", Steed);
	UStaticMesh Coil, Handle, Stone; Stone.Middle = FVector(40, 0, 12); // Attila: sarılı kırbaç, ipi boşalınca kalan sap, kılıcını sapladığı taş
	UFighterLook* const Hun = LoadObject<UFighterLook>(nullptr, u"/Game/Arena/Fighters/DA_Attila.DA_Attila");
	Hun->Mesh = new USkeletalMesh; Hun->Weapon = new UStaticMesh; Hun->Offhand = &Coil; Hun->Lash = new UStaticMesh; Hun->bHideHat = true; Hun->Loops.Add(u"Idle", {}); Hun->Moves = Look->Moves; { UAnimMontage* Clip = new UAnimMontage; Clip->n = u"Select"; Hun->Moves.Add(u"Select", Clip); }
	for (const char16_t* Key : { u"S1", u"Intro", u"Select" }) { Hun->MoveProps.Add(Key, &Handle); Hun->LashCracks.Add(Key, .24f); } Hun->MoveProps.Add(u"Win", nullptr); Hun->FloorProps.Add(u"Win", &Stone);
	int Lashes = 0, Cracks = 0, Rode = 0, Stones = 0, Stuck = 0;
	Sage->IntroShot.Seconds = 4.6f; Sage->IntroShot.Title = 1.9f; Sage->IntroShot.Hold = 1.f; Sage->IntroShot.From = FVector(180, 480, 120); Sage->IntroShot.To = FVector(210, 150, 160); Sage->IntroShot.LookFrom = FVector(0, 0, 100); Sage->IntroShot.LookTo = FVector(0, 0, 150);
	gAnim = [] { return new UArenaAnimInstance; };
	gFill = [](ULevel& Level)
	{
		const auto Put = [&Level](USceneComponent* Part, const char16_t* Tag) { AActor* Actor = new AActor; Actor->Parts.push_back(Part); Actor->Tags.insert(Tag); Level.Actors.Add(Actor); };
		UDirectionalLightComponent* Sun = new UDirectionalLightComponent; Sun->SetIntensity(10.f); Put(Sun, u"");
		USkyLightComponent* Dome = new USkyLightComponent; Dome->SetIntensity(4.f); Put(Dome, u"");
		Put(new UExponentialHeightFogComponent, u""); Put(new UStaticMeshComponent, u"Loose"); Put(new UStaticMeshComponent, u"Sky"); Level.Actors.Add(nullptr);
	};
	int Scenes = 0, Bodies = 0, Stuns = 0, Apples = 0, Rides = 0, Hooves = 0, Pots = 0, Births = 0, Kettles = 0, Waves = 0, Ponds = 0, Tosses = 0;
	int Finishers = 0, Seen[5] = {}, Most = 0; bool bCrash = false; int Walls = 0, Aims = 0, Slaps = 0; float SlapAt = 0;
	for (int Run = 0; Run < 61; ++Run)
	{
		const bool bSure = Run == 60; // Hoca kesin kazanır: bitiricisi ve gölü sınanır
		gAssets = Run % 3 != 0 || bSure; gLooks = Run % 3 == 2 || bSure; gScenes = 0; srand(Run + 1);
		UWorld World; gWorld = &World;
		AArenaGameMode* Mode = World.SpawnActor<AArenaGameMode>(); World.Mode = Mode;
		AArenaHUD Hud; UCanvas Paper; Hud.Canvas = &Paper; World.PC.MyHUD = &Hud;
		const auto Frame = [&] { for (const auto& Actor : Mode->Actors) { if (Actor->Whip && Actor->Whip->bTicks) { Actor->Whip->TickComponent(1 / 60.f, LEVELTICK_All, nullptr); } } for (size_t I = 0; I < World.All.size(); ++I) { if (!World.All[I]->gone) { World.All[I]->Tick(1 / 60.f); } } Hud.DrawHUD(); if (Hud.Lacking.Len()) { std::printf("atlasta olmayan yazi: "); for (char16_t C : Hud.Lacking.s) { std::putchar(C < 128 ? static_cast<char>(C) : 63); } std::puts(""); std::exit(1); } gTap.clear(); };
		const auto Tap = [&](const char* Key) { gTap = { Key }; Frame(); };
		if (Run < 2) // herkes hem kahraman hem rakip olabilir; seçilen karşı taraftaysa ikisi yer değiştirir
		{
			for (const char* Key : { "D", "A", "E", "Q" })
			{
				const int32& Slot = *Key == 'D' || *Key == 'A' ? Mode->Player : Mode->Rival; std::set<int> Met;
				for (int I = 0; I < 5; ++I) { Tap(Key); Met.insert(Slot); if (Mode->Player == Mode->Rival) { std::puts("ayni kahraman"); return 1; } }
				if (Met.size() != 5) { std::printf("%s ile %d karakter secilebiliyor\n", Key, static_cast<int>(Met.size())); return 1; }
			}
			Mode->Player = 0; Mode->Rival = 1; Mode->SpawnFighters();
			// Fare: her satırın her parçası ekranda bir yerde durur, üst üste binmez ve tıklanınca işini yapar.
			const auto Click = [&](int32 Row, int32 Item) { for (const auto& One : Hud.Spots) { if (One.Row == Row && One.Item == Item) { World.PC.MouseX = One.X + One.W * .5f; World.PC.MouseY = One.Y + One.H * .5f; Tap("LeftMouseButton"); World.PC.MouseX = World.PC.MouseY = -1; return true; } } return false; };
			const auto Tidy = [&](float Wide, float High)
			{
				Paper.ClipX = Wide; Paper.ClipY = High; Frame(); const auto Lines = Mode->Rows(); const int Many = Hud.Spots.Num();
				for (int Row = 0; Row < Lines.Num(); ++Row) { for (int Item = 0; Item < Lines[Row].Items.Num(); ++Item) { bool bMet = false; for (const auto& One : Hud.Spots) { bMet |= One.Row == Row && One.Item == Item; } if (!bMet) { std::puts("tiklanacak yer eksik"); return false; } } } // okların yeri fazladandır
				for (int I = 0; I < Many; ++I)
				{
					const auto& A = Hud.Spots[I]; if (A.X < 0 || A.Y < 0 || A.X + A.W > Wide || A.Y + A.H > High) { std::printf("dugme ekran disinda: %dx%d satir %d\n", int(Wide), int(High), A.Row); return false; }
					for (int J = 0; J < I; ++J) { const auto& B = Hud.Spots[J]; if (A.X < B.X + B.W - .01f && B.X < A.X + A.W - .01f && A.Y < B.Y + B.H - .01f && B.Y < A.Y + A.H - .01f) { std::puts("dugmeler ust uste"); return false; } }
				}
				return true;
			};
			const auto Fits = [&] { return Tidy(1280, 720) && Tidy(1600, 900) && Tidy(1280, 1024) && Tidy(3440, 1440) && Tidy(2560, 1600) && Tidy(1920, 1080); };
			if (!World.PC.bShowMouseCursor || !Fits()) { return 1; }
			if (!Click(0, 3) || Mode->Player != 3 || !Click(1, 2) || Mode->Rival != 2 || !Click(1, 3) || Mode->Rival != 3 || Mode->Player != 2) { std::puts("kart tiklanmiyor"); return 1; }
			if (!Click(2, 1) || Mode->Difficulty != 1 || !Click(3, 2) || Mode->Place != 2 || !Click(3, 0) || Mode->Place != 0) { std::puts("secenek tiklanmiyor"); return 1; }
			if (!Click(5, 1) || Mode->Page != EArenaPage::Options || !Fits() || !Click(0, 2) || ArenaOptions::Quality() != 2 || !Click(2, 4) || ArenaOptions::Volume() != 4 || !Click(3, 0) || ArenaOptions::Music() != 0 || !Click(6, 7) || ArenaOptions::MouseSpeed() != 7 || !Click(5, 1) || !ArenaOptions::ShowRate() || !Click(4, 0) || ArenaOptions::Blood() != 0) { std::puts("ayarlar calismiyor"); return 1; }
			ArenaOptions::SetBlood(2); Tap("W"); Tap("D"); if (Mode->Row != 3 || ArenaOptions::Music() != 1) { std::puts("muzik tusla degismiyor"); return 1; }
			ArenaOptions::SetMusic(8); Tap("W"); Tap("A"); if (Mode->Row != 2 || ArenaOptions::Volume() != 3) { std::puts("ses tusla degismiyor"); return 1; }
			ArenaOptions::SetQuality(1); ArenaOptions::SetVolume(8); ArenaOptions::SetShowRate(false); ArenaOptions::SetMouseSpeed(5);
			Tap("Escape"); if (Mode->Page != EArenaPage::Home || !Click(5, 0) || Mode->Page != EArenaPage::Moves || !Fits() || !Click(0, 0) || Mode->Page != EArenaPage::Home) { std::puts("hareketler sayfasi calismiyor"); return 1; }
			if (!Click(5, 2) || gQuit != Run + 1) { std::puts("cikis calismiyor"); return 1; }
			// Duraklatma: girişte ve dövüşte açılır, saat durur, ana menüye döndürür.
			for (const int Wait : { 40, 700 })
			{
				Mode->Player = 1; Mode->Rival = 0; Mode->Open(EArenaPage::Home); if (!Click(4, 0) || Mode->Stage != EArenaStage::Intro) { std::puts("basla dugmesi calismiyor"); return 1; }
				for (int I = 0; I < Wait; ++I) { Frame(); }
				const double Was = Mode->Match.Time; if (World.PC.bShowMouseCursor) { std::puts("dovuste imlec var"); return 1; }
				Tap("Escape"); if (!Mode->bPaused || gDilation > .01f) { std::puts("duraklamadi"); return 1; }
				for (int I = 0; I < 30; ++I) { Frame(); } if (Mode->Match.Time != Was || !World.PC.bShowMouseCursor || !Fits()) { std::puts("duraklatma saati durdurmadi"); return 1; }
				if (!Click(2, 0) || Mode->Page != EArenaPage::Options || !Click(7, 1) || !ArenaOptions::SideCamera() || !Click(7, 0) || ArenaOptions::SideCamera() || !Click(8, 0) || !Mode->bPaused) { std::puts("duraklatmada ayarlar acilmiyor"); return 1; }
				if (!Click(0, 0) || Mode->bPaused || gDilation != 1.f) { std::puts("devam etmiyor"); return 1; }
				Tap("P"); if (!Click(4, 0) || Mode->bPaused || Mode->Stage != EArenaStage::Menu || gDilation != 1.f) { std::puts("ana menuye donmedi"); return 1; }
				for (AActor* Actor : World.All) { if (Actor->gone) { continue; } if (AArenaFighter* One = dynamic_cast<AArenaFighter*>(Actor); One && One->Mates.Num() && InSight(One->Mates.m.begin()->second)) { std::puts("esek menude kaldi"); return 1; } }
			}
			{ // iki kişi: sağdakini bilgisayar değil arkadaş oynatır; yandan kamerada D rakibe, sağ ok rakipten uzağa yürütür
				const auto Gap = [&] { return std::hypot(Mode->Match.F[0].X - Mode->Match.F[1].X, Mode->Match.F[0].Z - Mode->Match.F[1].Z); };
				const auto Hold = [&](const char* Key) { const double Was = Gap(); gHold = { Key }; for (int I = 0; I < 30; ++I) { Frame(); } gHold.clear(); return Gap() - Was; };
				if (!Click(2, 3) || !Mode->bDuo || !Mode->SideOn() || !Click(4, 0)) { std::puts("iki kisilik oyun secilmiyor"); return 1; }
				for (int I = 0; I < 3000 && Mode->Stage != EArenaStage::Fight; ++I) { Frame(); }
				for (int I = 0; I < 90; ++I) { Frame(); if (Mode->Match.F[1].State != Arena::EState::Idle) { std::puts("iki kisilikte bilgisayar oynuyor"); return 1; } }
				if (Hold("D") > -.3 || Hold("Right") < .2 || Hold("Left") > -.3 || Hold("A") < .2) { std::puts("iki kisilikte yurume yonu yanlis"); return 1; }
				Tap("J"); if (Mode->Match.F[1].State == Arena::EState::Idle || Mode->Match.F[0].State != Arena::EState::Idle || Mode->Hand(1) != 4) { std::puts("sagdaki klavyeyle vuramiyor"); return 1; }
				for (int I = 0; I < 90; ++I) { Frame(); }
				Tap("F"); if (Mode->Match.F[0].State == Arena::EState::Idle || Mode->Match.F[1].State != Arena::EState::Idle || Mode->Hand(0) != 3) { std::puts("soldaki klavyeyle vuramiyor"); return 1; }
				for (int I = 0; I < 90; ++I) { Frame(); }
				ArenaPads::Fake(2, true, 0, 1.0, 0.0, 0.f); const double Before = Gap(); for (int I = 0; I < 30; ++I) { Frame(); }
				if (Gap() < Before + .2 || Mode->Hand(1) != 1 || Mode->Hand(0) == 1) { std::puts("tek kol sagdakinin degil"); return 1; }
				ArenaPads::Fake(0, true, ArenaPads::Y, 0.0, 0.0, 0.f); Frame(); if (Mode->Match.F[0].State == Arena::EState::Idle || Mode->Hand(0) != 1) { std::puts("iki kolda ilki soldakinin degil"); return 1; }
				ArenaPads::Fake(2, true, ArenaPads::Start, 0.0, 0.0, 0.f); Frame(); if (!Mode->bPaused) { std::puts("ikinci kol duraklatmiyor"); return 1; }
				ArenaPads::Fake(0, false, 0, 0.0, 0.0, 0.f); ArenaPads::Fake(2, false, 0, 0.0, 0.0, 0.f);
				if (!Fits() || !Click(4, 0) || Mode->Stage != EArenaStage::Menu || !Click(2, 0) || Mode->bDuo || Mode->SideOn()) { std::puts("iki kisilikten donulmuyor"); return 1; }
			}
			Mode->Player = 0; Mode->Rival = 1; Mode->Difficulty = 0; Mode->SpawnFighters(); Mode->Open(EArenaPage::Home);
			if (!MouseLooks(Mode, World, Frame)) { return 1; }
		}
		if (Run < 3 && !HorseRides(Mode, World, Frame)) { return 1; }
		for (int I = 0; I < Run % 5; ++I) { Tap("D"); }
		for (int I = 0; I < Run / 5 % 4; ++I) { Tap("R"); }
		for (int I = 0; I < Run / 20; ++I) { Tap("E"); }
		if (bSure) { while (Mode->Rival != 2) { Tap("E"); } while (Mode->Player != 1) { Tap("D"); } }
		if (Mode->Place != Run / 5 % 4) { std::puts("arena secimi yanlis"); return 1; }
		if (Mode->Player == Mode->Rival) { std::puts("ayni kahraman"); return 1; }
		Tap("Enter");
		if (Run % 2) { for (int I = 0; I < 30; ++I) { Frame(); } Tap("Enter"); }
		Arena::FBrain Bot(Run % 4 == 0 ? 0 : 2, [] { return static_cast<double>(FMath::FRand()); });
		bool bFinisher = false, bDown = false; int N = 0, Passes = 0;
		const auto Played = [](const char16_t* Key) { int Sum = 0; for (const auto& [Name, Count] : gSounds) { if (Name.find(Key) != W16::npos) { Sum += Count; } } return Sum; };
		const int SlapsBefore = Played(u"/Slap");
		for (; Mode->Stage != EArenaStage::MatchEnd && N < 60 * 60 * 6; ++N)
		{
			gHold.clear();
			if (Mode->Stage == EArenaStage::Fight)
			{
				if (bSure) { TArray<FString> Words; Words.Add(TEXT("can")); Words.Add(TEXT("2")); Mode->Try(Words); Mode->Match.F[0].Hp = Mode->Match.F[0].Def->Hp; }
				const Arena::FInput In = Bot.Think(Mode->Match, 0, 1 / 60.0);
				if (In.My > .1) { gHold.insert("W"); } if (In.My < -.1) { gHold.insert("S"); } if (In.Mx > .1) { gHold.insert("D"); } if (In.Mx < -.1) { gHold.insert("A"); } if (In.bBlock) { gHold.insert("L"); }
				const char* const Keys[] = { nullptr, "J", "K", "SpaceBar", "U", "O", "I" };
				if (Keys[static_cast<int>(In.Press)]) { gTap.insert(Keys[static_cast<int>(In.Press)]); }
				if (Mode->Match.Charge.bActive) { bCrash = true; }
			}
			if (Mode->Stage == EArenaStage::Finisher && !bFinisher) { bFinisher = true; ++Finishers; ++Seen[Mode->Match.Winner == 0 ? Mode->Player : Mode->Rival]; }
			Frame();
			if (!SteedRight(Mode)) { return 1; }
			Most = std::max(Most, Mode->Fx->Bits.Num());
			for (const auto& Actor : Mode->Actors) { if (Actor->Musket && Actor->Weapon->GetStaticMesh() == Actor->Musket.Get()) { ++Aims; } }
			for (const auto& Actor : Mode->Actors) // montaj duruma uymalı, elma yalnız zaferde görünmeli
			{
				if (!Actor->Body) { continue; }
				const UArenaAnimInstance* Anim = Cast<UArenaAnimInstance>(Actor->Body->GetAnimInstance());
				if (!Anim || !std::isfinite(Anim->ForwardSpeed + Anim->RightSpeed)) { std::puts("govde animasyonu yok"); return 1; }
				const W16 Now = Anim->Now ? Anim->Now->n : W16(); const Arena::EState State = Actor->LastState;
				const W16 Due = State == Arena::EState::Stun ? u"Stun" : State == Arena::EState::Ko ? u"Ko" : State == Arena::EState::Win ? u"Win" : u"";
				if (!Due.empty() ? Now != Due : Now == u"Stun" || Now == u"Ko" || Now == u"Win") { std::printf("montaj duruma uymuyor: %s, durum %d, cekirdek %d, sure %.3f/%.3f, sahne %d, mac %d, kare %d, donma %.3f\n", std::string(Now.begin(), Now.end()).c_str(), static_cast<int>(State), static_cast<int>(Mode->Match.F[Actor == Mode->Actors[0] ? 0 : 1].State), Mode->Match.F[Actor == Mode->Actors[0] ? 0 : 1].T, Mode->Match.F[Actor == Mode->Actors[0] ? 0 : 1].Dur, static_cast<int>(Mode->Stage), Run, N, Mode->Match.Freeze); return 1; }
				if ((Now == u"Stun") != Anim->bLoops) { std::puts("sersemleme dongusu yanlis"); return 1; }
				if (Actor->Look == Look && (Actor->Offhand->GetStaticMesh() == &Apple) != (Now == u"Win")) { std::puts("elma yanlis yerde"); return 1; }
				++Bodies; Stuns += Now == u"Stun"; Apples += Now == u"Win" && Actor->Look == Look;
				if (Actor->Look == Hun) // ip dışarıdayken elde yalnız sap durur; zaferde el boş, taş önde
				{
					const UStaticMesh* const Held = Actor->Offhand->GetStaticMesh(); const bool bOut = Actor->Whip->IsOut();
					if (Held != (bOut ? &Handle : Now == u"Win" ? nullptr : &Coil)) { std::printf("kirbac elde yanlis: ip %d, sahne %d, kare %d\n", bOut, static_cast<int>(Mode->Stage), N); return 1; }
					if (bOut && Now != u"S1" && Now != u"Intro") { std::puts("kirbac yanlis harekette acik"); return 1; }
					if ((Actor->Ground->GetStaticMesh() == &Stone) != (Now == u"Win") || (Now == u"Win" && (Actor->Ground->L.Z > 0 || Actor->Ground->L.X != 0 || (Actor->GroundAge > .56f && Actor->Ground->L.Size() > .01)))) { std::puts("tas yanlis yerde"); return 1; }
					Lashes += bOut; Stones += Now == u"Win"; if (bOut && Now == u"S1") { Cracks += Actor->Whip->bAimed; }
				}
				if (Actor->Look != Sage) { continue; }
				const bool bPot = Actor->Offhand->GetStaticMesh() == &Pot, bKettle = Actor->Ground->GetStaticMesh() == &Kettle;
				if (bPot && Now != u"S1" && Now != u"Counter") { std::puts("kazan yanlis yerde"); return 1; }
				if (bKettle != (Now == u"Win")) { std::puts("oturulan kazan yanlis yerde"); return 1; }
				if (bKettle && Actor->GroundAge > .62f && Actor->Ground->L.Size() > .01) { std::puts("kazan yerine oturmadi"); return 1; }
				if (Now == u"Counter" && Actor->PropLeft > .1f && !bPot) { std::puts("karsilikta kazan elinde degil"); return 1; }
				Pots += bPot; Kettles += bKettle;
				const bool bStar = Mode->Stage == EArenaStage::Intro && Mode->Introducing == (Actor == Mode->Actors[0] ? 0 : 1);
				if (Actor->Mates.Num() != 1 || InSight(Actor->Mates.m.begin()->second) != bStar) { std::puts("esek yanlis yerde"); return 1; }
				Rides += bStar;
			}
			if (gLooks && Mode->Stage == EArenaStage::Finisher && (Mode->Match.Winner == 0 ? Mode->Player : Mode->Rival) == 3) { for (int I = 0; I < AArenaHorde::Count; ++I) { Passes += Mode->Horde->Passed(I); } }
			for (const auto& Bit : Mode->Fx->Bits) { Stuck += Bit.bStick && Bit.bRest; Births += Bit.Flight > 0.f; Tosses += Mode->Fx->Pool[Bit.Slot]->GetStaticMesh() == &Pot; }
			for (const auto& Water : Mode->Fx->Waters)
			{
				if (!Water.bLive) { continue; }
				if (!std::isfinite(Water.Front) || Water.Front < 0 || Water.Reach < 100) { std::puts("su yuzeyi bozuk"); return 1; }
				Waves += !Water.bPond; Ponds += Water.bPond;
				if (Water.bPond && (Mode->Match.Winner < 0 || (Mode->Match.Winner == 0 ? Mode->Player : Mode->Rival) != 1)) { std::puts("gol yanlis yerde"); return 1; }
			}
			if (Mode->Stage == EArenaStage::Finisher && (Mode->Match.Winner == 0 ? Mode->Player : Mode->Rival) == 4)
			{
				if (gAssets && !SlapAt && Played(u"/Slap") > SlapsBefore) { SlapAt = Mode->SceneTime; }
				double High = 0; const auto Loser = Mode->Shown(1 - Mode->Match.Winner, High); bDown = Loser.State == Arena::EState::Ko && High < .01 && Mode->SceneTime > 4;
			}
			const bool bBattal = (Mode->Match.Winner == 0 ? Mode->Player : Mode->Rival) == 2;
			if (Mode->Stage == EArenaStage::Finisher && bBattal && Mode->SceneTime > .8f && Mode->SceneTime < 1.7f)
			{
				double Unused = 0; int Stones = 0; double High = 0; FVector Mid(0, 0, 0);
				for (const auto& Bit : Mode->Fx->Bits) { if (Bit.Wait > 0) { ++Stones; High = std::max(High, Bit.Place.Z); Mid = Mid + Bit.Place * (1.0 / 45); } }
				const auto Loser = Mode->Shown(1 - Mode->Match.Winner, Unused); const auto& Star = Mode->Match.F[Mode->Match.Winner];
				const FVector From = AArenaFighter::ToWorld(Star.X, Star.Z), Toward = (Mid - From).GetSafeNormal2D();
				if (Stones != 45 || High < 290) { std::printf("sur eksik %d %f\n", Stones, High); return 1; }
				if (FVector::DotProduct(Mid - AArenaFighter::ToWorld(Loser.X, Loser.Z), Toward) < 25) { std::puts("rakip surun icinde"); return 1; }
				if (FVector::DotProduct(Mid - Mode->Camera->P, Toward) < 60) { std::puts("kamera surun arkasinda"); return 1; }
				++Walls;
			}
			if (Mode->Fx->Bits.Num() + Mode->Fx->Free.Num() != Mode->Fx->Pool.Num()) { std::puts("parca havuzu tutarsiz"); return 1; }
			if (Mode->Camera->P.Size2D() > 1001 || Mode->Camera->P.Z < 20) { std::printf("kamera alan disinda %f %f\n", Mode->Camera->P.Size2D(), Mode->Camera->P.Z); return 1; }
		}
		if (Mode->Stage != EArenaStage::MatchEnd) { std::puts("mac bitmedi"); return 1; }
		if (gAssets && Played(u"/Vo") != Played(u"/VoEndYeniceri")) { std::puts("cazgir hala konusuyor"); return 1; }
		if (SlapAt > 0)
		{
			if (Played(u"/Slap") != SlapsBefore + 1 || SlapAt < 3.70f || SlapAt > 3.76f || !bDown) { std::printf("tokat ani yanlis %f\n", SlapAt); return 1; }
			++Slaps; SlapAt = 0;
		}
		if (Mode->Horde) { for (const auto& Horse : Mode->Horde->Horses) { if (Horse->IsVisible() || Horse->bTicks) { std::puts("suvari ortada kaldi"); return 1; } } }
		if (Passes) { if (Passes != AArenaHorde::Count) { std::printf("suvari eksik: %d\n", Passes); return 1; } ++Rode; }
		if (Mode->Set->Dark > 0.01f) { std::puts("isik kisik kaldi"); return 1; }
		for (int I = 0; I < 60; ++I) { Frame(); }
		Tap("M"); if (Mode->Stage != EArenaStage::Menu) { std::puts("menuye donmedi"); return 1; }
		for (const auto& Water : Mode->Fx->Waters) { if (Water.bLive) { std::puts("gol menude kaldi"); return 1; } }
		for (AActor* Actor : World.All) { if (Actor->gone) { continue; } if (AArenaFighter* One = dynamic_cast<AArenaFighter*>(Actor); One && One->Mates.Num() && InSight(One->Mates.m.begin()->second)) { std::puts("esek menude"); return 1; } }
		Frame();
		if (gLooks && Mode->Place == 0) // hazır seviye: ışıkları kısılır, geri gelir, arena değişince kapanır
		{
			AArenaSet& Set = *Mode->Set; const auto Lit = [&Set](float Left) { return Set.SceneLights.Num() == 2 && std::abs(Set.SceneLights[0]->Intensity - 10.f * Left) < .01f && std::abs(Set.SceneLights[1]->Intensity - 4.f * Left) < .01f; };
			if (gScenes != 1 || !Set.HasScene() || !Lit(1.f) || Set.SceneLoose.Num() != 1 || !Set.SceneSky || !Set.SceneFog) { std::puts("hazir seviye baglanmadi"); return 1; }
			Set.Dim(1.f); Frame(); if (!Lit(.1f)) { std::puts("seviye kararmiyor"); return 1; }
			Set.Dim(0.f); Frame(); if (!Lit(1.f)) { std::puts("seviye karanlik kaldi"); return 1; }
			Tap("R"); if (gScenes != 0 || Set.HasScene()) { std::puts("seviye kapanmadi"); return 1; }
			for (int I = 0; I < 3; ++I) { Tap("R"); } if (gScenes != 1) { std::puts("seviye geri gelmedi"); return 1; }
			++Scenes;
		}
	}
	std::printf("Attila: ip %d karede acik, %d karede rakibe uzandi, suvariler %d kez gecti, tas %d, saplanan ok %d\n", Lashes, Cracks, Rode, Stones, Stuck);
	if (!Lashes || !Cracks || !Rode || !Stones || !Stuck) { std::puts("Attila sinanmadi"); return 1; }
	std::printf("61 mac tamam, bitirici %d (Keloglan %d, Hoca %d, Battal %d, Attila %d, Yeniceri %d), at hucumu %d, en cok parca %d\n", Finishers, Seen[0], Seen[1], Seen[2], Seen[3], Seen[4], bCrash, Most);
	for (const char16_t* Key : { u"/CrowdStart", u"/CrowdHail", u"/CrowdCheer", u"/CrowdOoh", u"/CrowdGasp", u"/CrowdAww", u"/CrowdWin" })
	{
		int Sum = 0; for (const auto& [Name, Count] : gSounds) { if (Name.find(Key) != W16::npos) { Sum += Count; } }
		std::printf("%d ", Sum); if (!Sum) { std::puts("seyirci sesi hic calmadi"); return 1; }
	}
	std::puts("seyirci sesleri");
	for (const char16_t* Key : { u"/AnlatBasla", u"/AnlatSiftah", u"/AnlatAgir", u"/AnlatSeri", u"/AnlatSavus", u"/AnlatBosa", u"/AnlatAzcan", u"/AnlatHazir", u"/AnlatSerdi", u"/AnlatKazandi", u"/AnlatKaybetti" })
	{
		int Sum = 0; for (const auto& [Name, Count] : gSounds) { if (Name.find(Key) != W16::npos) { Sum += Count; } }
		std::printf("%d ", Sum); if (!Sum) { std::puts("anlatici bu durumda hic konusmadi"); return 1; }
	}
	std::puts("anlatici sozleri");
	for (const auto& [Name, Count] : gSounds) { std::printf("%s:%d ", std::string(Name.begin() + 19, Name.begin() + 19 + static_cast<long>((Name.size() - 20) / 2)).c_str(), Count); }
	std::printf("\nsur karesi %d, tufek karesi %d, zamaninda inen tokat %d\n", Walls, Aims, Slaps);
	std::printf("hazir seviye denetimi %d, govdeli kare %d (sersem %d, elma %d)\n", Scenes, Bodies, Stuns, Apples);
	for (const char16_t* Key : { u"/Kazan", u"/Nal" }) { for (const auto& [Name, Count] : gSounds) { if (Name.find(Key) != W16::npos) { Hooves += Count; } } }
	std::printf("Hoca: esekli giris karesi %d, kalkan kazan %d, atilan kazan %d, dogan kazan %d, oturulan kazan %d, dalga %d, gol %d, kazan ve nal sesi %d\n", Rides, Pots, Tosses, Births, Kettles, Waves, Ponds, Hooves);
	std::printf("Askar: gelis karesi %d, kosu %d, saha kalkis %d, eski at %d\n", gSteed[0], gSteed[1], gSteed[2], gSteed[3]);
	if (!gStock) { std::puts("NOT: Import klasoru yok, dosya denetimi atlandi"); }
	for (const W16& Name : gMissing) { std::printf("DOSYA YOK %s\n", std::string(Name.begin(), Name.end()).c_str()); }
	return !Rides || !Pots || !Tosses || !Births || !Kettles || !Waves || !Ponds || !Hooves || !gSteed[0] || !gSteed[1] || !gSteed[2] || !gSteed[3] || Finishers < 20 || !Scenes || !Stuns || !Apples || !Walls || !Aims || !Slaps || !Seen[0] || !Seen[1] || !Seen[2] || !Seen[3] || !Seen[4] || !gMissing.empty();
}
