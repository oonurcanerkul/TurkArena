#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "ArenaSet.generated.h"

class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UInstancedStaticMeshComponent;
class ULevelStreamingDynamic;
class ULightComponentBase;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

enum class EArenaPlace : uint8 { Galata, GrandBazaar, Travertines, Bridge, Count };

/** Dört arenanın gerçek ölçülü taslağı ve ışığı. Dövüş alanı merkezde, yarıçapı 7,6 m; kamera için 10 m boş kalır. */
UCLASS()
class TURKARENA_API AArenaSet : public AActor
{
	GENERATED_BODY()

public:
	AArenaSet();
	virtual void Tick(float DeltaSeconds) override;
	void Build(EArenaPlace Which);
	static const TCHAR* PlaceName(int32 Index);
	/** Darbede kepenkleri kısa süre titretir. */
	void Rattle() { Shiver = 0.8f; }
	/** 0 normal, 1 zifiri: bitirici sahnede ışığı kısar. */
	void Dim(float Amount) { Dark = Amount; }
	/** Yeni bir şimşek çaktıysa bir kez doğru döner. */
	bool TakeThunder() { const bool bNew = bThunder; bThunder = false; return bNew; }
	/** Arena hazır seviyeden geldiyse ışığı ve renk ayarı da oradadır. */
	bool HasScene() const { return Scene != nullptr; }
	/** Güneşe doğru yatay yön: sinema kamerası yüzlerin ışık aldığı yana geçer. */
	FVector Sunward() const;

private:
	UPROPERTY() TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY() TObjectPtr<USkyLightComponent> Sky;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY() TObjectPtr<USkyAtmosphereComponent> Air;
	/** /Game/Arena/Maps altındaki hazır seviye ve ondan kısılıp sarsılacak parçalar. */
	UPROPERTY() TObjectPtr<ULevelStreamingDynamic> Scene;
	UPROPERTY() TArray<TObjectPtr<ULightComponentBase>> SceneLights;
	UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> SceneLoose;
	UPROPERTY() TObjectPtr<UMaterialInstanceDynamic> SceneSky;
	UPROPERTY() TObjectPtr<UExponentialHeightFogComponent> SceneFog;
	TArray<float> ScenePower;
	FLinearColor SceneHaze[2];
	bool bSceneReady = false;
	float SceneDark = 0.f;
	bool bSceneShook = false;
	UPROPERTY() TArray<TObjectPtr<UInstancedStaticMeshComponent>> Groups;
	UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> Lamps;
	UPROPERTY() TObjectPtr<UStaticMesh> Cube;
	UPROPERTY() TObjectPtr<UStaticMesh> Cylinder;
	UPROPERTY() TObjectPtr<UStaticMesh> Cone;
	UPROPERTY() TObjectPtr<UStaticMesh> Sphere;
	UPROPERTY() TObjectPtr<UMaterialInterface> BaseMaterial;
	/** Aktarılmış gerçek arena modeli ve onun sarsılan parçaları. Yoksa taslak kurulur. */
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Model;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Loose;
	TArray<float> Power;
	float SunPower = 1.f;
	float SkyLevel = 1.f;
	float Shiver = 0.f;
	float Dark = 0.f;
	bool bThunder = false;
	float Clock = 0.f;
	float Flash = 0.f;
	float NextFlash = 4.f;
	bool bStorm = false;

	UInstancedStaticMeshComponent* Group(UStaticMesh* Shape, const FLinearColor& Color);
	UInstancedStaticMeshComponent* Dressing(UStaticMesh* Shape);
	void Box(UInstancedStaticMeshComponent* To, const FVector& Center, const FVector& Size, const FRotator& Turn = FRotator::ZeroRotator);
	/** Silindir ve koni için: taban noktası, yarıçap, yükseklik. */
	void Post(UInstancedStaticMeshComponent* To, const FVector& Base, double Radius, double Height);
	void Rod(UInstancedStaticMeshComponent* To, const FVector& From, const FVector& Until, double Radius);
	void Lamp(const FVector& Where, const FLinearColor& Color, float Candela, float Reach, bool bShadow = false);
	void Light(const FRotator& Turn, float Lux, const FLinearColor& Color, float SkyPower, float FogDensity);
	bool ShowModel(const FString& Name);
	/** Hazır seviyeyi yükler; yoksa yanlış döner ve kod kendi sahnesini kurar. */
	bool ShowLevel(const FString& Name);
	void MeetLevel();
	void MoveLevel();
	void Paving(const FLinearColor& Color, double Reach);
	void BuildGalata();
	void BuildBazaar();
	void BuildTravertines();
	void BuildBridge();
};
