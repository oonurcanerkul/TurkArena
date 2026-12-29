#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "ArenaMeter.generated.h"

/** Bir sahnede toplanan kareler: süre, oyun, çizim, komut ve ekran kartı işi (ms). */
struct FArenaSample
{
	TArray<float> Frame;
	double Game = 0, Draw = 0, Rhi = 0, Gpu = 0;
};

/** Ayar denemesi: adı, yazılacak konsol değişkenleri ve önceki değerleri. */
struct FArenaTrial
{
	FString Name;
	TArray<TPair<FString, FString>> Values, Before;
};

/** Bağımsız oyunun hızını ölçer: -TAOlcum=<dosya> ile açılınca menüyü, girişi ve dövüşü gezer, kare hızlarını dosyaya yazıp kapanır.
 *  -TADene="ad:degisken deger,degisken deger;ad2:..." verilirse -TASahne=<giris|dovus> sahnesini dondurur, ayarları aynı görüntüde sırayla ölçer. "*Rim 0" o ışığın gölgesini, "+Rim 0" ışığın kendisini kapatır. */
UCLASS()
class TURKARENA_API UArenaMeter : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override { RETURN_QUICK_DECLARE_CYCLE_STAT(UArenaMeter, STATGROUP_Tickables); }

private:
	void Note(const FString& Name, float Frame);
	void Finish();
	bool Try(double Now, float Frame);
	void Set(FArenaTrial& Trial, bool bOn);

	TMap<FString, FArenaSample> Scenes;
	TArray<FArenaTrial> Trials;
	double Begin = 0, Last = 0, FightAt = 0, SceneAt = 0, TrialAt = 0;
	int32 Trial = -1, Round = 0;
	bool bStarted = false, bChosen = false;
};