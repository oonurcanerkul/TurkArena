#include "ArenaCombat.h"
#include <algorithm>
#include <cmath>

namespace Arena
{
namespace
{
constexpr double DodgeTime = .36, DodgeSafe = .27, CallTime = .55, ChargeSpeed = 15, ParryRest = .7, EnergyMax = 100, HalfPi = 1.57079632679489661923;
enum class EResult { Miss, Parry, Block, Hit };
enum class ESource { Light, Heavy, Skill, Shot, Ring, Drop, Trap, Charge, Back };

FMoveDef Strike(double W, double A, double R, double Dmg, double Range, double Lunge, double Push, double Stun)
{
	FMoveDef M;
	M.Windup = W; M.Active = A; M.Recover = R; M.Damage = Dmg; M.Range = Range; M.Lunge = Lunge; M.Push = Push; M.Stun = Stun;
	return M;
}

std::vector<FFighterDef> BuildRoster()
{
	FFighterDef K;
	K.Id = "Keloglan"; K.Name = "Keloğlan"; K.Role = "Kurnaz masal kahramanı"; K.Hp = 156; K.Speed = 4.4; K.Radius = .45;
	K.Light = { Strike(.13, .09, .17, 5, 2, 3.2, 1.6, .28), Strike(.12, .09, .18, 5, 2, 3.2, 1.6, .28), Strike(.19, .1, .32, 9, 2.2, 4.2, 5.5, .45) };
	K.Heavy = Strike(.42, .12, .38, 14, 2.4, 5, 6, .55);
	K.S1 = Strike(.26, 0, .26, 9, 0, 0, 2, .4); K.S1.Name = "Sapan taşı"; K.S1.Kind = EKind::Shot; K.S1.Shape = EShape::Stone; K.S1.Cost = 25; K.S1.Speed = 14; K.S1.Radius = .3;
	K.S2 = Strike(.2, .5, .3, 5, 2.2, 5, 1.5, .45); K.S2.Name = "Fırıldak"; K.S2.Cost = 35; K.S2.Hits = 3; K.S2.bSpin = true;
	K.Special.Name = "Al, aynısından!"; K.Special.Kind = EKind::Copy; K.Special.Cost = 100;

	FFighterDef H;
	H.Id = "Hoca"; H.Name = "Nasreddin Hoca"; H.Role = "Hazırcevap bilge"; H.Hp = 168; H.Speed = 3.9; H.Radius = .46; H.Parry = .22;
	H.Light = { Strike(.16, .1, .2, 6, 2, 3, 1.8, .3), Strike(.15, .1, .2, 6, 2, 3, 1.8, .3), Strike(.24, .12, .36, 10, 2.2, 4, 6, .5) };
	H.Heavy = Strike(.48, .13, .42, 16, 2.3, 5, 7, .6);
	H.S1 = Strike(.04, .62, .3, 15, 0, 0, 6, .9); H.S1.Name = "Kazan doğurdu"; H.S1.Kind = EKind::Counter; H.S1.Cost = 25; H.S1.Speed = 18; H.S1.Radius = .3;
	H.S2 = Strike(.3, 0, .32, 9, 0, 0, 3, .75); H.S2.Name = "Parayı veren düdüğü çalar"; H.S2.Kind = EKind::Ring; H.S2.Cost = 35; H.S2.Count = 1; H.S2.MaxRadius = 3; H.S2.Speed = 9;
	H.Special = Strike(.5, 0, .55, 10, 0, 0, 2, .55); H.Special.Name = "Göle maya"; H.Special.Kind = EKind::Ring; H.Special.Cost = 100; H.Special.Count = 3; H.Special.Gap = .32; H.Special.MaxRadius = 7; H.Special.Speed = 8; H.Special.Slow = 3;

	FFighterDef B;
	B.Id = "Battal"; B.Name = "Battal Gazi"; B.Role = "Sabırlı kalkan ustası"; B.Hp = 176; B.Speed = 3.5; B.Radius = .52; B.Parry = .2;
	B.Light = { Strike(.17, .1, .2, 6, 2, 3, 1.8, .3), Strike(.17, .1, .21, 6, 2, 3, 1.8, .3), Strike(.25, .11, .38, 10, 2.2, 4, 6, .5) };
	B.Heavy = Strike(.52, .13, .44, 17, 2.4, 5, 7.5, .6);
	B.S1 = Strike(.04, .5, .35, 10, 0, 0, 3, 1.2); B.S1.Name = "Kalkan duvarı"; B.S1.Kind = EKind::Counter; B.S1.Cost = 25;
	B.S2 = Strike(.28, .3, .4, 14, 1.9, 11, 7, .65); B.S2.Name = "Kale yaran"; B.S2.Cost = 35;
	B.Special = Strike(CallTime, 0, .35, 14, 0, 0, 5, 1.2); B.Special.Name = "Aşkar hücumu"; B.Special.Kind = EKind::Charge; B.Special.Cost = 100;

	FFighterDef A;
	A.Id = "Attila"; A.Name = "Attila"; A.Role = "Tanrı'nın Kırbacı"; A.Hp = 156; A.Speed = 4.1; A.Radius = .5; A.Parry = .13;
	A.Light = { Strike(.14, .1, .2, 6, 2.3, 3.4, 1.4, .3), Strike(.14, .1, .21, 6, 2.3, 3.4, 1.4, .3), Strike(.22, .12, .42, 11, 2.5, 4.5, 5, .5) };
	A.Heavy = Strike(.46, .14, .52, 17, 2.8, 5, 6.5, .6);
	A.S1 = Strike(.24, 0, .34, 8, 0, 0, -11, .7); A.S1.Name = "Kırbaç"; A.S1.Kind = EKind::Shot; A.S1.Shape = EShape::Whip; A.S1.Cost = 30; A.S1.Speed = 16; A.S1.Radius = .35;
	A.S2 = Strike(.22, .55, .42, 5, 2.5, 4, 1.5, .45); A.S2.Name = "Bozkır fırtınası"; A.S2.Cost = 35; A.S2.Hits = 3; A.S2.bSpin = true;
	A.Special = Strike(.5, 0, .4, 8, 0, 0, 2, .5); A.Special.Name = "Tanrı'nın gazabı"; A.Special.Kind = EKind::Drop; A.Special.Shape = EShape::Arrow; A.Special.Cost = 100; A.Special.Count = 9; A.Special.Radius = .85;

	FFighterDef Y;
	Y.Id = "Yeniceri"; Y.Name = "Yeniçeri"; Y.Role = "Ocağın tokatçısı"; Y.Hp = 158; Y.Speed = 4; Y.Radius = .48; Y.Parry = .16;
	Y.Light = { Strike(.15, .1, .19, 6, 2.1, 3.4, 1.6, .3), Strike(.14, .1, .2, 6, 2.1, 3.4, 1.6, .3), Strike(.23, .11, .37, 10, 2.3, 4.4, 5.5, .5) };
	Y.Heavy = Strike(.47, .13, .43, 16, 2.4, 5, 7, .6);
	Y.S1 = Strike(.42, 0, .42, 11, 0, 0, 4, .5); Y.S1.Name = "Tüfek ateşi"; Y.S1.Kind = EKind::Shot; Y.S1.Cost = 30; Y.S1.Speed = 24; Y.S1.Radius = .25;
	Y.S2 = Strike(.24, .32, .36, 7, 2.2, 7, 3, .5); Y.S2.Name = "Yatağan biçişi"; Y.S2.Cost = 35; Y.S2.Hits = 2;
	Y.Special = Strike(.44, .15, .5, 26, 2.2, 8, 11, 1); Y.Special.Name = "Osmanlı tokadı"; Y.Special.Cost = 100;

	return { K, H, B, A, Y };
}

void Set(FFighter& F, EState S, double Dur = 0) { F.State = S; F.T = 0; F.Dur = Dur; F.bHit = false; }
void Gain(FFighter& F, double N) { F.Energy = std::min(EnergyMax, F.Energy + N); }
void Emit(FWorldState& W, EEvent E, int Who, double Damage = 0, EMove M = EMove::None, int Combo = 0) { W.Events.push_back({ E, Who, Damage, M, Combo }); }

void Begin(FWorldState& W, int I, EMove Kind)
{
	FFighter& F = W.F[I];
	if (Kind == EMove::Light)
	{
		F.Combo = F.Chain > 0 ? (F.Combo + 1) % static_cast<int>(F.Def->Light.size()) : 0;
		F.Move = &F.Def->Light[F.Combo]; F.Last = Kind; Set(F, EState::Light); Emit(W, EEvent::Light, I, 0, Kind, F.Combo);
	}
	else if (Kind == EMove::Heavy)
	{
		F.Move = &F.Def->Heavy; F.Last = Kind; F.Combo = 0; Set(F, EState::Heavy); Emit(W, EEvent::Heavy, I, 0, Kind);
	}
	else if (Kind == EMove::Dodge)
	{
		const double Fx = std::sin(F.Face), Fz = std::cos(F.Face), Len = std::hypot(F.Mx, F.My);
		const double Mx = Len < .2 ? 0 : F.Mx / Len, My = Len < .2 ? -1 : F.My / Len;
		F.Dx = Fx * My - Fz * Mx; F.Dz = Fz * My + Fx * Mx;
		F.Move = nullptr; Set(F, EState::Dodge, DodgeTime); Emit(W, EEvent::Dodge, I, 0, Kind);
	}
	else
	{
		const FMoveDef* Pick = &MoveOf(*F.Def, Kind);
		if (F.Energy >= Pick->Cost && Pick->Kind == EKind::Copy)
		{
			// Rakibin son hamlesi: vuruşsa güçlendirilir, özel hareketse aynen yapılır.
			static const FMoveDef CopyLight = Strike(.30, .14, .35, 20, 3.0, 9, 7, .7), CopyHeavy = Strike(.38, .16, .40, 27, 3.2, 9, 9, .8);
			const FFighter& O = W.F[1 - I]; const FMoveDef& Theirs = MoveOf(*O.Def, O.Last);
			if (O.Last == EMove::Light || O.Last == EMove::Heavy || Theirs.Kind == EKind::Copy || O.State == EState::Counter) // siper kopyalanmaz, ona vurulur
			{
				F.Energy -= Pick->Cost; F.Move = O.Last == EMove::Light ? &CopyLight : &CopyHeavy; F.Last = Kind; F.HitCount = 0;
				Set(F, EState::Skill); Emit(W, EEvent::Skill, I, 0, Kind); return;
			}
			F.Energy -= Pick->Cost - Theirs.Cost; Pick = &Theirs;
		}
		const FMoveDef& K = *Pick;
		if (F.Energy < K.Cost) { Emit(W, EEvent::Empty, I, 0, Kind); return; }
		F.Energy -= K.Cost; F.Spell = &K; F.Last = Kind;
		if (K.Kind == EKind::Melee) { F.Move = &K; F.HitCount = 0; Set(F, EState::Skill); }
		else if (K.Kind == EKind::Charge) { F.Move = nullptr; Set(F, EState::Call, CallTime + .35); }
		else if (K.Kind == EKind::Counter) { F.Move = nullptr; F.HitCount = 0; Set(F, EState::Counter, K.Active + K.Recover); }
		else { F.Move = nullptr; Set(F, EState::Cast, K.Windup + K.Recover); }
		Emit(W, EEvent::Skill, I, 0, Kind);
	}
}

void Release(FWorldState& W, int I)
{
	const FFighter& F = W.F[I]; const FMoveDef& K = *F.Spell;
	const double Fx = std::sin(F.Face), Fz = std::cos(F.Face);
	Emit(W, EEvent::Cast, I, 0, F.Last);
	if (K.Kind == EKind::Shot)
	{
		W.Shots.push_back({ &K, I, W.NextId++, F.X + Fx * .7, F.Z + Fz * .7, Fx, Fz, 0, false, false, K.Shape, K.Damage, K.Push, K.Stun, K.Slow, false, false });
	}
	else if (K.Kind == EKind::Drop)
	{
		for (int N = 0; N < K.Count; N++) W.Shots.push_back({ &K, I, W.NextId++, 0, 0, 0, 0, -.35 - N * .24, false, false, K.Shape, K.Damage, K.Push, K.Stun, K.Slow, true, false });
	}
	else if (K.Kind == EKind::Trap)
	{
		W.Traps.erase(std::remove_if(W.Traps.begin(), W.Traps.end(), [I](const FTrap& T) { return T.Owner == I; }), W.Traps.end());
		const FFighter& O = W.F[1 - I]; const double D = std::min(2.4, std::hypot(O.X - F.X, O.Z - F.Z) * .6);
		W.Traps.push_back({ &K, I, W.NextId++, F.X + Fx * D, F.Z + Fz * D, 0, false });
	}
	else for (int N = 0; N < K.Count; N++) W.Rings.push_back({ &K, I, W.NextId++, F.X, F.Z, .3, -N * K.Gap, false, false, false });
}

EResult Hurt(FWorldState& W, int I, const FMoveDef& M, double DirX, double DirZ, ESource Src)
{
	FFighter& F = W.F[I]; FFighter& A = W.F[1 - I];
	const bool bFar = Src == ESource::Shot || Src == ESource::Ring || Src == ESource::Drop || Src == ESource::Trap, bLight = Src == ESource::Light;
	const bool bCharge = Src == ESource::Charge, bBack = Src == ESource::Back;
	double Dmg = M.Damage;
	if (A.Edge > 0 && bLight) { Dmg *= 1.5; A.Edge = 0; }
	if (IsGuarded(F) && !bCharge && !bBack)
	{
		if (bFar) { F.bHit = true; Gain(F, 12); Emit(W, EEvent::Block, I); return EResult::Block; }
		const FMoveDef& K = *F.Spell; Set(F, EState::Idle); F.Spell = nullptr; Emit(W, EEvent::Countered, I);
		Hurt(W, 1 - I, K, -DirX, -DirZ, ESource::Back); return EResult::Parry;
	}
	if (F.State == EState::Dodge && F.T < DodgeSafe) { if (!bCharge) { Gain(F, 8); Emit(W, EEvent::Miss, I); } return EResult::Miss; }
	if (F.State == EState::Block)
	{
		if (F.BlockT <= F.Def->Parry && !bCharge && !bBack)
		{
			F.Tap = 9; if (bFar) Gain(F, 15);
			else { Set(A, EState::Stun, 1.05); A.Move = nullptr; Gain(F, 22); W.Freeze = .11; }
			Emit(W, EEvent::Parry, I); return EResult::Parry;
		}
		const double Part = bLight ? .1 : bFar ? .25 : .45;
		F.Hp = std::max(0.0, F.Hp - Dmg * Part); F.Vx = DirX * M.Push * .8; F.Vz = DirZ * M.Push * .8;
		Gain(F, 5); Gain(A, 3); W.Freeze = .03;
		if (!bLight && !bFar) { Set(F, EState::Hit, .5); F.Move = nullptr; } // ağır saldırı blok kırar
		Emit(W, bLight || bFar ? EEvent::Block : EEvent::Break, I, Dmg * Part);
		return EResult::Block;
	}
	F.Hp = std::max(0.0, F.Hp - Dmg); Gain(F, Dmg * .75);
	if (bLight || Src == ESource::Heavy) Gain(A, Dmg * 1.15);
	if (A.Def->Leech > 0) A.Hp = std::min(A.Def->Hp, A.Hp + Dmg * A.Def->Leech);
	if (M.Slow > 0) F.Slow = M.Slow;
	const bool bArmored = F.Def->bArmor && F.State == EState::Heavy && Phase(F) == EPhase::Windup && bLight;
	if (!bArmored) { F.Vx = DirX * M.Push; F.Vz = DirZ * M.Push; F.Move = nullptr; F.Spell = nullptr; F.Chain = 0; Set(F, EState::Hit, M.Stun); }
	W.Freeze = bLight || M.Hits > 0 || bFar ? .07 : .13;
	Emit(W, EEvent::Hit, I, Dmg);
	return EResult::Hit;
}

// Hurtbox gövde yarıçapı; hitbox önde uzanan, yarım genişliği .3 m olan şerit.
bool Reaches(const FFighter& F, const FFighter& O, double Range)
{
	const double Fx = std::sin(F.Face), Fz = std::cos(F.Face), X = O.X - F.X, Z = O.Z - F.Z;
	const double Along = X * Fx + Z * Fz, Side = std::abs(X * Fz - Z * Fx);
	return Along > -.2 && Along <= Range && Side <= .3 + O.Def->Radius;
}
double Or1(double V) { return V == 0 ? 1 : V; }

void Fly(FWorldState& W, double Dt)
{
	for (FShot& S : W.Shots)
	{
		const FFighter& O = W.F[1 - S.Owner]; const double Was = S.T; S.T += Dt;
		FMoveDef M = *S.Def; M.Damage = S.Damage; M.Push = S.Push; M.Stun = S.Stun; M.Slow = S.Slow;
		if (S.bFall)
		{
			if ((Was < -.35 && S.T >= -.35) || !S.bSet)
			{
				if (S.T < -.36) continue;
				S.bSet = true; S.X = O.X + (W.Rnd() - .5) * 1.5; S.Z = O.Z + (W.Rnd() - .5) * 1.5; S.T = std::max(S.T, -.35);
			}
			if (S.T >= .15)
			{
				S.bDead = true; Emit(W, EEvent::Splat, 1 - S.Owner); const double D = std::hypot(O.X - S.X, O.Z - S.Z);
				if (D < S.Def->Radius && !W.bOver) Hurt(W, 1 - S.Owner, M, (O.X - S.X) / Or1(D), (O.Z - S.Z) / Or1(D), ESource::Drop);
			}
			continue;
		}
		if (S.Def->Homing > 0)
		{
			const double D = Or1(std::hypot(O.X - S.X, O.Z - S.Z)), K = std::min(1.0, S.Def->Homing * Dt);
			S.Dx += ((O.X - S.X) / D - S.Dx) * K; S.Dz += ((O.Z - S.Z) / D - S.Dz) * K;
			const double Len = Or1(std::hypot(S.Dx, S.Dz)); S.Dx /= Len; S.Dz /= Len;
		}
		S.X += S.Dx * S.Def->Speed * Dt; S.Z += S.Dz * S.Def->Speed * Dt;
		if (!W.bOver && !S.bPassed && std::hypot(O.X - S.X, O.Z - S.Z) < S.Def->Radius + O.Def->Radius)
		{
			if (Hurt(W, 1 - S.Owner, M, S.Dx, S.Dz, ESource::Shot) == EResult::Miss) S.bPassed = true;
			else { S.bDead = true; Emit(W, EEvent::Splat, 1 - S.Owner); }
		}
		if (std::hypot(S.X, S.Z) > Limit + 1.5 || S.T > 3) S.bDead = true;
	}
	for (FRing& R : W.Rings)
	{
		R.T += Dt; if (R.T < 0) continue;
		if (!R.bOn) { R.bOn = true; Emit(W, EEvent::Pulse, R.Owner); }
		R.R += R.Def->Speed * Dt;
		const FFighter& O = W.F[1 - R.Owner]; const double X = O.X - R.X, Z = O.Z - R.Z, D = Or1(std::hypot(X, Z));
		if (!R.bDone && !W.bOver && D < R.R + O.Def->Radius) { R.bDone = true; Hurt(W, 1 - R.Owner, *R.Def, X / D, Z / D, ESource::Ring); }
		if (R.R >= R.Def->MaxRadius) R.bDead = true;
	}
	for (FTrap& T : W.Traps)
	{
		T.T += Dt; const FFighter& O = W.F[1 - T.Owner];
		if (T.T > .4 && !W.bOver && O.State != EState::Dodge && std::hypot(O.X - T.X, O.Z - T.Z) < .55)
		{
			T.bDead = true; Emit(W, EEvent::Slip, 1 - T.Owner); Hurt(W, 1 - T.Owner, *T.Def, std::sin(O.Face), std::cos(O.Face), ESource::Trap);
		}
		if (T.T > 9) T.bDead = true;
	}
	W.Traps.erase(std::remove_if(W.Traps.begin(), W.Traps.end(), [](const FTrap& T) { return T.bDead; }), W.Traps.end());
	W.Shots.erase(std::remove_if(W.Shots.begin(), W.Shots.end(), [](const FShot& S) { return S.bDead; }), W.Shots.end());
	W.Rings.erase(std::remove_if(W.Rings.begin(), W.Rings.end(), [](const FRing& R) { return R.bDead; }), W.Rings.end());
}

void Drive(FWorldState& W, double Dt)
{
	static const FMoveDef Bump = Strike(0, 0, 0, 14, 0, 0, 5, 1.2), Slam = Strike(0, 0, 0, 15, 0, 0, -3, .8);
	FCharge& B = W.Charge; FFighter& O = W.F[1 - B.Owner]; B.T += Dt;
	if (!B.bDone) { B.X += B.Dx * ChargeSpeed * Dt; B.Z += B.Dz * ChargeSpeed * Dt; }
	const double Rx = O.X - B.X, Rz = O.Z - B.Z, Along = Rx * B.Dx + Rz * B.Dz, Side = std::abs(Rx * B.Dz - Rz * B.Dx);
	if (!B.bTried && !B.bDone && Along < 1.5 && Along > -1.5 && Side < 1.25 && !W.bOver && !(O.State == EState::Dodge && O.T < DodgeSafe))
	{
		B.Along = Along; B.Side = Rx * B.Dz - Rz * B.Dx; B.Lane = B.Side > .35 ? .62 : -.62; // eksi yan atın sağı: kamera orada
		B.bTried = true; B.bCarry = Hurt(W, 1 - B.Owner, Bump, B.Dx, B.Dz, ESource::Charge) == EResult::Hit && O.Hp > 0;
	}
	if (B.bCarry) // tek karede ışınlanmaz: omza doğru kayar, duvara gelince öne savrulur
	{
		const double Left = Limit - std::hypot(B.X + B.Dx * 1.6, B.Z + B.Dz * 1.6), K = 1 - std::exp(-Dt * 14);
		B.Along += ((Left < 2.2 ? 1.6 : 1.05) - B.Along) * K; B.Side += (B.Lane - B.Side) * K;
		O.X = B.X + B.Dx * B.Along + B.Dz * B.Side; O.Z = B.Z + B.Dz * B.Along - B.Dx * B.Side;
	}
	if (!B.bDone && std::hypot(B.X + B.Dx * 1.6, B.Z + B.Dz * 1.6) >= Limit && B.X * B.Dx + B.Z * B.Dz > 0)
	{
		B.bDone = true; B.T = 0; Emit(W, EEvent::Crash, B.Owner);
		if (B.bCarry && !W.bOver) Hurt(W, 1 - B.Owner, Slam, B.Dx, B.Dz, ESource::Charge);
		B.bCarry = false;
	}
	if (B.bDone && B.T > .5) B.bActive = false;
}

void Finish(FWorldState& W, int Winner, bool bTimeUp)
{
	W.bOver = true; W.bTimeUp = bTimeUp; W.Winner = Winner;
	for (int I = 0; I < 2; I++) { W.F[I].Move = nullptr; Set(W.F[I], Winner < 0 ? EState::Idle : I == Winner ? EState::Win : EState::Ko); }
	Emit(W, EEvent::Over, Winner);
}

void Act(FWorldState& W, int I, const FInput& N, double Dt)
{
	FFighter& F = W.F[I]; const FFighter& O = W.F[1 - I];
	F.T += Dt; F.BufferT -= Dt; F.Chain -= Dt; F.BlockT += Dt; F.Tap += Dt; F.Slow -= Dt; F.Edge -= Dt; F.Mx = N.Mx; F.My = N.My;
	if (N.Press != EMove::None) { F.Buffer = N.Press; F.BufferT = .25; }
	if (F.BufferT <= 0) F.Buffer = EMove::None;
	const double Ox = O.X - F.X, Oz = O.Z - F.Z; double Dist = std::hypot(Ox, Oz); if (Dist == 0) Dist = 1e-4;
	if (F.State == EState::Idle || F.State == EState::Block || (IsAttack(F) && Phase(F) == EPhase::Windup) || (F.State == EState::Cast && !F.bHit) || (F.State == EState::Call && F.T < CallTime * .7))
	{
		const double Raw = std::atan2(Ox, Oz) + (F.State == EState::Idle ? N.Turn : 0) - F.Face;
		F.Face += std::atan2(std::sin(Raw), std::cos(Raw)) * std::min(1.0, Dt * 14);
	}
	const double Fx = std::sin(F.Face), Fz = std::cos(F.Face);
	if (W.bOver) F.Buffer = EMove::None;

	if (IsAttack(F))
	{
		const FMoveDef& M = *F.Move; const EPhase P = Phase(F);
		if (P == EPhase::Strike)
		{
			if (M.Hits > 0 && F.bHit && F.HitCount < M.Hits && F.T >= F.NextHit) F.bHit = false;
			if (Dist > 1.25) { F.X += Fx * M.Lunge * Dt; F.Z += Fz * M.Lunge * Dt; }
			if (!F.bHit && Reaches(F, O, M.Range) && O.State != EState::Ko && !W.bOver)
			{
				F.HitCount++; F.bHit = M.Hits == 0 || F.HitCount >= M.Hits;
				const ESource Src = F.State == EState::Light ? ESource::Light : F.State == EState::Heavy ? ESource::Heavy : ESource::Skill;
				if (Hurt(W, 1 - I, M, Fx, Fz, Src) == EResult::Miss) F.bHit = true;
				if (F.Move && M.Hits > 0 && !F.bHit) { F.bHit = true; F.NextHit = F.T + M.Active / M.Hits * .9; }
			}
		}
		else if (P == EPhase::Recover)
		{
			if (!F.bHit) { F.bHit = true; Emit(W, EEvent::Whiff, I); }
			if (F.State == EState::Light && F.Combo < static_cast<int>(F.Def->Light.size()) - 1 && F.Buffer == EMove::Light && F.T > M.Windup + M.Active + M.Recover * .45)
			{
				F.Chain = .3; F.Buffer = EMove::None; Begin(W, I, EMove::Light);
			}
			else if (F.T >= M.Windup + M.Active + M.Recover) { F.Chain = F.State == EState::Light ? .25 : 0; F.Move = nullptr; Set(F, EState::Idle); }
		}
	}
	else if (F.State == EState::Dodge)
	{
		const double S = 9.5 * (1 - F.T / DodgeTime * .7); F.X += F.Dx * S * Dt; F.Z += F.Dz * S * Dt;
		if (F.T >= F.Dur) { Set(F, EState::Idle); if (F.Def->bDodgeEdge) F.Edge = .5; }
	}
	else if (F.State == EState::Cast)
	{
		if (!F.bHit && F.T >= F.Spell->Windup) { F.bHit = true; Release(W, I); }
		if (F.T >= F.Dur) Set(F, EState::Idle);
	}
	else if (F.State == EState::Call)
	{
		if (!F.bHit && F.T >= CallTime)
		{
			F.bHit = true; FCharge B; B.bActive = true; B.Owner = I; B.Id = W.NextId++; B.X = F.X + Fx; B.Z = F.Z + Fz; B.Dx = Fx; B.Dz = Fz;
			W.Charge = B; Emit(W, EEvent::Charge, I);
		}
		if (F.T >= F.Dur) Set(F, EState::Idle);
	}
	else if (F.State == EState::Counter && F.bHit && F.HitCount == 0 && F.Spell->Speed > 0) // uzaktan gelen karşılandı: Hoca yavru kazanı sahibine yollar
	{
		F.HitCount = 1; const double Dx = Ox / Dist, Dz = Oz / Dist; const FMoveDef& K = *F.Spell;
		W.Shots.push_back({ &K, I, W.NextId++, F.X + Dx * .7, F.Z + Dz * .7, Dx, Dz, 0, false, false, K.Shape, K.Damage, K.Push, K.Stun, K.Slow, false, false });
		Emit(W, EEvent::Countered, I, 0, EMove::S1);
	}
	else if ((F.State == EState::Counter || F.State == EState::Hit || F.State == EState::Stun) && F.T >= F.Dur) Set(F, EState::Idle);

	const auto IsFree = [&F] { return F.State == EState::Idle || F.State == EState::Block; };
	if (IsFree() && !W.bOver)
	{
		if (F.Buffer != EMove::None) { const EMove B = F.Buffer; F.Buffer = EMove::None; Begin(W, I, B); }
		if (IsFree())
		{
			if (N.bBlock && F.State != EState::Block) { Set(F, EState::Block); F.BlockT = F.Tap > ParryRest ? 0 : 1; F.Tap = 0; }
			if (!N.bBlock && F.State == EState::Block) Set(F, EState::Idle);
			const double S = F.Def->Speed * (F.Slow > 0 ? .55 : 1) * (F.State == EState::Block ? .4 : N.My < -.3 ? .8 : 1) / std::max(1.0, std::hypot(N.Mx, N.My));
			F.X += (Fx * N.My - Fz * N.Mx) * S * Dt; F.Z += (Fz * N.My + Fx * N.Mx) * S * Dt;
		}
	}
	F.X += F.Vx * Dt; F.Z += F.Vz * Dt; const double K = std::exp(-Dt * 7); F.Vx *= K; F.Vz *= K;
}
}

const std::vector<FFighterDef>& Roster() { static const std::vector<FFighterDef> R = BuildRoster(); return R; }
bool IsAttack(const FFighter& F) { return F.State == EState::Light || F.State == EState::Heavy || F.State == EState::Skill; }
EPhase Phase(const FFighter& F)
{
	if (!F.Move) return EPhase::None;
	return F.T < F.Move->Windup ? EPhase::Windup : F.T < F.Move->Windup + F.Move->Active ? EPhase::Strike : EPhase::Recover;
}
bool IsGuarded(const FFighter& F) { return F.State == EState::Counter && F.Spell && F.T < F.Spell->Active; }
const FMoveDef& MoveOf(const FFighterDef& D, EMove M, int Combo)
{
	switch (M) { case EMove::Heavy: return D.Heavy; case EMove::S1: return D.S1; case EMove::S2: return D.S2; case EMove::Special: return D.Special; default: return D.Light[Combo % D.Light.size()]; }
}
FWorldState MakeWorld(int A, int B, std::function<double()> InRandom)
{
	FWorldState W; W.Rnd = std::move(InRandom); const int Ids[2] = { A, B };
	for (int I = 0; I < 2; I++) { FFighter& F = W.F[I]; F.Def = &Roster()[Ids[I]]; F.Hp = F.Def->Hp; F.X = I ? 2.6 : -2.6; F.Face = I ? -HalfPi : HalfPi; }
	return W;
}
void Step(FWorldState& W, const FInput (&In)[2], double Dt)
{
	if (W.Freeze > 0)
	{
		W.Freeze -= Dt;
		for (int I = 0; I < 2; I++) if (In[I].Press != EMove::None) { W.F[I].Buffer = In[I].Press; W.F[I].BufferT = .25; }
		return;
	}
	if (!W.bOver) W.Time = std::max(0.0, W.Time - Dt);
	for (int I = 0; I < 2; I++) Act(W, I, In[I], Dt);
	if (!W.Shots.empty() || !W.Rings.empty() || !W.Traps.empty()) Fly(W, Dt);
	if (W.Charge.bActive) Drive(W, Dt);
	FFighter& P = W.F[0]; FFighter& Q = W.F[1];
	const double Sx = Q.X - P.X, Sz = Q.Z - P.Z, Min = P.Def->Radius + Q.Def->Radius; double Sd = std::hypot(Sx, Sz); if (Sd == 0) Sd = 1e-4;
	if (Sd < Min && P.State != EState::Dodge && Q.State != EState::Dodge) { const double C = (Min - Sd) / 2 / Sd; P.X -= Sx * C; P.Z -= Sz * C; Q.X += Sx * C; Q.Z += Sz * C; }
	for (FFighter& F : W.F) { const double R = std::hypot(F.X, F.Z); if (R > Limit) { F.X *= Limit / R; F.Z *= Limit / R; } }
	if (W.bOver) return;
	if (P.Hp <= 0) Finish(W, 1, false);
	else if (Q.Hp <= 0) Finish(W, 0, false);
	else if (W.Time <= 0) { const double R = P.Hp / P.Def->Hp - Q.Hp / Q.Def->Hp; Finish(W, R == 0 ? -1 : R > 0 ? 0 : 1, true); }
}

const FLevel& Level(int Index)
{
	static const FLevel Levels[3] = { { "Çırak", .34, .28, .05, .1, .62, .45, .35, 0 }, { "Kalfa", .24, .52, .15, .2, .38, .65, .7, .035 }, { "Usta", .16, .7, .32, .3, .22, .82, 1, .05 } };
	return Levels[std::clamp(Index, 0, 2)];
}

namespace
{
// Rakip huyu: yalnız yapay zekâda durur, dövüş kuralları herkese aynıdır. Çarpanlar seviyenin üstüne biner.
struct FNature
{
	const char* Id;
	double Aggro, Defend, Dodge, Parry;           // saldırma, savunma, kaçınma, savuşturma isteği
	double Pace, Walk;                            // karar arası, yürüme hızı
	double Hover, Gap;                            // mesafede bekleme olasılığı, koruduğu mesafe
	double Leave, Heavy, Punish;                  // vurup çekilme, ağır vuruş, açığı kollama olasılığı
	double S1, S2;                                // beceri isteği
};
const FNature& NatureOf(const FFighterDef& D)
{
	static const FNature All[] = {
		{ "Keloglan", .8, 1.05, 1.8, 1.3, 1.0, 1.0, .55, 3.6, .62, .15, .4, 2.6, .8 }, // vur-kaç: girer, vurur, geri yuvarlanır, uzaktan taş atar
		{ "Hoca", 1.1, 1.05, .6, .75, 1.05, .9, .28, 2.9, .15, .2, .7, .9, 1.6 }, // bekler, kazanla karşılar, yaklaşana düdük çalar
		{ "Battal", 1.05, .95, .3, .8, 1.05, .77, .1, 2.8, 0, .3, .6, 1.1, .9 }, // ağır ağır yürür, kalkanla karşılar, bloğu ağırla kırar
		{ "Attila", .75, .95, .7, .8, .85, 1.0, 0, 2.6, 0, .33, .5, 2.6, 1.0 }, // hiç geri durmaz, kaçanı kırbaçla çeker
		{ "Yeniceri", 1, .9, 1.0, 1.55, 1.0, .95, .5, 4.4, .35, .25, 1.0, 2.8, .7 }, // uzaktan tüfek, açık yakalayınca tokat
	};
	for (const FNature& N : All) if (std::string(N.Id) == D.Id) return N;
	return All[4];
}
}
FBrain::FBrain(int LevelIndex, std::function<double()> InRandom) : L(Level(LevelIndex)), Rnd(std::move(InRandom)) {}

FInput FBrain::Think(const FWorldState& W, int I, double Dt)
{
	const FFighter& F = W.F[I]; const FFighter& O = W.F[1 - I]; const double Dist = std::hypot(O.X - F.X, O.Z - F.Z); const FNature& N = NatureOf(*F.Def);
	FInput Out; Out.Mx = Mx; Out.My = My; Wait -= Dt; BlockT -= Dt; ActT -= Dt; Back -= Dt;
	std::string Threat;
	if (IsAttack(O) && Phase(O) == EPhase::Windup) Threat = std::to_string(static_cast<int>(O.State)) + ":" + std::to_string(O.Combo);
	else if (O.State == EState::Call) Threat = "call";
	else if (std::any_of(W.Shots.begin(), W.Shots.end(), [&](const FShot& S) { return S.Owner != I && !S.bFall && std::hypot(S.X - F.X, S.Z - F.Z) < 3; })) Threat = "shot";
	else if (W.Charge.bActive && W.Charge.Owner != I) Threat = "bus";
	else if (std::any_of(W.Shots.begin(), W.Shots.end(), [&](const FShot& S) { return S.Owner != I && S.bFall && S.bSet && S.T < .1 && std::hypot(S.X - F.X, S.Z - F.Z) < S.Def->Radius; })) Threat = "drop";
	else for (const FRing& R : W.Rings)
	{
		const double Edge = std::hypot(R.X - F.X, R.Z - F.Z) - F.Def->Radius - R.R;
		if (R.Owner != I && R.bOn && !R.bDone && Edge > 0 && Edge < 1.4) { Threat = "ring" + std::to_string(R.Id); break; }
	}
	if (Threat.empty() && IsGuarded(O) && O.T > L.React * .5) Threat = "guard";
	const bool bBig = Threat == "call" || Threat == "bus", bArea = Threat == "drop" || Threat.rfind("ring", 0) == 0;
	if (!Threat.empty() && Threat != Seen && Dist < (bBig || bArea ? 99 : 3.6))
	{
		if (IsAttack(O) && O.Combo == 0 && Phase(O) == EPhase::Windup) { Same = O.State == Habit ? std::min(Same + 1, 6) : std::max(0, Same - 3); Habit = O.State; } // hep aynı vuruşla gelen ezberlenir
		const double R = Rnd(), Defend = std::min(.95, L.Defend * N.Defend + L.Learn * Same);
		if (Threat == "guard") bWary = R < L.Defend + .2;
		else if (bBig) { if (R < Defend) { Act = EMove::Dodge; bActBlock = false; ActT = Threat == "bus" ? .05 : .5; Mx = Rnd() < .5 ? 1 : -1; My = 0; } }
		else if (Threat == "shot" || bArea) { if (R < Defend) { bActBlock = R >= Defend * .5; Act = bActBlock ? EMove::None : EMove::Dodge; ActT = .04; Mx = Rnd() < .5 ? 1 : -1; } }
		else if (R < Defend && F.Def->S1.Kind == EKind::Counter && F.Energy >= F.Def->S1.Cost && Rnd() < L.Special * .6 * N.S1) { Act = EMove::S1; bActBlock = false; ActT = L.React * .5; }
		else if (R < Defend)
		{
			const bool bHeavy = O.State != EState::Light, bDodge = Rnd() < (bHeavy ? .5 + N.Dodge * .5 : L.Dodge * N.Dodge);
			Act = bDodge ? EMove::Dodge : EMove::None; bActBlock = !bDodge; ActT = L.React * (bHeavy ? 1.3 : .7);
			if (Rnd() < L.Parry * N.Parry + L.Learn * Same * .5) { Act = EMove::None; bActBlock = true; ActT = std::max(.02, O.Move->Windup - O.T - .08); }
		}
	}
	Seen = Threat;
	if ((bActBlock || Act != EMove::None) && ActT <= 0)
	{
		if (Act == EMove::S1) { Act = EMove::None; Out.Press = EMove::S1; return Out; }
		const bool bDodge = !bActBlock; bActBlock = false; Act = EMove::None;
		if (bDodge) { Out.Press = EMove::Dodge; if (Mx == 0) Mx = Rnd() < .5 ? 1 : -1; Out.Mx = Mx; }
		else BlockT = .3 + Rnd() * .25;
		Wait = std::max(Wait, .15);
		if (bDodge) return Out;
	}
	if (BlockT > 0) { Out.bBlock = true; return Out; }
	const bool bShut = IsGuarded(O) && bWary;
	if (Combo > 0 && F.State == EState::Light && Phase(F) == EPhase::Recover && F.bHit) { if (bShut) Combo = 0; else { Combo--; Out.Press = EMove::Light; return Out; } }
	if (bLeave && F.State == EState::Idle) // vurdu, çekiliyor: bazen geriye yuvarlanır
	{
		bLeave = false; Combo = 0; Back = .4 + Rnd() * .3;
		if (Dist < 2.4 && Rnd() < N.Leave) { Out.Press = EMove::Dodge; Out.Mx = 0; Out.My = -1; return Out; }
	}
	if (Back > 0) { Out.Mx = 0; Out.My = -1; return Out; }
	const bool bOpen = O.State == EState::Stun || (IsAttack(O) && Phase(O) == EPhase::Recover) || (O.State == EState::Counter && !IsGuarded(O));
	if (bOpen && !bWasOpen && Dist < 3 && Rnd() < N.Punish * L.Special) Wait = std::min(Wait, L.React);
	bWasOpen = bOpen;
	if (bShut && Dist < 2.4 && F.State == EState::Idle && O.T + F.Def->Heavy.Windup > O.Spell->Active + .03) // ağırı siperin inişine denk getirir
	{
		bWary = false; if (Rnd() < N.Punish * L.Special) { Out.Press = EMove::Heavy; Out.Mx = 0; Out.My = .4; return Out; }
	}
	if (Wait > 0) return Out;
	Wait = L.Think * N.Pace * (.6 + Rnd() * .8);
	if (bShut && Dist < 3) { Mx = Rnd() < .5 ? 1 : -1; My = Dist < 2.3 ? -.7 : 0; Out.Mx = Mx; Out.My = My; return Out; } // siper kapalıyken vurmaz, inmesini bekler
	const FMoveDef& U = F.Def->Special;
	if (F.Energy >= 100 && Rnd() < L.Special && Dist < (U.Kind == EKind::Melee ? U.Range + U.Lunge * U.Active * .7 : 5) && O.State != EState::Dodge && (bOpen || Rnd() > N.Punish * .6)) { Out.Press = EMove::Special; return Out; }
	for (const EMove K : { EMove::S1, EMove::S2 })
	{
		const FMoveDef& Q = MoveOf(*F.Def, K);
		if (F.Energy < Q.Cost || Rnd() > L.Special * .3 * (K == EMove::S1 ? N.S1 : N.S2)) continue;
		bool bFits = false;
		if (Q.Kind == EKind::Shot) bFits = Dist > 2.2;
		else if (Q.Kind == EKind::Melee) bFits = Dist < Q.Range + Q.Lunge * Q.Active * .7;
		else if (Q.Kind == EKind::Ring) bFits = Dist < Q.MaxRadius * .75;
		else if (Q.Kind == EKind::Trap) bFits = Dist > 1.8 && std::none_of(W.Traps.begin(), W.Traps.end(), [I](const FTrap& T) { return T.Owner == I; });
		if (bFits) { Out.Press = K; return Out; }
	}
	if (Dist < 2.3)
	{
		if (bOpen || Rnd() < L.Aggro * N.Aggro)
		{
			if (Rnd() < (O.State == EState::Stun || O.State == EState::Block ? .75 : N.Heavy)) Out.Press = EMove::Heavy;
			else { Out.Press = EMove::Light; Combo = Rnd() < L.Aggro ? static_cast<int>(F.Def->Light.size()) - 1 : 1; }
			bLeave = Rnd() < N.Leave; Mx = 0; My = .4;
		}
		else { Mx = Rnd() < .5 ? 1 : -1; My = Rnd() < .5 ? -.7 : 0; }
	}
	else if (Dist < N.Gap + .8 && Rnd() < N.Hover) { Mx = Rnd() < .5 ? .8 : -.8; My = Dist < N.Gap ? -.4 : 0; } // mesafesini korur, çevresinde dolanır
	else
	{
		My = Rnd() < .85 ? N.Walk : 0; Mx = 0; if (Rnd() < .4) Mx = Rnd() < .5 ? .8 : -.8;
		if (Dist < 3.4) Wait *= .5;
	}
	Out.Mx = Mx; Out.My = My; return Out;
}
}
