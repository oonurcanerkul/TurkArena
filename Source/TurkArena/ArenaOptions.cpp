#include "ArenaOptions.h"
#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "HAL/IConsoleManager.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"
#include "Scalability.h"

namespace
{
const TCHAR* const Section = TEXT("TurkArena.Ayarlar");
int32 GQuality = 1, GVolume = 8, GMusic = 8, GMouse = 5, GBlood = 2;
bool bRate = false, bSide = false;

void Keep(const TCHAR* Key, int32 Value)
{
	GConfig->SetInt(Section, Key, Value, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
}

// Dengeli: kenar geçmişi ve dolaylı ışık bir basamak iner. 2560x1600'de ekran kartının işi 16,4 ms'den 11,4 ms'ye düşer, gölge ve malzeme aynı kalır.
void ApplyQuality()
{
	Scalability::FQualityLevels Levels;
	Levels.SetFromSingleQualityLevel(3);
	if (GQuality < 2) { Levels.SetAntiAliasingQuality(2); Levels.SetGlobalIlluminationQuality(2); Levels.SetReflectionQuality(2); }
	if (GQuality < 1) { Levels.SetShadowQuality(2); Levels.SetPostProcessQuality(2); Levels.SetEffectsQuality(2); }
	Levels.ResolutionQuality = GQuality < 1 ? 50.f : 0.f; // 0: Unreal ekrana göre seçer
	Scalability::SetQualityLevels(Levels);
	const auto Tune = [](const TCHAR* Name, float Value) { if (IConsoleVariable* Found = IConsoleManager::Get().FindConsoleVariable(Name)) { Found->Set(Value, ECVF_SetByGameSetting); } };
	// Uyarlanır çözünürlük: kart 15 ms'yi aşınca iç çözünürlük kısa süre iner, 60 kare korunur. Eşekli giriş 59'dan 73 kareye çıktı. Ultra'da kapalı.
	Tune(TEXT("r.DynamicRes.OperationMode"), GQuality < 2 ? 2.f : 0.f);
	Tune(TEXT("r.DynamicRes.FrameTimeBudget"), 15.f);
	Tune(TEXT("r.DynamicRes.MinScreenPercentage"), GQuality < 1 ? 42.f : 46.f);
	Tune(TEXT("r.DynamicRes.MaxScreenPercentage"), GQuality < 1 ? 50.f : 59.f);
	Tune(TEXT("r.VolumetricFog.GridPixelSize"), GQuality < 2 ? 16.f : 8.f); // ışık huzmelerinin ızgarası: 0,7 ms
	Tune(TEXT("r.VolumetricFog.GridSizeZ"), GQuality < 2 ? 64.f : 128.f);
	Tune(TEXT("r.HairStrands.Voxelization.Virtual.VoxelWorldSize"), GQuality < 2 ? 1.f : 0.6f); // tüylerin gölge hacmi (cm); Unreal'ın kendi değeri 0,3: eşekli girişte 1,5 ms fark
}
}

namespace ArenaOptions
{
void Load()
{
	GConfig->GetInt(Section, TEXT("Kalite"), GQuality, GGameUserSettingsIni);
	GConfig->GetInt(Section, TEXT("Ses"), GVolume, GGameUserSettingsIni);
	GConfig->GetInt(Section, TEXT("Muzik"), GMusic, GGameUserSettingsIni);
	GConfig->GetInt(Section, TEXT("Fare"), GMouse, GGameUserSettingsIni);
	GConfig->GetInt(Section, TEXT("Kan"), GBlood, GGameUserSettingsIni);
	int32 Side = 0;
	GConfig->GetInt(Section, TEXT("Kamera"), Side, GGameUserSettingsIni);
	bSide = Side != 0;
	int32 Rate = 0;
	GConfig->GetInt(Section, TEXT("Sayac"), Rate, GGameUserSettingsIni);
	bRate = Rate != 0;
	FParse::Value(FCommandLine::Get(), TEXT("-TAKalite="), GQuality); // denemeler için
	GQuality = FMath::Clamp(GQuality, 0, 2);
	GVolume = FMath::Clamp(GVolume, 0, 10);
	GMusic = FMath::Clamp(GMusic, 0, 10);
	GMouse = FMath::Clamp(GMouse, 0, 10);
	GBlood = FMath::Clamp(GBlood, 0, 3);
	if (!GIsEditor) { ApplyQuality(); } // editörün kendi görüntü ayarı değişmesin
	FApp::SetVolumeMultiplier(GVolume / 10.f);
}

int32 Quality() { return GQuality; }
void SetQuality(int32 Level)
{
	GQuality = FMath::Clamp(Level, 0, 2);
	ApplyQuality();
	Keep(TEXT("Kalite"), GQuality);
}
const TCHAR* QualityName(int32 Level)
{
	return Level <= 0 ? TEXT("Hızlı") : Level == 1 ? TEXT("Dengeli") : TEXT("Ultra");
}

bool Fullscreen() { return GEngine && GEngine->GetGameUserSettings() && GEngine->GetGameUserSettings()->GetFullscreenMode() != EWindowMode::Windowed; }
void SetFullscreen(bool bOn)
{
	UGameUserSettings* Settings = GEngine ? GEngine->GetGameUserSettings() : nullptr;
	if (!Settings || GIsEditor) { return; }
	Settings->SetFullscreenMode(bOn ? EWindowMode::WindowedFullscreen : EWindowMode::Windowed);
	Settings->SetScreenResolution(bOn ? Settings->GetDesktopResolution() : FIntPoint(1600, 900));
	Settings->ApplyResolutionSettings(false);
	Settings->SaveSettings();
}

int32 Volume() { return GVolume; }
void SetVolume(int32 Level)
{
	GVolume = FMath::Clamp(Level, 0, 10);
	FApp::SetVolumeMultiplier(GVolume / 10.f);
	Keep(TEXT("Ses"), GVolume);
}

int32 Music() { return GMusic; }
void SetMusic(int32 Level)
{
	GMusic = FMath::Clamp(Level, 0, 10);
	Keep(TEXT("Muzik"), GMusic);
}

int32 Blood() { return GBlood; }
void SetBlood(int32 Level)
{
	GBlood = FMath::Clamp(Level, 0, 3);
	Keep(TEXT("Kan"), GBlood);
}
float BloodShare()
{
	const float Shares[] = { 0.f, 0.45f, 1.f, 1.9f };
	return Shares[GBlood];
}

bool SideCamera() { return bSide; }
void SetSideCamera(bool bOn)
{
	bSide = bOn;
	Keep(TEXT("Kamera"), bSide ? 1 : 0);
}

bool ShowRate() { return bRate; }
void SetShowRate(bool bOn)
{
	bRate = bOn;
	Keep(TEXT("Sayac"), bRate ? 1 : 0);
}

int32 MouseSpeed() { return GMouse; }
void SetMouseSpeed(int32 Level)
{
	GMouse = FMath::Clamp(Level, 0, 10);
	Keep(TEXT("Fare"), GMouse);
}
}