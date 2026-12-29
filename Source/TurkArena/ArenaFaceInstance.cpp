#include "ArenaFaceInstance.h"
#include "FighterLook.h"

namespace
{
const FName LidL(TEXT("CTRL_expressions_eyeBlinkL")), LidR(TEXT("CTRL_expressions_eyeBlinkR"));
constexpr float BlinkTime = 0.17f;

void Turn(TMap<FName, float>& Curves, const TCHAR* Way, float Value)
{
	const FString Name = FString(TEXT("CTRL_expressions_eyeLook")) + Way;
	Curves.FindOrAdd(FName(Name + TEXT("L"))) += FMath::Max(0.f, Value);
	Curves.FindOrAdd(FName(Name + TEXT("R"))) += FMath::Max(0.f, Value);
}
}

void FArenaFaceNode::PreUpdate(const UAnimInstance* Instance)
{
	FAnimNode_CopyPoseFromMesh::PreUpdate(Instance);
	Curves = CastChecked<UArenaFaceInstance>(Instance)->GetCurves();
}

void FArenaFaceNode::Evaluate_AnyThread(FPoseContext& Output)
{
	FAnimNode_CopyPoseFromMesh::Evaluate_AnyThread(Output);
	for (const TPair<FName, float>& Curve : Curves)
	{
		if (Curve.Value > 0.001f) { Output.Curve.Set(Curve.Key, Curve.Value); }
	}
}

void UArenaFaceInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	if (!Look || bScripted) { return; }
	HeldTime = FMath::Max(0.f, HeldTime - DeltaSeconds);
	const FArenaMood* Want = HeldTime > 0.f ? Look->Moods.Find(Held) : nullptr;
	const FName Rest = bHurt ? TEXT("Block") : TEXT("Idle");
	if (!Want) { Want = Look->Moods.Find(Mood == TEXT("Idle") ? Rest : Mood); }
	if (!Want) { Want = Look->Moods.Find(Rest); }
	if (!Want) { return; }

	for (const TPair<FName, float>& Curve : Want->Curves) { Base.FindOrAdd(Curve.Key); }
	for (TPair<FName, float>& Curve : Base) { Curve.Value = FMath::FInterpTo(Curve.Value, Want->Curves.FindRef(Curve.Key), DeltaSeconds, Want->Speed); }
	Shown = Base;

	// Göz kırpma: kapanış hızlı, açılış yavaş.
	NextBlink -= DeltaSeconds;
	if (NextBlink <= 0.f)
	{
		Blink = 0.f;
		NextBlink = FMath::FRandRange(1.8f, 5.2f);
	}
	if (Blink >= 0.f)
	{
		Blink += DeltaSeconds / BlinkTime;
		const float Shut = Blink < 0.35f ? Blink / 0.35f : FMath::Max(0.f, 1.f - (Blink - 0.35f) / 0.65f);
		for (const FName& Lid : { LidL, LidR }) { float& Value = Shown.FindOrAdd(Lid); Value = FMath::Max(Value, Shut); }
		if (Blink >= 1.f) { Blink = -1.f; }
	}

	// Küçük bakış kaymaları.
	NextGlance -= DeltaSeconds;
	if (NextGlance <= 0.f)
	{
		Glance = FVector2f(FMath::FRandRange(-1.f, 1.f), FMath::FRandRange(-0.6f, 0.6f)) * Want->Wander;
		NextGlance = FMath::FRandRange(0.5f, 2.2f);
	}
	Gaze = FVector2f(FMath::FInterpTo(Gaze.X, Glance.X, DeltaSeconds, 28.f), FMath::FInterpTo(Gaze.Y, Glance.Y, DeltaSeconds, 28.f));
	Turn(Shown, TEXT("Left"), -Gaze.X);
	Turn(Shown, TEXT("Right"), Gaze.X);
	Turn(Shown, TEXT("Up"), Gaze.Y);
	Turn(Shown, TEXT("Down"), -Gaze.Y);
}
