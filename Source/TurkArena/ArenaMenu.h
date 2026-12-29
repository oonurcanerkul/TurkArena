#pragma once
#include "CoreMinimal.h"

/** Menüde açık sayfa. Duraklatma da aynı sayfaları açar. */
enum class EArenaPage : uint8 { Home, Moves, Options };

enum class EArenaRow : uint8 { Hero, Rival, Level, Place, Start, More, Quality, Screen, Volume, Music, Blood, Rate, Mouse, Camera, Back, Resume, Moves, Options, Restart, Leave, After };

/** Menünün bir satırı: ya bir değer seçtirir ya da yan yana düğmeler taşır. Satırları oyun verir (AArenaGameMode::Rows), ekrana AArenaHUD çizer. */
struct FArenaRow
{
	EArenaRow Kind = EArenaRow::Start;
	FString Title;
	TArray<FString> Items;
	int32 Value = -1; // seçili olan; düğme satırında -1
};