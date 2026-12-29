#include "ArenaAnimInstance.h"
#include "FighterLook.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimStats.h"
#include "AnimationRuntime.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"

namespace
{
const FName MontageSlot(TEXT("DefaultSlot"));
const FName LoopKeys[FArenaPoseNode::LoopCount] = { TEXT("Idle"), TEXT("Block"), TEXT("WalkF"), TEXT("WalkB"), TEXT("WalkL"), TEXT("WalkR"), TEXT("RunF"), TEXT("RunB"), TEXT("RunL"), TEXT("RunR") };
const FName BentBones[4] = { TEXT("spine_02"), TEXT("spine_04"), TEXT("neck_01"), TEXT("head") };
constexpr double BentShares[4] = { 0.22, 0.33, 0.2, 0.25 };
constexpr double PhaseLoop = 840.0; // 1-8 çift adımlık bütün kayıtların ortak katı
}

void FArenaPoseNode::Read(const UArenaAnimInstance& Anim)
{
	Forward = Anim.ForwardSpeed;
	Right = Anim.RightSpeed;
	bBlocking = Anim.bBlocking;
	Sway = Anim.Sway;
	for (int32 Index = 0; Index < LoopCount; ++Index)
	{
		FLoop& Loop = Loops[Index];
		const FArenaLoop* Found = Anim.GetLook() ? Anim.GetLook()->Loops.Find(LoopKeys[Index]) : nullptr;
		Loop.Clip = Found ? Found->Clip.Get() : nullptr;
		if (!Loop.Clip) { continue; }
		Loop.Length = FMath::Max(0.05, static_cast<double>(Loop.Clip->GetPlayLength()));
		Loop.Speed = Found->Speed;
		Loop.Cycles = FMath::Max(1, Found->Cycles);
	}
}

void FArenaPoseNode::Initialize_AnyThread(const FAnimationInitializeContext& Context)
{
	FAnimNode_Base::Initialize_AnyThread(Context);
	Context.AnimInstanceProxy->RegisterSlotNodeWithAnimInstance(MontageSlot);
}

void FArenaPoseNode::CacheBones_AnyThread(const FAnimationCacheBonesContext& Context)
{
	const FBoneContainer& Bones = Context.AnimInstanceProxy->GetRequiredBones();
	const int32 Count = Bones.GetCompactPoseNumBones();
	const int32 Spine = Bones.GetPoseBoneIndexForBoneName(TEXT("spine_01"));
	const FCompactPoseBoneIndex Root = Spine == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Spine));
	Upper.Init(0.f, Count);
	for (int32 Index = 0; Index < 4; ++Index)
	{
		const int32 Found = Bones.GetPoseBoneIndexForBoneName(BentBones[Index]);
		Bent[Index] = Found == INDEX_NONE ? INDEX_NONE : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Found)).GetInt();
	}
	for (int32 Index = 1; Index < Count; ++Index) // üst kemik hep önce gelir
	{
		const FCompactPoseBoneIndex Bone(Index);
		const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone);
		Upper[Index] = Bone == Root || (Parent.GetInt() > 0 && Upper[Parent.GetInt()] > 0.f) ? 1.f : 0.f;
	}
}

