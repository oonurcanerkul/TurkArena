#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "ArenaFilm.generated.h"

class AArenaFighter;
class ACameraActor;
class UAnimSequence;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UStaticMesh;
class UStaticMeshComponent;

/** Fragman çekimi: kural, menü ve ekran yazısı yoktur. Sahneyi Art/Film/cekim.py kare kare yönetir. Yayın sürümünde işlevleri boştur. */
UCLASS()
class TURKARENA_API AArenaFilmMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	AArenaFilmMode();
	virtual void BeginPlay() override;

	UPROPERTY(BlueprintReadOnly, Category = "Film")
	TObjectPtr<ACameraActor> Lens;

	/** Oyundaki dövüşçüyü bütün parçalarıyla kurar: Keloglan, Hoca, Battal. */
	UFUNCTION(BlueprintCallable, Category = "Film")
	AArenaFighter* AddFighter(FName Id);

	/** Gövdeyi kaydın verilen anına kurar; saat ilerlemez, sıradaki kareyi yine çağıran belirler. */
	UFUNCTION(BlueprintCallable, Category = "Film")
	void Pose(AArenaFighter* Who, UAnimSequence* Clip, float Time);

	/** Yüz eğrilerini olduğu gibi yazar (CTRL_expressions_jawOpen gibi). Göz kırpma da buradan gelir. */
	UFUNCTION(BlueprintCallable, Category = "Film")
	void Face(AArenaFighter* Who, const TMap<FName, float>& Curves);

	/** Etek savrulmadan yeni yerinde başlar. */
	UFUNCTION(BlueprintCallable, Category = "Film")
	void Settle(AArenaFighter* Who);

	/** Oturulan yer ya da eşya: etek onun dışından düşer. Yarıçap 0 ise yok. */
	UFUNCTION(BlueprintCallable, Category = "Film")
	void Seat(AArenaFighter* Who, FVector Place, float Radius, float Height);

	/** Sıradaki kareyi dosyaya yazar. */
	UFUNCTION(BlueprintCallable, Category = "Film")
	void Snap(const FString& File);

	/** Dekor: istenen türden bir oyuncu koyar (ışık, model, sis, renk hacmi). */
	UFUNCTION(BlueprintCallable, Category = "Film")
	AActor* Add(TSubclassOf<AActor> Kind, const FTransform& Place);

	/** Aynı modelden çok sayıda: ok, moloz, kor. */
	UFUNCTION(BlueprintCallable, Category = "Film")
	UInstancedStaticMeshComponent* AddMany(UStaticMesh* Shape, UMaterialInterface* Skin, const TArray<FTransform>& Places, bool bShadow);

	/** Çekim değişti: önceki görüntünün izi yeni kareye karışmaz. */
	UFUNCTION(BlueprintCallable, Category = "Film")
	void Cut();

private:
	UPROPERTY() TMap<TObjectPtr<AArenaFighter>, TObjectPtr<class UAnimMontage>> Playing;
};
