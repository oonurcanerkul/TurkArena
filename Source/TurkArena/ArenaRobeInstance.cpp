#include "ArenaRobeInstance.h"
#include "Animation/AnimStats.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"

namespace
{
constexpr double StepTime = 1.0 / 120.0;
constexpr double Gravity = 981.0;
constexpr double Waist = 5.8;                                // belin ortası, bileşen uzayında Y (cm)
constexpr double Carried = 0.65;                             // gövdenin yolunun eteği doğrudan taşıyan payı: hızlı atılışta etek arkada uçmaz
constexpr double Fastest = 3.2;                              // eteğin gövdeye göre en büyük yolu, adım başına cm
constexpr double Widest[2] = { 0.80, 0.68 };                 // sarkma yönünden en çok açılma, kosinüs: entari 37, cübbe 47 derece
constexpr double Bounce = 0.15;                              // itilen kumaşa kalan hız payı

/** Bacak: uçlarına doğru incelen kapsül. */
struct FLeg { FVector A, B; double Ra, Rb; };

/** Eksenden P noktasına giden yol; Radius o yerdeki kalınlıktır. */
FVector FromAxis(const FVector& P, const FLeg& Leg, double& Radius)
{
	const FVector Axis = Leg.B - Leg.A;
	const double Share = FMath::Clamp(FVector::DotProduct(P - Leg.A, Axis) / FMath::Max(1.0, Axis.SizeSquared()), 0.0, 1.0);
	Radius = FMath::Lerp(Leg.Ra, Leg.Rb, Share);
	return P - Leg.A - Axis * Share;
}

void PushOut(FVector& P, const FLeg& Leg, double Extra)
{
	double Radius = 0.0;
	const FVector Off = FromAxis(P, Leg, Radius);
	const double Far = Off.Size();
	Radius += Extra;
	if (Far < Radius && Far > 0.01) { P += Off * (Radius / Far - 1.0); }
}

FQuat Basis(const FVector& Down, const FVector& Side) { return FRotationMatrix::MakeFromZX(-Down, Side).ToQuat(); }
}

