#pragma once
#include "CoreMinimal.h"

/** Oyuncunun ayarları: görüntü, ses, sayaç, fare. Unreal'ın GameUserSettings.ini dosyasında saklanır. */
namespace ArenaOptions
{
/** Saklanan ayarları okur ve uygular. Oyun açılırken bir kez çağrılır. */
void Load();

/** 0 Hızlı, 1 Dengeli, 2 Ultra. */
int32 Quality();
void SetQuality(int32 Level);
const TCHAR* QualityName(int32 Level);

bool Fullscreen();
void SetFullscreen(bool bOn);

/** 0-10. */
int32 Volume();
void SetVolume(int32 Level);
/** Menü müziğinin gücü, genel sesin altında. */
int32 Music();
void SetMusic(int32 Level);
/** Kan: 0 kapalı, 1 az, 2 gerçekçi, 3 bol. */
int32 Blood();
void SetBlood(int32 Level);
/** Kanın katı: kapalıyken 0, gerçekçide 1. */
float BloodShare();
/** Tek kişilik dövüşte kamera yandan bakar; iki kişilikte hep yandandır. */
bool SideCamera();
void SetSideCamera(bool bOn);

bool ShowRate();
void SetShowRate(bool bOn);

/** Dövüşte farenin görüşü çevirme hızı, 0-10. 0'da fare hareketi kapalıdır. */
int32 MouseSpeed();
void SetMouseSpeed(int32 Level);
}