#include "ArenaWhip.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SplineMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

namespace
{
constexpr double WhipStep = 1.0 / 120.0;
constexpr double WhipCoiled = 45.0; // sarılı ipin boyu: açılırken buradan uzar, toplanırken buraya iner
constexpr double WhipUnroll = 0.16;
constexpr double WhipLeap = 60.0;   // bir adımda bir noktanın gidebileceği en uzun yol
}

UArenaWhip::UArenaWhip()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork; // el bu karedeki yerini aldıktan sonra
	SetAbsolute(true, true, true); // noktalar dünya ölçüsünde
}

void UArenaWhip::Setup(UStaticMesh* Strand, UStaticMeshComponent* InGrip, USkeletalMeshComponent* Body, const FVector& InFrom, const FVector& InWay, float InLength)
{
	Grip = InGrip;
	From = InFrom;
	Way = InWay.GetSafeNormal();
	Length = InLength;
	AddTickPrerequisiteComponent(Body);
	for (int32 Index = 0; Index < SegmentCount; ++Index)
	{
		USplineMeshComponent* Segment = NewObject<USplineMeshComponent>(this);
		Segment->SetupAttachment(this);
		Segment->SetMobility(EComponentMobility::Movable);
		Segment->SetStaticMesh(Strand);
		Segment->SetForwardAxis(ESplineMeshAxis::X, false);
		Segment->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Segment->SetBoundsScale(1.5f);
		Segment->SetVisibility(false);
		Segment->RegisterComponent();
		Segments.Add(Segment);
	}
}

void UArenaWhip::Uncoil(double Seconds, double InCrack)
{
	Lasts = Seconds;
	Crack = InCrack;
	Elapsed = Spare = 0.0;
	bAimed = false;
	bOut = true;
	Hang(WhipCoiled);
	for (USplineMeshComponent* Segment : Segments) { Segment->SetVisibility(true); }
	SetComponentTickEnabled(true);
	Draw();
}

void UArenaWhip::Reach(const FVector& Target)
{
	Aim = Target;
	bAimed = bOut;
}

void UArenaWhip::Coil()
{
	if (!bOut) { return; }
	bOut = bAimed = false;
	SetComponentTickEnabled(false);
	for (USplineMeshComponent* Segment : Segments) { Segment->SetVisibility(false); }
}

FVector UArenaWhip::Root() const { return Grip->GetComponentLocation() + Grip->GetComponentRotation().RotateVector(From); }

FVector UArenaWhip::Outward() const { return Grip->GetComponentRotation().RotateVector(Way); }

// İp elden dümdüz sarkar.
void UArenaWhip::Hang(double Span)
{
	LastRoot = Root();
	const FVector Down = Outward();
	for (int32 Index = 0; Index < PointCount; ++Index) { Points[Index] = Previous[Index] = LastRoot + Down * (Span * Index / (PointCount - 1)); }
}

void UArenaWhip::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!bOut) { return; }
	const double Delta = FMath::Min(static_cast<double>(DeltaTime), 0.1) * Pace;
	const FVector Now = Root(), Before = LastRoot;
	Elapsed += Delta;
	if (Elapsed >= Lasts) { Coil(); return; }
	if ((Now - Before).Size() > 150.0) { Hang(Length); Draw(); return; } // dövüşçü yer değiştirdi: ip arkasından uçmasın
	LastRoot = Now;
	const double Held = Spare; // önceki kareden kalan süre: elin yeri adımın gerçek anına göre alınır, kare hızı ipi değiştirmez
	Spare += Delta;
	const int32 Steps = FMath::FloorToInt32(Spare / WhipStep);
	for (int32 Step = 1; Step <= Steps; ++Step)
	{
		Spare -= WhipStep;
		Swing(Elapsed - Spare, FMath::Lerp(Before, Now, FMath::Clamp((Step * WhipStep - Held) / Delta, 0.0, 1.0)));
	}
	if (Steps == 0) { Points[0] = Now; }
	bAimed = false;
	Draw();
}

