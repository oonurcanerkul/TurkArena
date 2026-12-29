// Türk Arena dövüş çekirdeği. Unreal'a bağlı değildir; tek başına derlenip test edilir.
// Birimler: metre ve saniye. X/Z yatay düzlem; Unreal'da X->X, Z->Y olarak kullanılır.
#pragma once
#include <functional>
#include <string>
#include <vector>

namespace Arena
{
constexpr double Limit = 7.6;
constexpr double RoundTime = 75.0;

enum class EState { Idle, Light, Heavy, Skill, Cast, Call, Counter, Block, Dodge, Hit, Stun, Ko, Win };
enum class EMove { None, Light, Heavy, Dodge, S1, S2, Special };
enum class EKind { Melee, Shot, Ring, Drop, Trap, Counter, Charge, Copy };
enum class EShape { Plain, Stone, Whip, Arrow };
enum class EPhase { None, Windup, Strike, Recover };
enum class EEvent { Light, Heavy, Dodge, Empty, Skill, Cast, Whiff, Hit, Block, Break, Parry, Miss, Splat, Pulse, Slip, Countered, Charge, Crash, Over };

struct FMoveDef
{
	const char* Name = "";
	EKind Kind = EKind::Melee;
	double Windup = 0, Active = 0, Recover = 0;   // hazırlık, isabet penceresi, toparlanma
	double Damage = 0, Range = 0, Lunge = 0, Push = 0, Stun = 0;
	double Cost = 0;
	int Hits = 0;                                 // 0: tek isabet
	double Speed = 0, Radius = 0, Homing = 0;     // mermi
	double Slow = 0;
	EShape Shape = EShape::Plain;
	int Count = 0;
	double Gap = 0, MaxRadius = 0;                // dalga
	bool bAir = false, bSpin = false, bDark = false;
};
struct FFighterDef
{
	const char* Id = "";
	const char* Name = "";
	const char* Role = "";
	double Hp = 100, Speed = 4, Radius = .4, Leech = 0;
	double Parry = .17;                           // savuşturma penceresi
	bool bArmor = false;                          // ağır vuruşa hazırlanırken sendelemez
	bool bDodgeEdge = false;                      // kaçınma sonrası sert vuruş
	std::vector<FMoveDef> Light;
	FMoveDef Heavy, S1, S2, Special;
};
struct FInput
{
	double Mx = 0, My = 0;                        // sağ+, rakibe doğru+
	bool bBlock = false;
	EMove Press = EMove::None;
	double Turn = 0;                              // boştayken rakip yönünden sapma, radyan: oyuncu fareyle başka yöne bakabilir. Saldırırken ve blokta yine rakibe döner
};
struct FFighter
{
	const FFighterDef* Def = nullptr;
	double X = 0, Z = 0, Face = 0, Hp = 0, Energy = 0;
	EState State = EState::Idle;
	double T = 0, Dur = 0;
	const FMoveDef* Move = nullptr;               // etkin yakın saldırı
	const FMoveDef* Spell = nullptr;              // etkin özel hareket
	int Combo = 0, HitCount = 0;
	double Chain = 0, NextHit = 1e9;
	bool bHit = false;
	double Vx = 0, Vz = 0, Dx = 0, Dz = 0, Mx = 0, My = 0;
	EMove Buffer = EMove::None, Last = EMove::Light;
	double BufferT = 0, BlockT = 9, Slow = 0, Edge = 0;
	double Tap = 9;                               // son blok basışından beri: tuşa durmadan basmak savuşturmaz
};
struct FShot { const FMoveDef* Def; int Owner; int Id; double X, Z, Dx, Dz, T; bool bPassed, bDead; EShape Shape; double Damage, Push, Stun, Slow; bool bFall, bSet; };
struct FTrap { const FMoveDef* Def; int Owner; int Id; double X, Z, T; bool bDead; };
// At hücumu: rakibi omzuna takıp duvara taşır. Along/Side: taşınanın ata göre yeri, Lane: hangi yanda.
struct FCharge { bool bActive = false; int Owner = 0, Id = 0; double X = 0, Z = 0, Dx = 0, Dz = 0, T = 0; bool bDone = false, bTried = false, bCarry = false; double Along = 0, Side = 0, Lane = 0; };
struct FRing { const FMoveDef* Def; int Owner; int Id; double X, Z, R, T; bool bOn, bDone, bDead; };
struct FEvent { EEvent Type; int Who; double Damage; EMove Move; int Combo; };

struct FWorldState
{
	FFighter F[2];
	std::vector<FShot> Shots;
	std::vector<FRing> Rings;
	std::vector<FTrap> Traps;
	FCharge Charge;
	std::vector<FEvent> Events;
	std::function<double()> Rnd;
	double Time = RoundTime, Freeze = 0;
	bool bOver = false, bTimeUp = false;
	int Winner = -1, NextId = 1;
};

const std::vector<FFighterDef>& Roster();
FWorldState MakeWorld(int A, int B, std::function<double()> InRandom);
void Step(FWorldState& W, const FInput (&In)[2], double Dt);
bool IsAttack(const FFighter& F);
EPhase Phase(const FFighter& F);
bool IsGuarded(const FFighter& F);                // siper (kazan, kalkan) hâlâ kapalı mı
const FMoveDef& MoveOf(const FFighterDef& D, EMove M, int Combo = 0);

struct FLevel { const char* Name; double React, Defend, Parry, Dodge, Think, Aggro, Special, Learn; };
const FLevel& Level(int Index);                   // 0 Çırak, 1 Kalfa, 2 Usta

// Rakibin tuşlarını değil, yalnızca başlamış hamlesini gecikmeyle görür. Dövüşçüsüne göre huyu değişir; huy kurallara dokunmaz.
class FBrain
{
public:
	FBrain(int LevelIndex, std::function<double()> InRandom);
	FInput Think(const FWorldState& W, int I, double Dt);
private:
	FLevel L;
	std::function<double()> Rnd;
	double Wait = .6, ActT = 0, BlockT = 0, Mx = 0, My = 0;
	std::string Seen;
	EMove Act = EMove::None;
	bool bActBlock = false, bWary = false, bLeave = false, bWasOpen = false;
	int Combo = 0, Same = 0;                      // Same: rakip aynı vuruşu kaç kez üst üste başlattı
	EState Habit = EState::Idle;
	double Back = 0;                              // geri çekilme süresi
};
}