void FArenaPoseNode::Update_AnyThread(const FAnimationUpdateContext& Context)
{
	const float Delta = Context.GetDeltaTime();
	const float Speed = FMath::Sqrt(Forward * Forward + Right * Right);
	const float Sum = FMath::Max(1.f, FMath::Abs(Forward) + FMath::Abs(Right));
	const float Pace = FMath::SmoothStep(230.f, 390.f, Speed);
	const float Ways[4] = { FMath::Max(0.f, Forward) / Sum, FMath::Max(0.f, -Forward) / Sum, FMath::Max(0.f, -Right) / Sum, FMath::Max(0.f, Right) / Sum };
	Moving = FMath::SmoothStep(8.f, 95.f, Speed);
	Guard = FMath::FInterpTo(Guard, bBlocking ? 1.f : 0.f, Delta, 16.f);

	double Stride = 0.0, Share = 0.0;
	for (int32 Way = 0; Way < 4; ++Way)
	{
		FLoop& Walk = Loops[WalkF + Way];
		FLoop& Run = Loops[RunF + Way];
		Walk.Weight = Moving * Ways[Way] * (1.f - Pace);
		Run.Weight = Moving * Ways[Way] * Pace;
		for (const FLoop* Loop : { &Walk, &Run })
		{
			Stride += Loop->Weight * Loop->Speed * Loop->Length / Loop->Cycles;
			Share += Loop->Weight;
		}
	}
	// Adım, alınan yola bağlıdır: ayak yerde kaymaz.
	if (Share > 0.001) { Phase = FMath::Fmod(Phase + Delta * Speed / FMath::Max(40.0, Stride / Share), PhaseLoop); }
	for (int32 Index = WalkF; Index < LoopCount; ++Index) { Loops[Index].Time = FMath::Frac(Phase / Loops[Index].Cycles) * Loops[Index].Length; }
	Loops[Idle].Weight = 1.f - Moving;
	Loops[Idle].Time = FMath::Fmod(Loops[Idle].Time + Delta, Loops[Idle].Length);
	Loops[Block].Time = FMath::Fmod(Loops[Block].Time + Delta, Loops[Block].Length);

	Context.AnimInstanceProxy->GetSlotWeight(MontageSlot, SlotWeight, SourceWeight, TotalWeight);
	Context.AnimInstanceProxy->UpdateSlotNodeWeight(MontageSlot, SlotWeight, Context.GetFinalBlendWeight());
}

void FArenaPoseNode::Pose(FPoseContext& Output) const
{
	FAnimationPoseData Mixed(Output);
	float Sum = 0.f;
	for (int32 Index = 0; Index < LoopCount; ++Index)
	{
		const FLoop& Loop = Loops[Index];
		if (Index == Block || !Loop.Clip || Loop.Weight < 0.002f) { continue; }
		const FAnimExtractContext Moment(Loop.Time, false, {}, true);
		Sum += Loop.Weight;
		if (Sum <= Loop.Weight) { Loop.Clip->GetAnimationPose(Mixed, Moment); continue; }
		FPoseContext Next(Output);
		FAnimationPoseData NextData(Next);
		Loop.Clip->GetAnimationPose(NextData, Moment);
		FAnimationRuntime::BlendTwoPosesTogetherInPlace(Mixed, NextData, 1.f - Loop.Weight / Sum);
	}
	if (Sum <= 0.f) { Output.ResetToRefPose(); }

	const FLoop& Shield = Loops[Block];
	if (Guard > 0.01f && Shield.Clip && Upper.Num() == Output.Pose.GetNumBones())
	{
		FPoseContext Legs(Output), Arms(Output);
		Legs = Output;
		FAnimationPoseData ArmsData(Arms);
		const FAnimationPoseData LegsData(Legs);
		Shield.Clip->GetAnimationPose(ArmsData, FAnimExtractContext(Shield.Time, false, {}, true));
		TArray<float> Share;
		Share.SetNumUninitialized(Upper.Num());
		for (int32 Index = 0; Index < Upper.Num(); ++Index) { Share[Index] = Guard * FMath::Max(Upper[Index], 1.f - Moving); } // yürürken bacaklar yürüyüşte kalır
		FAnimationRuntime::BlendTwoPosesTogetherPerBone(LegsData, ArmsData, Share, Mixed);
	}
}

void FArenaPoseNode::Evaluate_AnyThread(FPoseContext& Output)
{
	Mix(Output);
	Bend(Output);
}

// Darbe: üst gövde vurulduğu yöne eğilir. Eksen bileşen uzayındadır; her kemik kendi payı kadar döner, üstündekiler onunla gider.
void FArenaPoseNode::Bend(FPoseContext& Output) const
{
	const double Angle = Sway.Size2D();
	if (Angle < 0.1) { return; }
	const FVector Axis(-Sway.Y / Angle, Sway.X / Angle, 0.0); // yukarıyı Sway yönüne yatırır
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	for (int32 Index = 0; Index < 4; ++Index)
	{
		if (Bent[Index] < 0 || Bent[Index] >= Output.Pose.GetNumBones()) { continue; }
		const FCompactPoseBoneIndex Bone(Bent[Index]);
		FQuat Above = FQuat::Identity;
		for (FCompactPoseBoneIndex Up = Bones.GetParentBoneIndex(Bone); Up.IsValid(); Up = Bones.GetParentBoneIndex(Up)) { Above = Output.Pose[Up].GetRotation() * Above; }
		const FQuat Turn(Above.UnrotateVector(Axis), FMath::DegreesToRadians(Angle * BentShares[Index]));
		Output.Pose[Bone].SetRotation((Turn * Output.Pose[Bone].GetRotation()).GetNormalized());
	}
}

