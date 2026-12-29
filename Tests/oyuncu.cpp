// Basit insan taklitleri (yalnız hafif, durmadan blok...) yapay zekâyı ne kadar yeniyor, karakterler dengeli mi? Tests\oyuncu.bat ile çalışır.
// denge <seviye 0-2> <tur>: karakterler arası tablo. bot <seviye> <tur>: basit oyuncular.
#include "../Source/TurkArena/Combat/ArenaCombat.h"
#include <cstdio>
#include <random>
#include <string>
#include <functional>
using namespace Arena;

static const char* Ad[5] = { "Keloglan", "Hoca", "Battal", "Attila", "Yeniceri" };
static const double Dt = 1.0 / 60;

// Basit insan taklidi: her turun basinda sifirlanir
struct FBot { int Kind; double T = 0, Next = 0, Hold = 0, Seen = 0; bool bHeavy = false; };
static std::mt19937 HG(99); static double HR(double A, double B) { return std::uniform_real_distribution<double>(A, B)(HG); }
static FInput Play(FBot& B, const FWorldState& W, int I)
{
	FInput N; const FFighter& F = W.F[I]; const FFighter& O = W.F[1 - I]; const double D = std::hypot(O.X - F.X, O.Z - F.Z); B.T += Dt;
	const bool bTick = std::fmod(B.T, .12) < Dt;
	N.My = D > 1.6 ? 1 : 0;
	if (B.Kind == 0) { if (D < 2.3 && bTick) N.Press = EMove::Light; }                              // yalniz hafif
	else if (B.Kind == 1) { if (D < 2.6 && bTick) N.Press = EMove::Heavy; }                         // yalniz agir
	else if (B.Kind == 2)                                                                             // surekli kacin, rakip toparlanirken vur
	{
		const bool bOpen = O.State == EState::Stun || (IsAttack(O) && Phase(O) == EPhase::Recover);
		if (bOpen && D < 2.6) { N.My = .4; if (bTick) N.Press = EMove::Light; }
		else if (F.State == EState::Idle) { N.Press = EMove::Dodge; N.Mx = 1; N.My = 0; }
	}
	else if (B.Kind == 3) // insan gibi: blok tusuna 0.35-0.75 sn arayla basar, 0.2-0.4 sn tutar; sersemi 0.25-0.40 sn sonra gorur, bir agir vurur
	{
		if (O.State == EState::Stun) { if (B.Seen <= 0) B.Seen = B.T + HR(.25, .40); if (B.T >= B.Seen && !B.bHeavy) { N.Press = EMove::Heavy; B.bHeavy = true; } N.My = D > 1.6 ? 1 : 0; return N; }
		B.Seen = 0; B.bHeavy = false;
		if (B.T >= B.Next) { B.Hold = B.T + HR(.2, .4); B.Next = B.T + HR(.35, .75); if (B.Next < B.Hold + .06) B.Next = B.Hold + .06; }
		N.bBlock = D < 3 && B.T < B.Hold; N.My = D > 2 ? 1 : 0;
	}
	else if (B.Kind == 4) { if (F.Energy >= F.Def->S1.Cost && std::fmod(B.T, .9) < Dt) N.Press = EMove::S1; else if (D < 2.3 && bTick) N.Press = EMove::Light; } // S1 + hafif
	else if (B.Kind == 6) // zamaninda savusturur: vurusun inisinden 0.02-0.16 sn once basar, 0.25 sn tutar, sersemi agirla vurur; bosta hafif vurur
	{
		if (O.State == EState::Stun) { if (B.Seen <= 0) B.Seen = B.T + HR(.25, .40); if (B.T >= B.Seen && !B.bHeavy) { N.Press = EMove::Heavy; B.bHeavy = true; } return N; } B.Seen = 0; B.bHeavy = false;
		if (IsAttack(O) && Phase(O) == EPhase::Windup && D < 3) { if (B.Next <= B.T) { B.Next = B.T + O.Move->Windup - O.T + .3; B.Hold = B.T + std::max(.0, O.Move->Windup - O.T - HR(.02, .16)); } }
		N.bBlock = B.T >= B.Hold && B.T < B.Hold + .25; if (!N.bBlock && B.T > B.Next && D < 2.3 && std::fmod(B.T, .5) < Dt) N.Press = EMove::Light;
	}
	else if (B.Kind == 5) { const bool bOpen = O.State == EState::Stun || (IsAttack(O) && Phase(O) == EPhase::Recover); N.bBlock = !bOpen && D < 3.2; if (bOpen && D < 2.6 && bTick) N.Press = EMove::Light; } // hep blokta, acik gorunce vurur
	return N;
}