bool FArenaRobeNode::Build(const UArenaRobeInstance& Robe)
{
	const USkeletalMeshComponent* Wear = Robe.GetSkelMeshComponent();
	const USkeletalMeshComponent* Body = Robe.GetBody();
	const USkeletalMesh* Cloth = Wear ? Wear->GetSkeletalMeshAsset() : nullptr;
	const USkeletalMesh* Skin = Body ? Body->GetSkeletalMeshAsset() : nullptr;
	if (!Cloth || !Skin) { return false; }
	if (Built == Cloth) { return true; }
	Built = Cloth;
	bFresh = true;
	const FReferenceSkeleton& Bones = Cloth->GetRefSkeleton();
	const FReferenceSkeleton& Mine = Skin->GetRefSkeleton();
	const int32 Count = Bones.GetNum();
	Source.SetNum(Count);
	Parents.SetNum(Count);
	RestLocal = Bones.GetRefBonePose();
	Pose.SetNum(Count);
	TArray<FTransform> Rest;
	Rest.SetNum(Count);
	for (int32 Bone = 0; Bone < Count; ++Bone)
	{
		Source[Bone] = Mine.FindBoneIndex(Bones.GetBoneName(Bone));
		Parents[Bone] = Bones.GetParentIndex(Bone);
		Rest[Bone] = Parents[Bone] == INDEX_NONE ? RestLocal[Bone] : RestLocal[Bone] * Rest[Parents[Bone]];
	}
	Pose = Rest;
	Pelvis = Bones.FindBoneIndex(TEXT("pelvis"));
	PelvisRest = Pelvis == INDEX_NONE ? FTransform::Identity : Rest[Pelvis];

	Chains.Reset();
	const TCHAR* const Rings[] = { TEXT("etek"), TEXT("cubbe") };
	int32 First[3] = { 0, 0, 0 };
	for (int32 Ring = 0; Ring < 2; ++Ring)
	{
		First[Ring] = Chains.Num();
		for (int32 Index = 0; ; ++Index)
		{
			FChain Chain;
			bool bWhole = true;
			for (int32 Node = 0; Node < Nodes; ++Node)
			{
				Chain.Bone[Node] = Bones.FindBoneIndex(FName(*FString::Printf(TEXT("%s_%02d_%d"), Rings[Ring], Index, Node)));
				bWhole &= Chain.Bone[Node] != INDEX_NONE;
			}
			if (!bWhole) { break; }
			for (int32 Node = 0; Node < Nodes; ++Node)
			{
				Chain.Rest[Node] = Chain.Place[Node] = Chain.Before[Node] = Rest[Chain.Bone[Node]].GetLocation();
				Chain.RestTurn[Node] = Rest[Chain.Bone[Node]].GetRotation();
				Chain.Length[Node] = Node ? FVector::Dist(Chain.Rest[Node], Chain.Rest[Node - 1]) : 0.0;
				Chain.Reach[Node] = Chain.Gap[Node] = Chain.Apart[Node] = 0.0;
				Chain.Shove[Node] = FVector::ZeroVector;
			}
			Chain.bOuter = Ring == 1;
			Chain.Tuck = Chain.bOuter ? 0.0 : 6.0 * FMath::SmoothStep(-0.55, -0.15, -(Chain.Rest[2] - FVector(0.0, Waist, 0.0)).GetSafeNormal2D().Y); // önü kucakta görünür, yanı ve arkası cübbenin altındadır
			Chains.Add(Chain);
		}
	}
	First[2] = Chains.Num();
	for (int32 Ring = 0; Ring < 2; ++Ring)
	{
		const int32 Size = First[Ring + 1] - First[Ring];
		for (int32 Index = 0; Index < Size; ++Index)
		{
			FChain& Chain = Chains[First[Ring] + Index];
			const bool bClosed = Ring == 0;
			Chain.Next = Index + 1 < Size ? First[Ring] + Index + 1 : bClosed ? First[Ring] : INDEX_NONE;
			Chain.Prev = Index > 0 ? First[Ring] + Index - 1 : bClosed ? First[Ring] + Size - 1 : INDEX_NONE;
			if (Chain.Next != INDEX_NONE) { for (int32 Node = 0; Node < Nodes; ++Node) { Chain.Reach[Node] = FVector::Dist(Chain.Rest[Node], Chains[Chain.Next].Rest[Node]); } }
			if (Ring == 0 || First[1] < 2) { continue; }
			const auto AngleOf = [](const FChain& One) { return FMath::Atan2(One.Rest[2].Y - Waist, One.Rest[2].X); };
			const double Angle = AngleOf(Chain);
			for (int32 A = 0; A < First[1]; ++A) // altındaki iki entari zinciri
			{
				const int32 B = (A + 1) % First[1];
				const double Wide = FMath::FindDeltaAngleRadians(AngleOf(Chains[A]), AngleOf(Chains[B])), Off = FMath::FindDeltaAngleRadians(AngleOf(Chains[A]), Angle);
				if (Off * Wide < 0.0 || FMath::Abs(Off) > FMath::Abs(Wide)) { continue; }
				Chain.InnerA = A;
				Chain.InnerB = B;
				Chain.InnerShare = Off / Wide;
				for (int32 Node = 0; Node < Nodes; ++Node)
				{
					const FVector Under = FMath::Lerp(Chains[A].Rest[Node], Chains[B].Rest[Node], Chain.InnerShare);
					const double Sewn = FVector::Dist2D(Chain.Rest[Node], Under);
					Chain.Gap[Node] = FMath::Clamp(Sewn * 0.6, 1.0, 3.0);
					Chain.Apart[Node] = FMath::Clamp(Sewn + 1.0, 4.0, 9.0); // kıvrımın dibi zincirden derindedir
				}
				break;
			}
		}
	}
	return true;
}

void FArenaRobeNode::Read(const UArenaRobeInstance& Robe, float DeltaSeconds)
{
	if (!Build(Robe)) { return; }
	const USkeletalMeshComponent* Body = Robe.GetBody();
	const TArray<FTransform>& Moves = Body->GetComponentSpaceTransforms();
	for (int32 Bone = 0; Bone < Pose.Num(); ++Bone)
	{
		if (Moves.IsValidIndex(Source[Bone])) { Pose[Bone] = Moves[Source[Bone]]; }
		else { Pose[Bone] = Parents[Bone] == INDEX_NONE ? RestLocal[Bone] : RestLocal[Bone] * Pose[Parents[Bone]]; }
	}
	if (Chains.Num() && Pelvis != INDEX_NONE) { Swing(Robe, Body->GetComponentTransform(), DeltaSeconds * Body->GlobalAnimRateScale); }
}