void FArenaPoseNode::Mix(FPoseContext& Output)
{
	if (SlotWeight <= ZERO_ANIMWEIGHT_THRESH) { Pose(Output); return; }
	const bool bLegs = Moving > 0.01f && Upper.Num() == Output.Pose.GetNumBones(); // yalnız boştayken yürünür, yani hareketin son anlarıdır
	FPoseContext Source(Output);
	if (bLegs || FAnimWeight::IsRelevant(SourceWeight)) { Pose(Source); }
	const FAnimationPoseData SourceData(Source);
	FAnimationPoseData OutputData(Output);
	Output.AnimInstanceProxy->SlotEvaluatePose(MontageSlot, SourceData, SourceWeight, OutputData, SlotWeight, TotalWeight);
	if (!bLegs) { return; }
	FPoseContext Whole(Output); // kollar hareketi bitirirken bacaklar yürüyüşe geçer, ayak yerde kaymaz
	Whole = Output;
	const FAnimationPoseData WholeData(Whole);
	TArray<float> Share;
	Share.SetNumUninitialized(Upper.Num());
	for (int32 Index = 0; Index < Upper.Num(); ++Index) { Share[Index] = Moving * (1.f - Upper[Index]); }
	FAnimationRuntime::BlendTwoPosesTogetherPerBone(WholeData, SourceData, Share, OutputData);
	Output.Curve.CopyFrom(Whole.Curve); // eldeki eşyanın eğrileri harekette kalır
}

void FArenaPoseNode::GatherDebugData(FNodeDebugData& DebugData)
{
	DebugData.AddDebugItem(FString::Printf(TEXT("Arena: ileri %.0f, sag %.0f, blok %.2f"), Forward, Right, Guard));
}

void FArenaAnimProxy::PreUpdate(UAnimInstance* Instance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);
	Motion.Read(*CastChecked<UArenaAnimInstance>(Instance));
}

void UArenaAnimInstance::Dress(UFighterLook* InLook, UStaticMeshComponent* InWeapon)
{
	Look = InLook;
	Weapon = InWeapon;
}

// "Grip": değnek elin içinde boyunca kayar (cm). "Spin": avucun içinde döner. "Tip": başparmak ekseninde yatar; el sapın üstüne kapanınca baston avucun altına iner (derece).
FTransform UArenaAnimInstance::Grasp(float Grip, float Spin, float Tip) const
{
	const FTransform& Rest = Look->WeaponOffset;
	const FVector Along = Rest.GetUnitAxis(EAxis::Z);
	const FVector Palm = Rest.GetLocation() - Along * FVector::DotProduct(Rest.GetLocation(), Along);
	const FQuat Turn = FQuat(FVector::ZAxisVector, FMath::DegreesToRadians(Tip)) * FQuat(FVector::YAxisVector, FMath::DegreesToRadians(Spin));
	const FVector Arm = Rest.GetLocation() - Palm - Along * Grip;
	return FTransform(Turn * Rest.GetRotation(), Palm + Turn.RotateVector(Arm), Rest.GetScale3D());
}

void UArenaAnimInstance::NativePostEvaluateAnimation()
{
	Super::NativePostEvaluateAnimation();
	if (!Look || !Weapon || !Look->Loops.Num()) { return; }
	Weapon->SetRelativeTransform(Grasp(GetCurveValue(TEXT("Grip")), GetCurveValue(TEXT("Spin")), GetCurveValue(TEXT("Tip"))));
}

