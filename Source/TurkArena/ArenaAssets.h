#pragma once
#include "CoreMinimal.h"
#include "Misc/PackageName.h"
#include "UObject/UObjectGlobals.h"

/** /Game/Arena/<Folder>/<Name> varsa yükler. İçerik henüz aktarılmadıysa oyun taslak görünümle açılmaya devam eder. */
template <typename T>
T* LoadArena(const TCHAR* Folder, const FString& Name)
{
	const FString Package = FString(TEXT("/Game/Arena/")) + Folder + TEXT("/") + Name;
	return FPackageName::DoesPackageExist(Package) ? LoadObject<T>(nullptr, *(Package + TEXT(".") + Name)) : nullptr;
}
