#pragma once
#include "CoreMinimal.h"
namespace ArenaPads
{
	/** Tuşlar: XInput'un kendi bitleri. */
	enum EButton : uint16 { Up = 0x0001, Down = 0x0002, Left = 0x0004, Right = 0x0008, Start = 0x0010, Back = 0x0020, LeftThumb = 0x0040, RightThumb = 0x0080, LB = 0x0100, RB = 0x0200, A = 0x1000, B = 0x2000, X = 0x4000, Y = 0x8000 };
	struct FPad { bool bOn = false; double X = 0, Y = 0; /* sol çubuk, ölü bölge düşülmüş, -1..1; Y yukarı + */ float LeftTrigger = 0.f, RightTrigger = 0.f; uint16 Held = 0, Hit = 0; /* basılı ve bu karede basılan */ };
	void Poll(float DeltaSeconds);            // her karede bir kez; Hit yalnız o karede doludur
	const FPad& Get(int32 Index);             // Index: 0-3, bağlı olmayanda boş durum
	int32 Count();                            // bağlı kol sayısı
	int32 Nth(int32 Order);                   // bağlı kolların Order'ıncısının numarası, yoksa INDEX_NONE
	void Rumble(int32 Index, float Low, float High, float Seconds); // titreşim; süre bitince Poll keser
	void Rest();                              // bütün titreşimi kes (duraklatma, menü, çıkış)
	void Fake(int32 Index, bool bOn, uint16 Held, double Across, double Deep, float Trigger); // deneme: gerçek kol yerine; bOn=false sahteyi kaldırır
}
