#include "ArenaMeter.h"
#include "ArenaGameMode.h"
#include "ArenaOptions.h"
#include "Components/LightComponent.h"
#include "DynamicRHI.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "RenderTimer.h"
#include "UObject/UObjectIterator.h"

namespace
{
FString Given(const TCHAR* Key)
{
	FString Value;
	FParse::Value(FCommandLine::Get(), Key, Value, false);
	return Value;
}
constexpr double Warm = 14.0;   // dokular ve gölgelendiriciler otursun
constexpr double Settle = 0.7, Hold = 1.6; // ayar değişince bekleme, sonra ölçme
constexpr int32 Rounds = 2;     // her ayar iki kez: ısınma sonucu bozmasın
}

bool UArenaMeter::ShouldCreateSubsystem(UObject* Outer) const
{
	const UWorld* World = Cast<UWorld>(Outer);
	return Super::ShouldCreateSubsystem(Outer) && World && World->IsGameWorld() && !Given(TEXT("-TAOlcum=")).IsEmpty();
}

void UArenaMeter::Note(const FString& Name, float Frame)
{
	FArenaSample& One = Scenes.FindOrAdd(Name);
	One.Frame.Add(Frame);
	One.Game += FPlatformTime::ToMilliseconds(GGameThreadTime);
	One.Draw += FPlatformTime::ToMilliseconds(GRenderThreadTime);
	One.Rhi += FPlatformTime::ToMilliseconds(GRHIThreadTime);
	One.Gpu += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
}

void UArenaMeter::Set(FArenaTrial& One, bool bOn)
{
	if (bOn) { One.Before.Reset(); }
	for (const TPair<FString, FString>& Pair : bOn ? One.Values : One.Before)
	{
		if (Pair.Key.StartsWith(TEXT("*")) || Pair.Key.StartsWith(TEXT("+"))) // *Ad: o ışığın gölgesi, +Ad: ışığın kendisi (0 ya da 1)
		{
			const bool bShadow = Pair.Key[0] == TEXT('*');
			for (TObjectIterator<ULightComponent> It; It; ++It)
			{
				if (It->GetWorld() != GetWorld() || !It->GetPathName().Contains(Pair.Key.Mid(1))) { continue; }
				if (bOn) { One.Before.Emplace(Pair.Key, (bShadow ? !!It->CastShadows : It->IsVisible()) ? TEXT("1") : TEXT("0")); }
				if (bShadow) { It->SetCastShadows(Pair.Value != TEXT("0")); } else { It->SetVisibility(Pair.Value != TEXT("0")); }
			}
			continue;
		}
		if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(*Pair.Key))
		{
			if (bOn) { One.Before.Emplace(Pair.Key, Variable->GetString()); }
			Variable->Set(*Pair.Value, ECVF_SetByConsole);
		}
		else { One.Name += TEXT(" (") + Pair.Key + TEXT(" yok)"); }
	}
}

// Donmuş sahnede ayarları sırayla açar; bitince true döner.
bool UArenaMeter::Try(double Now, float Frame)
{
	if (Trial < 0)
	{
		UGameplayStatics::SetGlobalTimeDilation(this, 0.0001f);
		Trial = 0; TrialAt = Now; Set(Trials[0], true);
		return false;
	}
	if (Now - TrialAt > Settle) { Note(Trials[Trial].Name, Frame); }
	if (Now - TrialAt < Settle + Hold) { return false; }
	Set(Trials[Trial], false);
	if (++Trial >= Trials.Num()) { Trial = 0; ++Round; }
	TrialAt = Now;
	if (Round >= Rounds) { return true; }
	Set(Trials[Trial], true);
	return false;
}

void UArenaMeter::Tick(float DeltaTime)
{
	AArenaGameMode* Mode = GetWorld()->GetAuthGameMode<AArenaGameMode>();
	const double Now = FPlatformTime::Seconds();
	if (!Mode) { return; }
	if (Begin == 0)
	{
		Begin = Last = Now;
		TArray<FString> Parts;
		Given(TEXT("-TADene=")).ParseIntoArray(Parts, TEXT(";"));
		for (const FString& Part : Parts)
		{
			FArenaTrial& One = Trials.AddDefaulted_GetRef();
			FString Rest;
			if (!Part.Split(TEXT(":"), &One.Name, &Rest)) { One.Name = Part; }
			TArray<FString> Pairs;
			Rest.ParseIntoArray(Pairs, TEXT(","));
			for (const FString& Pair : Pairs) { FString Key, Value; if (Pair.TrimStartAndEnd().Split(TEXT(" "), &Key, &Value)) { One.Values.Emplace(Key, Value); } }
		}
		return;
	}
	const float Frame = static_cast<float>(Now - Last);
	Last = Now;
	const double Age = Now - Begin;
	const bool bIntro = Given(TEXT("-TASahne=")) == TEXT("giris");
	if (Mode->Stage == EArenaStage::Menu)
	{
		if (const FString Hero = Given(TEXT("-TAKahraman=")); Age > 2.0 && !bChosen && !Hero.IsEmpty()) { bChosen = true; Mode->Try({ TEXT("kahraman"), Hero }); }
		if (Age > Warm - 5.0 && Age <= Warm && Trials.IsEmpty()) { Note(TEXT("menu"), Frame); }
		if (Age > Warm && !bStarted) { bStarted = true; Mode->Try({ TEXT("basla") }); }
		return;
	}
	if (Mode->Stage == EArenaStage::Intro)
	{
		if (Mode->Introducing < 0) { return; }
		if (Mode->Introducing == 1 && SceneAt == 0) { SceneAt = Now; }
		if (Trials.IsEmpty()) { Note(Mode->Introducing == 0 ? TEXT("giris 1") : TEXT("giris 2"), Frame); }
		else if (bIntro && SceneAt > 0 && Now - SceneAt > 2.2 && Try(Now, Frame)) { Finish(); }
		return;
	}
	if (FightAt == 0) { FightAt = Now; }
	if (!Trials.IsEmpty()) { if (Now - FightAt > 2.0 && Try(Now, Frame)) { Finish(); } return; }
	if (Mode->Stage == EArenaStage::Fight && Now - FightAt > 1.0) { Note(TEXT("dovus"), Frame); }
	if (Now - FightAt >= 14.0 || Age >= 60.0) { Finish(); }
}

void UArenaMeter::Finish()
{
	FString Text = FString::Printf(TEXT("kalite %s\n"), ArenaOptions::QualityName(ArenaOptions::Quality()));
	for (TPair<FString, FArenaSample>& Pair : Scenes)
	{
		FArenaSample& One = Pair.Value;
		TArray<float>& Times = One.Frame;
		Times.Sort();
		double Sum = 0;
		for (const float Time : Times) { Sum += Time; }
		const int32 Count = Times.Num();
		const float Slow = Times[FMath::Clamp(FMath::FloorToInt32(Count * 0.99f), 0, Count - 1)];
		Text += FString::Printf(TEXT("%-26s %4.0f kare/sn, en yavas %%1 %3.0f | oyun %.1f, cizim %.1f, komut %.1f, kart %.1f ms (%d kare)\n"),
			*Pair.Key, Count / Sum, 1.f / Slow, One.Game / Count, One.Draw / Count, One.Rhi / Count, One.Gpu / Count, Count);
	}
	FFileHelper::SaveStringToFile(Text, *Given(TEXT("-TAOlcum=")), FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	FPlatformMisc::RequestExit(false);
}