int main(int Argc, char** Argv)
{
	const std::string Job = Argc > 1 ? Argv[1] : "denge"; const int Lv = Argc > 2 ? std::atoi(Argv[2]) : 1; const int Games = Argc > 3 ? std::atoi(Argv[3]) : 400;
	std::mt19937 G(7 + Lv); std::uniform_real_distribution<double> U(0, 1); auto Rnd = [&] { return U(G); };
	if (Job == "denge")
	{
		std::printf("Seviye %s, tur kazanma yuzdesi (satir: birinci dovuscu)\n%-9s", Lv == 0 ? "Cirak" : Lv == 1 ? "Kalfa" : "Usta", ""); for (auto N : Ad) std::printf("%9s", N); std::printf("%9s  sure  sure dolan\n", "ORT");
		for (int A = 0; A < 5; A++)
		{
			std::printf("%-9s", Ad[A]); double Sum = 0, Time = 0; int Cnt = 0, Up = 0, Tot = 0;
			for (int B = 0; B < 5; B++)
			{
				int Win = 0, Dec = 0;
				for (int K = 0; K < Games; K++)
				{
					const int S = K % 2; FWorldState W = MakeWorld(S ? B : A, S ? A : B, Rnd); FBrain P(Lv, Rnd), Q(Lv, Rnd);
					while (!W.bOver) { const FInput In[2] = { P.Think(W, 0, Dt), Q.Think(W, 1, Dt) }; W.Events.clear(); Step(W, In, Dt); }
					if (W.Winner >= 0) { Dec++; Win += W.Winner == S; } Up += W.bTimeUp; Tot++; Time += RoundTime - W.Time;
				}
				const double R = 100.0 * Win / std::max(1, Dec); std::printf("%8.0f%%", R); if (A != B) { Sum += R; Cnt++; }
			}
			std::printf("%8.0f%%  %4.0f  %4.0f%%\n", Sum / Cnt, Time / Tot, 100.0 * Up / Tot);
		}
	}
	else
	{
		const char* Bot[7] = { "yalniz hafif", "yalniz agir", "kacin+vur", "blok+agir", "beceri1+hafif", "hep blok", "tam zamaninda" };
		std::printf("Tek dusunceli oyuncu, rakip %s: tur kazanma yuzdesi (rakip 5 karakterin ortalamasi)\n%-14s", Lv == 0 ? "Cirak" : Lv == 1 ? "Kalfa" : "Usta", ""); for (auto N : Ad) std::printf("%9s", N); std::printf("\n");
		for (int M = 0; M < 7; M++)
		{
			std::printf("%-14s", Bot[M]);
			for (int A = 0; A < 5; A++)
			{
				int Win = 0, Tot = 0;
				for (int B = 0; B < 5; B++) for (int K = 0; K < Games / 5; K++)
				{
					FWorldState W = MakeWorld(A, B, Rnd); FBot P{ M }; FBrain Q(Lv, Rnd);
					while (!W.bOver) { const FInput In[2] = { Play(P, W, 0), Q.Think(W, 1, Dt) }; W.Events.clear(); Step(W, In, Dt); }
					Win += W.Winner == 0; Tot++;
				}
				std::printf("%8.0f%%", 100.0 * Win / Tot);
			}
			std::printf("\n");
		}
	}
}