// Gövde, önde 0,9-1,6 m yükseklikte ve 18 cm kalınlıkta düşey bir direktir. Kaydın ortası 60 anda örneklenir; direk uzaktan yakına çekilir, silahın değdiği ilk uzaklık onun erişimidir.
UArenaAnimInstance::FStrike UArenaAnimInstance::StrikeOf(const UAnimMontage* Montage)
{
	if (const FStrike* Known = Strikes.Find(Montage)) { return *Known; }
	FStrike& Made = Strikes.Add(Montage, FStrike());
	const UStaticMesh* Steel = Weapon ? Weapon->GetStaticMesh().Get() : nullptr;
	const FAnimTrack* Track = Montage && Montage->SlotAnimTracks.Num() ? &Montage->SlotAnimTracks[0].AnimTrack : nullptr;
	const UAnimSequence* Clip = Track && Track->AnimSegments.Num() ? Cast<UAnimSequence>(Track->AnimSegments[0].GetAnimReference()) : nullptr;
	const FBoneContainer& Bones = GetRequiredBones();
	const int32 Found = Look && Bones.IsValid() ? Bones.GetPoseBoneIndexForBoneName(Look->WeaponSocket) : INDEX_NONE;
	if (!Steel || !Clip || Found == INDEX_NONE) { return Made; }

	const FCompactPoseBoneIndex Hand = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Found));
	const FBox Box = Steel->GetBoundingBox();
	const FVector Size = Box.GetExtent();
	const FVector Half = Size.X > Size.Y && Size.X > Size.Z ? FVector(Size.X, 0, 0) : Size.Y > Size.Z ? FVector(0, Size.Y, 0) : FVector(0, 0, Size.Z);
	constexpr int32 Count = 60;
	constexpr double Begin = 0.15, Stride = 0.6 / Count; // baştaki duruş ile sondaki toparlanma sayılmaz
	FVector Wrists[Count + 1], Tips[Count + 1];
	for (int32 Index = 0; Index <= Count; ++Index)
	{
		FMemMark Mark(FMemStack::Get());
		FCompactPose Local;
		Local.SetBoneContainer(&Bones);
		FBlendedCurve Curve;
		Curve.InitFrom(Bones);
		UE::Anim::FStackAttributeContainer Attributes;
		FAnimationPoseData Data(Local, Curve, Attributes);
		Clip->GetAnimationPose(Data, FAnimExtractContext((Begin + Stride * Index) * Clip->GetPlayLength(), false, {}, true));
		FCSPose<FCompactPose> Whole;
		Whole.InitPose(Local);
		const FTransform Palm = Whole.GetComponentSpaceTransform(Hand), Held = Grasp(Curve.Get(TEXT("Grip")), Curve.Get(TEXT("Spin")), Curve.Get(TEXT("Tip"))) * Palm;
		const FVector One = Held.TransformPosition(Box.GetCenter() - Half), Two = Held.TransformPosition(Box.GetCenter() + Half);
		Wrists[Index] = Palm.GetLocation();
		Tips[Index] = FVector::Dist(Wrists[Index], One) > FVector::Dist(Wrists[Index], Two) ? One : Two;
	}
	const FVector Ahead = FRotator(0.0, -Look->MeshYaw, 0.0).RotateVector(FVector(1.0, 0.0, 0.0));
	for (double Far = 225.0; Far >= 95.0 && Made.Reach <= 0.0; Far -= 5.0)
	{
		const FVector Foot = Ahead * Far + FVector(0.0, 0.0, 90.0), Top = Foot + FVector(0.0, 0.0, 70.0);
		for (int32 Index = 0; Index <= Count; ++Index)
		{
			FVector Near, Away;
			FMath::SegmentDistToSegmentSafe(Wrists[Index], Tips[Index], Foot, Top, Near, Away);
			if (FVector::Dist(Near, Away) > 18.0) { continue; }
			Made.Share = Begin + Stride * Index;
			Made.Reach = Far;
			break;
		}
	}
	UE_LOG(LogTemp, Display, TEXT("Vurus %s: %.2f sn, pay %.2f, erisim %.0f cm"), *Montage->GetName(), Clip->GetPlayLength(), Made.Share, Made.Reach);
	return Made;
}