void UArenaWhip::Swing(double Time, const FVector& Hand)
{
	const FVector Ahead = GetOwner()->GetActorForwardVector(), Down = Outward();
	const double Open = FMath::Clamp(FMath::Min(Time, Lasts - Time) / WhipUnroll, 0.0, 1.0);
	const double Span = FMath::Lerp(WhipCoiled, bAimed ? FMath::Max(Length, (Aim - Hand).Size()) : Length, Open), Gap = Span / (PointCount - 1);
	const double Snap = Crack > 0.0 && Time < Crack + 0.05 ? FMath::Clamp((Time - Crack + 0.07) / 0.025, 0.0, 1.0) : 0.0; // şak: ip bir anda ileri gerilir
	FVector Start[PointCount];
	for (int32 Index = 0; Index < PointCount; ++Index) { Start[Index] = Points[Index]; }
	for (int32 Index = 1; Index < PointCount; ++Index)
	{
		Points[Index] = Points[Index] + (Points[Index] - Previous[Index]) * 0.99 - FVector(0.0, 0.0, 980.0 * WhipStep * WhipStep);
		if (Snap > 0.0) { Points[Index] = FMath::Lerp(Points[Index], Hand + Ahead * (0.94 * Gap * Index) - FVector(0.0, 0.0, 20.0 * Index / (PointCount - 1)), 0.2 * Snap); }
	}
	if (bAimed) { Points[PointCount - 1] = Aim; }
	for (int32 Pass = 0; Pass < 10; ++Pass)
	{
		Points[0] = Hand;
		for (int32 Index = 1; Index < PointCount; ++Index)
		{
			const FVector Link = Points[Index] - Points[Index - 1];
			const double Long = Link.Size();
			const FVector Pull = (Long > 0.001 ? Link / Long : Down) * (Long - Gap);
			const double Share = Index == 1 ? 1.0 : bAimed && Index == PointCount - 1 ? 0.0 : 0.5; // elin tuttuğu ve atışın çektiği uç oynamaz
			Points[Index] = Points[Index] - Pull * Share;
			Points[Index - 1] = Points[Index - 1] + Pull * (1.0 - Share);
		}
		for (int32 Index = 1; Index < PointCount - 1; ++Index) { Points[Index] = Points[Index] + (Points[Index - 1] + Points[Index + 1] - Points[Index] * 2.0) * 0.012; } // örgü deri keskin kırılmaz
	}
	Points[0] = Hand;
	for (int32 Index = 1; Index < PointCount; ++Index)
	{
		const FVector Moved = Points[Index] - Start[Index];
		const double Far = Moved.Size();
		if (Far > WhipLeap) { Points[Index] = Start[Index] + Moved * (WhipLeap / Far); }
		Previous[Index] = Start[Index];
		if (Points[Index].Z > 1.5) { continue; }
		Points[Index].Z = 1.5;
		Previous[Index] = FMath::Lerp(Start[Index], Points[Index], 0.12); // yerde sürünen ip yavaşlar
	}
}

void UArenaWhip::Draw()
{
	const auto Bend = [this](int32 Index) { return Index == 0 ? (Points[1] - Points[0]) * 2.0 : Index == PointCount - 1 ? (Points[Index] - Points[Index - 1]) * 2.0 : Points[Index + 1] - Points[Index - 1]; };
	const auto Thick = [this](int32 Index) { const double Wide = Bold * FMath::Lerp(1.05, 0.38, static_cast<double>(Index) / (PointCount - 1)); return FVector2D(Wide, Wide); }; // uca doğru incelir
	for (int32 Index = 0; Index < SegmentCount; ++Index)
	{
		const int32 A = Index * 2, B = A + 2;
		Segments[Index]->SetStartScale(Thick(A), false);
		Segments[Index]->SetEndScale(Thick(B), false);
		Segments[Index]->SetStartAndEnd(Points[A], Bend(A), Points[B], Bend(B), true);
	}
}
