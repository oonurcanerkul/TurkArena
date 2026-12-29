// Her eşleşmede yapay zekâ maçları oynatır, kazanma oranlarını yazar.
#include "../Source/TurkArena/Combat/ArenaCombat.h"
#include <cstdio>
int main()
{
	long long Seed = 11; auto Rnd = [&Seed] { Seed = Seed * 16807 % 2147483647; return static_cast<double>(Seed) / 2147483647.0; };
	const int N = static_cast<int>(Arena::Roster().size()), Games = 600; double Time = 0; bool bOk = true;
	for (int A = 0; A < N; A++)
	{
		double Sum = 0; std::printf("%-10s", Arena::Roster()[A].Id);
		for (int B = 0; B < N; B++)
		{
			if (A == B) { std::printf("   - "); continue; }
			int Won = 0;
			for (int G = 0; G < Games; G++)
			{
				Arena::FWorldState W = Arena::MakeWorld(A, B, Rnd); Arena::FBrain P(1, Rnd), Q(1, Rnd);
				while (!W.bOver) { const Arena::FInput In[2] = { P.Think(W, 0, 1.0 / 60), Q.Think(W, 1, 1.0 / 60) }; Arena::Step(W, In, 1.0 / 60); W.Events.clear(); }
				Won += W.Winner == 0; Time += Arena::RoundTime - W.Time;
			}
			const double R = static_cast<double>(Won) / Games; Sum += R; bOk = bOk && R > .3 && R < .7; std::printf(" %.2f", R);
		}
		std::printf("  ort %.2f\n", Sum / (N - 1));
	}
	std::printf("ortalama sure %.0f sn, %s\n", Time / (Games * N * (N - 1)), bOk ? "denge tamam" : "DENGE BOZUK"); return !bOk;
}