void FArenaRobeNode::Swing(const UArenaRobeInstance& Robe, const FTransform& World, float DeltaSeconds)
{
	// Kalça döndükçe etek döner; kalça eğilince etek yine aşağı sarkar, ancak yere uzanınca gövdeyle yatar.
	const FTransform Hip = PelvisRest.Inverse() * Pose[Pelvis];
	FQuat Tilt, Yaw;
	Hip.GetRotation().ToSwingTwist(FVector::UpVector, Tilt, Yaw);
	const double Lean = FMath::RadiansToDegrees(Tilt.GetAngle() > UE_PI ? 2.0 * UE_PI - Tilt.GetAngle() : Tilt.GetAngle());
	const FQuat Hang = FQuat::Slerp(FQuat::Identity, Tilt, FMath::Lerp(0.35, 1.0, FMath::SmoothStep(45.0, 80.0, Lean))) * Yaw;
	TArray<FVector, TInlineAllocator<200>> Goal;
	Goal.SetNumUninitialized(Chains.Num() * Nodes);
	for (int32 Index = 0; Index < Chains.Num(); ++Index)
	{
		const FVector Top = Hip.TransformPosition(Chains[Index].Rest[0]);
		for (int32 Node = 0; Node < Nodes; ++Node) { Goal[Index * Nodes + Node] = World.TransformPosition(Top + Hang.RotateVector(Chains[Index].Rest[Node] - Chains[Index].Rest[0])); }
	}

	const auto Joint = [this, &World](const TCHAR* Name, const UArenaRobeInstance& From)
	{
		const int32 Bone = From.GetSkelMeshComponent()->GetSkeletalMeshAsset()->GetRefSkeleton().FindBoneIndex(Name);
		return Bone == INDEX_NONE ? World.GetLocation() : World.TransformPosition(Pose[Bone].GetLocation());
	};
	// Oturunca ya da çömelince önü dizlere serilir: uyluk boyunca gider, dizden sonra baldırla birlikte iner.
	const FVector Joints[6] = { Joint(TEXT("thigh_l"), Robe), Joint(TEXT("calf_l"), Robe), Joint(TEXT("foot_l"), Robe), Joint(TEXT("thigh_r"), Robe), Joint(TEXT("calf_r"), Robe), Joint(TEXT("foot_r"), Robe) };
	FVector Thigh[2], Shin[2];
	double Lift[2], Femur[2];
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const FVector Way = Joints[Side * 3 + 1] - Joints[Side * 3];
		Thigh[Side] = Way.GetSafeNormal();
		Shin[Side] = (Joints[Side * 3 + 2] - Joints[Side * 3 + 1]).GetSafeNormal();
		Femur[Side] = Way.Size();
		Lift[Side] = FMath::SmoothStep(0.35, 0.80, 1.0 + Thigh[Side].Z); // 50 dereceden sonra başlar, 75'te tamdır; koşan dizde devreye girmez
	}
	for (int32 Index = 0; Index < Chains.Num(); ++Index)
	{
		const FChain& Chain = Chains[Index];
		const double Left = FMath::SmoothStep(-9.0, 9.0, Chain.Rest[2].X);
		const double Follow = FMath::SmoothStep(-4.0, 8.0, Chain.Rest[2].Y - Waist) * FMath::Lerp(Lift[1], Lift[0], Left);
		if (Follow < 0.001) { continue; }
		const FVector Ahead = FMath::Lerp(Thigh[1], Thigh[0], Left).GetSafeNormal(), Down = FMath::Lerp(Shin[1], Shin[0], Left).GetSafeNormal(), Top = Goal[Index * Nodes];
		const double Flat = FMath::Max(0.0, FMath::Lerp(Femur[1], Femur[0], Left) + 10.0 - FVector::DotProduct(Top - FMath::Lerp(Joints[3], Joints[0], Left), Ahead));
		double Way = 0.0;
		for (int32 Node = 1; Node < Nodes; ++Node)
		{
			Way += Chain.Length[Node];
			FVector& Aim = Goal[Index * Nodes + Node];
			Aim = FMath::Lerp(Aim, Top + Ahead * FMath::Min(Way, Flat) + Down * FMath::Max(0.0, Way - Flat), Follow);
		}
	}

	FLeg Legs[4] = { { FVector::ZeroVector, FVector::ZeroVector, 12.5, 14.0 }, { FVector::ZeroVector, FVector::ZeroVector, 14.0, 9.5 }, { FVector::ZeroVector, FVector::ZeroVector, 12.5, 14.0 }, { FVector::ZeroVector, FVector::ZeroVector, 14.0, 9.5 } }; // şalvar dizde kemikten 12-15 cm taşar
	for (int32 Index = 0; Index < 4; ++Index) { Legs[Index].Ra += Index % 2 ? Robe.Pants : 0.0; Legs[Index].Rb += Robe.Pants * 0.5; } // kalça büyümez: etek kemerden düz iner
	constexpr int32 Webs = 5;
	FLeg Web[Webs]; // bacakların arasındaki ağ, son ikisi uyluğun ortasından dize şalvarın kabarığı
	const auto Walk = [this, &Robe, &Legs, &Web, &Joints](double Share) // bacağın ara adımdaki yeri: hızlı kalkan diz kumaşın içinden geçemez
	{
		for (int32 Index = 0; Index < 4; ++Index)
		{
			const int32 Top = Index + Index / 2;
			Legs[Index].A = FMath::Lerp(LastJoints[Top], Joints[Top], Share);
			Legs[Index].B = FMath::Lerp(LastJoints[Top + 1], Joints[Top + 1], Share);
		}
		for (int32 Index = 0; Index < 3; ++Index)
		{
			const double Side = 0.25 * (Index + 1);
			Web[Index].A = FMath::Lerp(Legs[0].A, Legs[2].A, Side);
			Web[Index].B = FMath::Lerp(Web[Index].A, FMath::Lerp(Legs[0].B, Legs[2].B, Side), 0.8);
			Web[Index].Ra = 13.0 + Robe.Pants;
			Web[Index].Rb = 9.0 + Robe.Pants;
		}
		for (int32 Side = 0; Side < 2; ++Side) { Web[3 + Side] = { FMath::Lerp(Legs[Side * 2].A, Legs[Side * 2].B, 0.35), Legs[Side * 2].B, 12.5 + Robe.Pants, 14.0 + Robe.Pants * 0.5 }; }
	};
	const double Floor = World.GetLocation().Z + 1.5;
	const FVector Seat = World.TransformPosition(Robe.SeatPlace);

	const FVector Hips = World.TransformPosition(Pose[Pelvis].GetLocation());
	const FVector Spine = World.TransformVector(FVector(0.0, 70.0, 0.0)), Below = FVector(0.0, 0.0, Robe.SaddleDrop);
	const FLeg Mount = { Hips - Below - Spine, Hips - Below + Spine, Robe.SaddleRadius, Robe.SaddleRadius };
	const bool bRiding = Robe.SaddleRadius > 0.0;
	if (bRiding) // kumaş belden dışa doğru gider, altındaki uylukların ve sırtın üstüne gergin ip gibi oturur, sonuncusunun dışından sarkar
	{
		TArray<FVector4, TInlineAllocator<64>> Balls; // yuvarlaklar küre dizisi olarak: yer ve yarıçap; önce bacaklar
		const auto Fill = [&Balls](const FVector& A, const FVector& B, double Ra, double Rb, int32 Count) { for (int32 Ball = 0; Ball <= Count; ++Ball) { const double Share = static_cast<double>(Ball) / Count; Balls.Emplace(FMath::Lerp(A, B, Share), FMath::Lerp(Ra, Rb, Share)); } };
		for (int32 Index = 0; Index < 4; ++Index) { Fill(Joints[Index + Index / 2], Joints[Index + Index / 2 + 1], Legs[Index].Ra, Legs[Index].Rb, 7); }
		const int32 Limbs = Balls.Num();
		Fill(Mount.A, Mount.B, Mount.Ra, Mount.Rb, 18);
		const FVector Core = World.TransformPosition(Hip.TransformPosition(FVector(0.0, Waist, PelvisRest.GetLocation().Z)));
		constexpr int32 Reach = 40; // 2 cm arayla
		for (int32 Index = 0; Index < Chains.Num(); ++Index)
		{
			const FChain& Chain = Chains[Index];
			FVector* const Aim = &Goal[Index * Nodes];
			const FVector Top = Aim[0], Way = (Top - Core).GetSafeNormal2D();
			FVector2D Line[Reach + 1]; // yolun köşeleri: belden uzaklık ve yükseklik
			int32 Count = 1;
			Line[0] = FVector2D(0.0, Top.Z);
			for (int32 Step = 1; Step <= Reach; ++Step)
			{
				const FVector At = Top + Way * (Step * 2.0);
				double High = -1.0e9;
				for (int32 Part = 0; Part < Balls.Num(); ++Part)
				{
					const FVector4& Ball = Balls[Part];
					const double Wide = FMath::Square(Ball.W + (Chain.bOuter ? 5.0 : 1.5 - Chain.Tuck) + (Part < Limbs ? Chain.bOuter ? 4.0 : 1.0 : 0.0)) - FMath::Square(At.X - Ball.X) - FMath::Square(At.Y - Ball.Y);
					if (Wide > 0.0) { High = FMath::Max(High, Ball.Z + FMath::Sqrt(Wide)); }
				}
				if (High < -1.0e8) { continue; }
				const FVector2D Next(Step * 2.0, High);
				while (Count > 1 && FVector2D::CrossProduct(Line[Count - 1] - Line[Count - 2], Next - Line[Count - 2]) >= 0.0) { --Count; }
				Line[Count++] = Next;
			}
			FVector2D At = Line[0];
			int32 Turn = 1;
			for (int32 Node = 1; Node < Nodes; ++Node)
			{
				double Left = Chain.Length[Node];
				while (Turn < Count && Left > 0.0)
				{
					const double Far = FVector2D::Distance(At, Line[Turn]);
					if (Far > Left) { At += (Line[Turn] - At) * (Left / Far); Left = 0.0; }
					else { At = Line[Turn++]; Left -= Far; }
				}
				At.Y -= Left;
				Aim[Node] = FVector(Top.X + Way.X * At.X, Top.Y + Way.Y * At.X, At.Y);
			}
		}
	}

	if (Jumps != Robe.GetJumps()) { Jumps = Robe.GetJumps(); bFresh = true; }
	if (bFresh || FVector::DistSquared(Goal[0], Chains[0].Place[0]) > FMath::Square(90.0))
	{
		for (int32 Index = 0; Index < Chains.Num(); ++Index) { for (int32 Node = 0; Node < Nodes; ++Node) { Chains[Index].Place[Node] = Chains[Index].Before[Node] = Goal[Index * Nodes + Node]; } }
		bFresh = false;
		LastHips = Hips;
		for (int32 Index = 0; Index < 6; ++Index) { LastJoints[Index] = Joints[Index]; }
	}
	const auto Outward = [&Legs, &Mount, bRiding](const FVector& P, const FVector& Else) // bacağa ya da sırta yaslanan kumaşın dışı, o yuvarlağın dışıdır
	{
		FVector Way = Else;
		double Best = 0.0;
		for (int32 Index = 0; bRiding && Index < 5; ++Index)
		{
			double Radius = 0.0;
			const FVector Off = FromAxis(P, Index < 4 ? Legs[Index] : Mount, Radius);
			const double Far = Off.Size(), Close = 1.0 - FMath::Clamp((Far - Radius) / 8.0, 0.0, 1.0);
			if (Far > 0.01 && Close > Best) { Best = Close; Way = FMath::Lerp(Else, Off / Far, Close).GetSafeNormal(); }
		}
		return Way;
	};
	const FVector Trip = Hips - LastHips;
	LastHips = Hips;
	const int32 Steps = FMath::Clamp(FMath::CeilToInt32(DeltaSeconds / StepTime), 1, 6);
	const double Time = FMath::Min(static_cast<double>(DeltaSeconds), Steps * StepTime) / Steps;
	if (Time < 1.0e-5) { return; }
	Breeze += Time * Steps;
	const FVector Wind = FVector(26.0 * FMath::Sin(Breeze * 0.9) + 14.0 * FMath::Sin(Breeze * 2.3 + 1.0), 20.0 * FMath::Sin(Breeze * 0.7 + 2.0), 0.0);
	TArray<FVector, TInlineAllocator<32>> Start;
	Start.SetNumUninitialized(Chains.Num());
	for (int32 Index = 0; Index < Chains.Num(); ++Index) { Start[Index] = Chains[Index].Place[0]; }

	const double Rate = Time / StepTime;
	const double Iron = Robe.Armour;
	const double Keep = FMath::Pow(0.974, Rate), HeavyKeep = FMath::Pow(FMath::Lerp(0.974, 0.925, Iron), Rate);
	const double Limits[2] = { Widest[0], FMath::Lerp(Widest[1], 0.88, Iron) }; // pullu etek en çok 28 derece açılır
	const int32 EdgeA = Iron > 0.0 ? Chains.IndexOfByPredicate([](const FChain& One) { return One.bOuter; }) : INDEX_NONE, EdgeB = Chains.Num() - 1; // pullu eteğin önündeki yırtmacın iki kenarı
	const double Slack = Iron * 2.8; // pulların bacaktan fazladan uzaklığı, cm: içteki kumaş dışa çıkmasın
	const FVector Ride = Trip * (Carried / Steps);
	constexpr double Pull[2][Nodes] = { { 0.0, 0.115, 0.055, 0.032, 0.021, 0.016 }, { 0.0, 0.090, 0.040, 0.022, 0.014, 0.010 } };
	constexpr double Stiff[Nodes] = { 0.0, 0.200, 0.120, 0.080, 0.060, 0.050 };
	for (int32 Step = 0; Step < Steps; ++Step)
	{
		const double Share = static_cast<double>(Step + 1) / Steps;
		Walk(Share);
		for (int32 Index = 0; Index < Chains.Num(); ++Index)
		{
			FChain& Chain = Chains[Index];
			Chain.Before[0] = Chain.Place[0];
			Chain.Place[0] = FMath::Lerp(Start[Index], Goal[Index * Nodes], Share);
			for (int32 Node = 1; Node < Nodes; ++Node)
			{
				const FVector Old = Chain.Place[Node] + Ride;
				const FVector Speed = ((Chain.Place[Node] - Chain.Before[Node]) * (Chain.bOuter ? HeavyKeep : Keep)).GetClampedToMaxSize(Fastest * Rate);
				FVector Now = Old + Speed + (Wind * (Chain.bOuter ? FMath::Lerp(1.6, 0.25, Iron) : 0.8) - FVector(0, 0, Gravity)) * (Time * Time);
				const double Draw = Chain.bOuter ? FMath::Lerp(Pull[1][Node], Stiff[Node], Iron) : Pull[0][Node];
				Now = FMath::Lerp(Now, Goal[Index * Nodes + Node], 1.0 - FMath::Pow(1.0 - Draw, bRiding ? Rate * 3.0 : Rate));
				const FVector Above = Chain.Place[Node - 1], Way = Now - Above, Down = (Goal[Index * Nodes + Node] - Goal[Index * Nodes + Node - 1]).GetSafeNormal();
				const double Far = Way.Size(), Fall = FVector::DotProduct(Way, Down), Limit = Limits[Chain.bOuter];
				if (Far > 0.1 && Fall < Far * Limit) { Now = Above + (Down * Limit + (Way - Down * Fall).GetSafeNormal() * FMath::Sqrt(1.0 - Limit * Limit)) * Far; } // şemsiye gibi açılmaz
				Chain.Before[Node] = Old;
				Chain.Place[Node] = Now;
				Chain.Shove[Node] = FVector::ZeroVector;
			}
		}
		for (int32 Turn = 0; Turn < 3; ++Turn)
		{
			FVector Middle[Nodes];
			int32 Inner = 0;
			for (FVector& One : Middle) { One = FVector::ZeroVector; }
			for (const FChain& Chain : Chains) { if (!Chain.bOuter) { ++Inner; for (int32 Node = 0; Node < Nodes; ++Node) { Middle[Node] += Chain.Place[Node]; } } }
			for (FVector& One : Middle) { One /= FMath::Max(1, Inner); }
			for (FChain& Chain : Chains)
			{
				if (Chain.Next == INDEX_NONE) { continue; }
				FChain& Side = Chains[Chain.Next];
				for (int32 Node = 1; Node < Nodes; ++Node) // kumaş enine az esner, büzülünce katlanır
				{
					const FVector Across = Side.Place[Node] - Chain.Place[Node];
					const double Far = Across.Size(), Want = FMath::Clamp(Far, Chain.Reach[Node] * 0.55, Chain.Reach[Node] * (Chain.bOuter ? FMath::Lerp(1.2 + 0.08 * Node, 1.08, Iron) : 1.2 + 0.08 * Node)); // uçta yırtmaç gibi açılır
					if (Far > 0.1 && Far != Want) { const FVector Fix = Across * ((Far - Want) / Far * 0.45); Chain.Place[Node] += Fix; Side.Place[Node] -= Fix; }
				}
			}
			for (int32 Node = 1; EdgeA != INDEX_NONE && Node < Nodes; ++Node) // yırtmaç adımla açılır ama ağır etek yanlara kaçmaz
			{
				const FVector Across = Chains[EdgeB].Place[Node] - Chains[EdgeA].Place[Node];
				const double Far = Across.Size(), Most = FVector::Dist(Chains[EdgeB].Rest[Node], Chains[EdgeA].Rest[Node]) + (1.0 + 1.6 * Node) / Iron;
				if (Far > Most) { const FVector Fix = Across * ((Far - Most) / Far * 0.45); Chains[EdgeA].Place[Node] += Fix; Chains[EdgeB].Place[Node] -= Fix; }
			}
			for (FChain& Chain : Chains)
			{
				if (!Chain.bOuter || Chain.InnerA == INDEX_NONE) { continue; }
				for (int32 Node = 1; Node < Nodes; ++Node) // cübbe entarinin dışında kalır
				{
					const FVector Under = FMath::Lerp(Chains[Chain.InnerA].Place[Node], Chains[Chain.InnerB].Place[Node], Chain.InnerShare);
					const FVector Out = Outward(Under, (Under - Middle[Node]).GetSafeNormal());
					const double Lack = (bRiding ? Chain.Apart : Chain.Gap)[Node] + Slack * 0.5 - FVector::DotProduct(Chain.Place[Node] - Under, Out);
					if (Lack > 0.0) { Chain.Place[Node] += Out * Lack; Chain.Shove[Node] += Out * Lack; }
				}
			}
			const auto Press = [&Robe, &Legs, &Web, &Mount, bRiding, Slack](const FVector& P, const FChain& Chain)
			{
				FVector Now = P;
				for (const FLeg& Leg : Legs) { PushOut(Now, Leg, !bRiding ? Chain.bOuter ? Slack : -Slack * 0.3 : Chain.bOuter ? 7.0 : 1.5 - Chain.Tuck); }
				for (int32 Index = 0; Robe.Pants > 0.0 && Index < Webs; ++Index) { PushOut(Now, Web[Index], Chain.bOuter ? Slack : 0.0); }
				if (bRiding) { PushOut(Now, Mount, Chain.bOuter ? 3.0 : -Chain.Tuck); }
				return Now - P;
			};
			const auto Move = [](FChain& One, int32 Node, const FVector& Fix) { One.Place[Node] += Fix; One.Shove[Node] += Fix; };
			for (FChain& Chain : Chains) // zincirlerin arasındaki kumaş da bacağın dışında kalır
			{
				if (Chain.Next == INDEX_NONE) { continue; }
				FChain& Side = Chains[Chain.Next];
				for (int32 Node = 1; Node < Nodes; ++Node)
				{
					for (const double Part : { 0.5, 0.25, 0.75 })
					{
						const FVector Fix = Press(FMath::Lerp(Chain.Place[Node], Side.Place[Node], Part), Chain);
						if (Fix.IsZero()) { continue; }
						const double Whole = Part * Part + (1.0 - Part) * (1.0 - Part);
						Move(Chain, Node, Fix * ((1.0 - Part) / Whole));
						Move(Side, Node, Fix * (Part / Whole));
					}
				}
			}
			for (FChain& Chain : Chains)
			{
				for (int32 Node = 1; Node < Nodes; ++Node)
				{
					FVector& P = Chain.Place[Node];
					const FVector Above = Chain.Place[Node - 1];
					const FVector Along = P - Above;
					const double Long = Along.Size();
					if (Long > Chain.Length[Node] || Long < Chain.Length[Node] * 0.80) { P = Above + Along * (FMath::Clamp(Long, Chain.Length[Node] * 0.80, Chain.Length[Node]) / FMath::Max(0.1, Long)); }
					Move(Chain, Node, Press((P + Above) * 0.5, Chain)); // iki düğümün arası: diz ucu. Bacak boydan önce gelir, kumaş gerekirse biraz esner
					Move(Chain, Node, Press(P, Chain));
					const FVector Free = P;
					if (Robe.SeatRadius > 0.0 && P.Z < Seat.Z + Robe.SeatHeight)
					{
						const FVector Off(P.X - Seat.X, P.Y - Seat.Y, 0.0);
						const double Far = Off.Size(), Radius = Robe.SeatRadius + (Chain.bOuter ? 2.5 : 1.0);
						if (Far < Radius && Far > 0.01) { P.X = Seat.X + Off.X * Radius / Far; P.Y = Seat.Y + Off.Y * Radius / Far; }
						Chain.Shove[Node] += P - Free;
					}
					P.Z = FMath::Max(P.Z, Floor + (Chain.bOuter ? 0.8 : 0.0));
				}
			}
		}
		for (FChain& Chain : Chains) { for (int32 Node = 1; Node < Nodes; ++Node) { Chain.Before[Node] += Chain.Shove[Node] * (1.0 - Bounce); } } // itilen kumaş fırlamaz
	}

	for (int32 Index = 0; Index < 6; ++Index) { LastJoints[Index] = Joints[Index]; }

	const auto Local = [&World](const FVector& P) { return World.InverseTransformPosition(P); };
	for (const FChain& Chain : Chains)
	{
		const FChain& Left = Chains[Chain.Prev == INDEX_NONE ? &Chain - Chains.GetData() : Chain.Prev];
		const FChain& Right = Chains[Chain.Next == INDEX_NONE ? &Chain - Chains.GetData() : Chain.Next];
		for (int32 Node = 0; Node < Nodes; ++Node)
		{
			const int32 Low = FMath::Min(Node + 1, Nodes - 1), High = Low - 1;
			const FVector DownRest = Chain.Rest[Low] - Chain.Rest[High], SideRest = Right.Rest[High] + Right.Rest[Low] - Left.Rest[High] - Left.Rest[Low];
			const FVector DownNow = Local(Chain.Place[Low]) - Local(Chain.Place[High]), SideNow = Local(Right.Place[High]) + Local(Right.Place[Low]) - Local(Left.Place[High]) - Local(Left.Place[Low]);
			const FQuat Turn = Basis(DownNow, SideNow) * Basis(DownRest, SideRest).Inverse();
			Pose[Chain.Bone[Node]] = FTransform(Turn * Chain.RestTurn[Node], Local(Chain.Place[Node]));
		}
	}
}

void FArenaRobeNode::Evaluate_AnyThread(FPoseContext& Output)
{
	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	for (const FCompactPoseBoneIndex Bone : Output.Pose.ForEachBoneIndex())
	{
		const int32 Mesh = Bones.MakeMeshPoseIndex(Bone).GetInt();
		if (!Pose.IsValidIndex(Mesh)) { continue; }
		const FCompactPoseBoneIndex Parent = Bones.GetParentBoneIndex(Bone);
		Output.Pose[Bone] = Parent.GetInt() == INDEX_NONE ? Pose[Mesh] : Pose[Mesh].GetRelativeTransform(Pose[Bones.MakeMeshPoseIndex(Parent).GetInt()]);
		Output.Pose[Bone].NormalizeRotation();
	}
}

void FArenaRobeNode::GatherDebugData(FNodeDebugData& DebugData)
{
	DebugData.AddDebugItem(FString::Printf(TEXT("Arena etek: %d zincir"), Chains.Num()));
}

void FArenaRobeProxy::PreUpdate(UAnimInstance* Instance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(Instance, DeltaSeconds);
	Robe.Read(*CastChecked<UArenaRobeInstance>(Instance), DeltaSeconds);
}
