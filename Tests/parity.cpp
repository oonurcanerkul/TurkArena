// Yapay zekâ maçlarını koşturur, her 30 adımda durumu yazar. Çıktı tarayıcı sürümüyle karşılaştırılır.
#include "../Source/TurkArena/Combat/ArenaCombat.h"
#include <cmath>
#include <cstdio>
int main()
{
	long long Seed = 7; auto Rnd = [&Seed] { Seed = Seed * 16807 % 2147483647; return static_cast<double>(Seed) / 2147483647.0; };
	for (int G = 0; G < 600; G++)
	{
		const int A = G % 5, B = (A + 1 + (G / 5) % 4) % 5, Lv = (G / 20) % 3; Arena::FWorldState W = Arena::MakeWorld(A, B, Rnd); Arena::FBrain P(Lv, Rnd), Q((G / 60) % 3, Rnd); int N = 0;
		while (!W.bOver && N++ < 9000)
		{
			Arena::FInput In[2]; In[0] = P.Think(W, 0, 1.0 / 60); In[1] = Q.Think(W, 1, 1.0 / 60); if (G >= 480) { In[0].Turn = 3.0 * std::sin(N / 50.0); } Arena::Step(W, In, 1.0 / 60); W.Events.clear();
			if (N % 30 == 0 || W.bOver) std::printf("%d %d %.5f %.5f %.5f %.5f %.5f %.5f %d\n", G, N, W.F[0].X, W.F[0].Z, W.F[0].Hp, W.F[1].X, W.F[1].Hp, W.F[1].Energy, W.bOver ? W.Winner : 9);
		}
	}
}
