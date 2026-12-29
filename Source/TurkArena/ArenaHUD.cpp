#include "ArenaHUD.h"
#include "ArenaAssets.h"
#include "ArenaGameMode.h"
#include "ArenaOptions.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Font.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Fonts/FontMeasure.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "Misc/App.h"
#include "Rendering/SlateRenderer.h"
#include "UObject/ConstructorHelpers.h"

/** Atlastaki yazı türleri; Sprite: yazı olmayan parça. */
enum class EArenaWord : uint8 { Sprite, Logo, Link, Hero, Title, Banner, Role, Skill, Value, Pill, PillInk, Card, Callout, Stat, Head, Key, Note };

namespace
{
const FLinearColor Cream(1.f, 0.896f, 0.716f);
const FLinearColor Dim(1.f, 0.855f, 0.645f, 0.66f);
const FLinearColor Gold(0.815f, 0.539f, 0.195f);
const FLinearColor Teal(0.159f, 0.745f, 0.644f);
const FLinearColor Night(0.0052f, 0.0021f, 0.0012f);

struct FWord { const TCHAR* Text; EArenaWord Kind; int16 X, Y, W, H, MenuLeft, Up, Wide, Edge; };
const FWord Words[] = {
#include "ArenaWords.inl"
};

const FWord* Find(EArenaWord Kind, const FString& Text)
{
	for (const FWord& One : Words) { if (One.Kind == Kind && FCString::Strcmp(One.Text, *Text) == 0) { return &One; } }
	return nullptr;
}

FLinearColor Fade(const FLinearColor& Color, float Alpha) { return FLinearColor(Color.R, Color.G, Color.B, Color.A * Alpha); }
FLinearColor Glow(float Power) { return FLinearColor(Power, Power, Power, 1.f); }
FLinearColor Mix(const FLinearColor& A, const FLinearColor& B, float Part) { return FLinearColor(A.R + (B.R - A.R) * Part, A.G + (B.G - A.G) * Part, A.B + (B.B - A.B) * Part, A.A + (B.A - A.A) * Part); }

// Becerilerin ne yaptığı, Arena::Roster() sırasıyla: S1, S2, Special. Kurallar Combat/ArenaCombat.cpp içindedir.
const TCHAR* const SkillNotes[][3] = {
	{ TEXT("Uzaktan taş atar"), TEXT("Dönerek üç kez vurur"), TEXT("Rakibin özel hareketini taklit eder") },
	{ TEXT("Vuruşu karşılar, yavru kazan fırlatır"), TEXT("Ses halkası yakındakini sersemletir"), TEXT("Üç dalga yayar, rakibi yavaşlatır") },
	{ TEXT("Vuruşu karşılar, sersemletir"), TEXT("Atılıp kalkanla çarpar"), TEXT("Atı rakibi önüne katar") },
	{ TEXT("Uzaktaki rakibi kendine çeker"), TEXT("Dönerek üç kez vurur"), TEXT("Rakibin üstüne ok yağdırır") },
	{ TEXT("Uzaktan hızlı kurşun"), TEXT("İleri atılıp iki kez biçer"), TEXT("Çok güçlü tek tokat") } };

const Arena::FMoveDef& SkillOf(const Arena::FFighterDef& Def, int32 Index) { return Index == 0 ? Def.S1 : Index == 1 ? Def.S2 : Def.Special; }
const TCHAR* SkillKey(int32 Index, int32 Hand)
{
	const TCHAR* const Names[5][3] = { { TEXT("U"), TEXT("O"), TEXT("I") }, { TEXT("LB"), TEXT("RB"), TEXT("B") }, { TEXT("Q"), TEXT("E"), TEXT("R") }, { TEXT("Q"), TEXT("E"), TEXT("R") }, { TEXT("U"), TEXT("O"), TEXT("I") } };
	return Names[Hand][Index];
}

constexpr float MenuLeft = 132.f; // menünün sol kenarı
}

AArenaHUD::AArenaHUD()
{
	static ConstructorHelpers::FObjectFinder<UFont> FontAsset(TEXT("/Engine/EngineFonts/Roboto.Roboto"));
	Roboto = FontAsset.Object;
}

// ---------- çizim araçları

void AArenaHUD::Tile(float X, float Y, float Wide, float High, float U, float V, float UWide, float VHigh, const FLinearColor& Tint, bool bAdd)
{
	if (!Atlas || Wide * K < 0.02f || High * K < 0.02f || Tint.A <= 0.004f) { return; }
	const float Across = 1.f / Atlas->GetSizeX(), Down = 1.f / Atlas->GetSizeY();
	DrawTexture(Atlas, X * K, Y * K, Wide * K, High * K, U * Across, V * Down, UWide * Across, VHigh * Down, Tint, bAdd ? BLEND_Additive : BLEND_Translucent);
}

void AArenaHUD::Box(float X, float Y, float Wide, float High, const FLinearColor& Color) { DrawRect(Color, X * K, Y * K, Wide * K, High * K); }

float AArenaHUD::Say(const FString& Text, EArenaWord Kind, float X, float Y, const FLinearColor& Color, float Align, float Size, float Room)
{
	const FWord* One = Find(Kind, Text);
	if (!One) { Lacking = Text; }
	if (!One || !Atlas) { Number(Text, X, Y - 32.f * Size, 38.f * Size, Color, Align); return 20.f * Text.Len() * Size; }
	const float Fit = Room > 0.f && One->Wide * Size > Room ? Room / One->Wide : Size;
	const auto Snap = [this](float Value) { return static_cast<float>(FMath::RoundToInt32(Value * K)) / K; }; // harfler ekran pikseline otursun
	Tile(Snap(X - One->Wide * Fit * Align + One->MenuLeft * Fit), Snap(Y + One->Up * Fit), One->W * Fit, One->H * Fit, One->X, One->Y, One->W, One->H, Color, false);
	return One->Wide * Fit;
}

void AArenaHUD::Sprite(const FString& Name, float X, float Y, float Wide, float High, const FLinearColor& Tint, bool bAdd, bool bMirror)
{
	const FWord* One = Find(EArenaWord::Sprite, Name);
	if (!One) { Lacking = Name; return; }
	const float Out = -One->MenuLeft, BodyW = One->W - 2.f * Out, BodyH = One->H - 2.f * Out;
	if (Wide <= 0.f) { Wide = BodyW; }
	if (High <= 0.f) { High = BodyH; }
	if (One->Edge < 0) { Tile(X, Y, Wide, High, One->X + Out, One->Y + Out, BodyW, BodyH, Tint, bAdd); return; } // karartma: payı çizilmez
	if (One->Edge == 0)
	{
		const float Sx = Wide / BodyW, Sy = High / BodyH;
		Tile(X - Out * Sx, Y - Out * Sy, One->W * Sx, One->H * Sy, One->X, One->Y, One->W, One->H, Tint, bAdd);
		return;
	}
	// Dokuz parça: köşeler kendi boyunda kalır, aradakiler uzar. Çok kısa çubukta köşeler daralır.
	const float EdgeX = FMath::Min<float>(One->Edge, BodyW * 0.5f), EdgeY = FMath::Min<float>(One->Edge, BodyH * 0.5f);
	const float Fit = FMath::Min(1.f, High / (2.f * EdgeY)), Pad = Out * Fit, Cx = FMath::Min(EdgeX * Fit, Wide * 0.5f) + Pad, Cy = EdgeY * Fit + Pad, Ux = EdgeX + Out, Uy = EdgeY + Out;
	const float Xs[] = { X - Pad, X - Pad + Cx, X + Wide + Pad - Cx }, Ws[] = { Cx, Wide + 2.f * (Pad - Cx), Cx }, Us[] = { 0.f, Ux, One->W - Ux }, UWs[] = { Ux, One->W - 2.f * Ux, Ux };
	const float Ys[] = { Y - Pad, Y - Pad + Cy, Y + High + Pad - Cy }, Hs[] = { Cy, High + 2.f * (Pad - Cy), Cy }, Vs[] = { 0.f, Uy, One->H - Uy }, VHs[] = { Uy, One->H - 2.f * Uy, Uy };
	for (int32 Down = 0; Down < 3; ++Down)
	{
		for (int32 Over = 0; Over < 3; ++Over)
		{
			if (bMirror) { Tile(2.f * X + Wide - Xs[Over] - Ws[Over], Ys[Down], Ws[Over], Hs[Down], One->X + Us[Over] + UWs[Over], One->Y + Vs[Down], -UWs[Over], VHs[Down], Tint, bAdd); }
			else { Tile(Xs[Over], Ys[Down], Ws[Over], Hs[Down], One->X + Us[Over], One->Y + Vs[Down], UWs[Over], VHs[Down], Tint, bAdd); }
		}
	}
}

void AArenaHUD::Number(const FString& Text, float X, float Y, float Size, const FLinearColor& Color, float Align)
{
	const FSlateFontInfo Font(Roboto.Get(), FMath::Max(8, FMath::RoundToInt32(Size * K * 0.75f)), FName(TEXT("Regular")));
	const float Wide = static_cast<float>(FSlateApplication::Get().GetRenderer()->GetFontMeasureService()->Measure(Text, Font).X);
	FCanvasTextItem Item(FVector2D(X * K - Wide * Align, Y * K), FText::FromString(Text), Font, Color);
	Item.EnableShadow(FLinearColor(0.f, 0.f, 0.f, 0.7f), FVector2D(0.0, 2.0 * K));
	Canvas->DrawItem(Item);
}

void AArenaHUD::Bar(float X, float Y, float Wide, float Share, const TCHAR* Fill, bool bThick, float Late, bool bMirror)
{
	const float High = bThick ? 18.f : 6.f, Top = Y - High * 0.5f;
	const auto Pour = [&](const TCHAR* Name, float Part)
	{
		if (Part <= 0.f) { return; }
		const float Long = FMath::Max(High, Wide * FMath::Min(1.f, Part));
		Sprite(FString(bThick ? TEXT("Kalin") : TEXT("Ince")) + Name, bMirror ? X + Wide - Long : X, Top, Long, High, FLinearColor::White, false, bMirror);
	};
	if (bThick) { Sprite(TEXT("Kanal"), X - 3.f, Top - 3.f, Wide + 6.f, High + 6.f, FLinearColor(0.01f, 0.004f, 0.002f, 0.62f)); }
	else { Box(X, Y - 2.f, Wide, 4.f, FLinearColor(1.f, 0.855f, 0.645f, 0.22f)); }
	if (Late > Share) { Pour(TEXT("Krem"), Late); }
	Pour(Fill, Share);
	if (Share > 0.f && !bThick) { Sprite(TEXT("Nokta"), (bMirror ? X + Wide * (1.f - Share) : X + Wide * Share) - 6.f, Y - 6.f); }
}

float AArenaHUD::KeyCap(const FString& Key, float X, float Y, float High, float Lit, float Alpha)
{
	const FWord* One = Find(EArenaWord::Key, Key);
	const float Fit = High / 68.f, Wide = FMath::Max(High, One ? (One->Wide + 40.f) * Fit : 0.f);
	if (Lit < 0.98f) { Sprite(TEXT("Tus"), X, Y, Wide, High, FLinearColor(1.f, 1.f, 1.f, Alpha)); }
	if (Lit > 0.02f) { Sprite(TEXT("TusAltin"), X, Y, Wide, High, FLinearColor(1.f, 1.f, 1.f, Alpha * Lit)); }
	Say(Key, EArenaWord::Key, X + Wide * 0.5f, Y + 47.f * Fit, Fade(Cream, Alpha), 0.5f, Fit);
	return Wide;
}

void AArenaHUD::Line(float X, float Y, float Wide, const FLinearColor& Color, bool bCentre) { Sprite(bCentre ? TEXT("CizgiOrta") : TEXT("Cizgi"), X, Y, Wide, 2.f, Color); }

bool AArenaHUD::Spot(int32 Row, int32 Item, float X, float Y, float Wide, float High)
{
	const FSpot One = { X * K, Y * K, Wide * K, High * K, Row, Item };
	Spots.Add(One);
	return MouseX >= One.X && MouseX < One.X + One.W && MouseY >= One.Y && MouseY < One.Y + One.H;
}

bool AArenaHUD::SpotAt(float X, float Y, int32& OutRow, int32& OutItem) const
{
	for (const FSpot& One : Spots)
	{
		if (X >= One.X && X < One.X + One.W && Y >= One.Y && Y < One.Y + One.H) { OutRow = One.Row; OutItem = One.Item; return true; }
	}
	return false;
}

float AArenaHUD::Warm(int32 Kind, int32 Row, int32 Item, bool bOn)
{
	float& Heat = Heats.FindOrAdd(PageKey * 4096 + Kind * 1024 + Row * 32 + Item);
	Heat = FMath::FInterpTo(Heat, bOn ? 1.f : 0.f, static_cast<float>(FApp::GetDeltaTime()), 14.f); // duraklatmada oyunun saati durur, tuşlar durmaz
	return Heat;
}

void AArenaHUD::DrawHUD()
{
	Super::DrawHUD();
	const AArenaGameMode* Mode = GetWorld()->GetAuthGameMode<AArenaGameMode>();
	if (!Mode || !Canvas) { return; }
	if (!bAsked) { bAsked = true; Atlas = LoadArena<UTexture2D>(TEXT("Ui"), TEXT("T_Arayuz")); }
	K = FMath::Min(Canvas->ClipY / 1600.f, Canvas->ClipX / 2560.f); // dar pencerede yazılar taşmaz
	W = Canvas->ClipX / K;
	H = Canvas->ClipY / K;
	Up = H - 1600.f;
	Spots.Reset();
	MouseX = MouseY = -1.f;
	bPress = false;
	Clock += static_cast<float>(FApp::GetDeltaTime());
	PageKey = static_cast<int32>(Mode->Stage) * 8 + (Mode->bPaused ? 4 : 0) + static_cast<int32>(Mode->Page);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (Mode->InMenu() && PC) { PC->GetMousePosition(MouseX, MouseY); bPress = PC->IsInputKeyDown(EKeys::LeftMouseButton); }

	if (Mode->InCut()) { Box(0.f, 0.f, W, H, FLinearColor::Black); }
	else if (Mode->Stage == EArenaStage::Intro && Mode->Introducing >= 0) { DrawTitle(*Mode); }
	else if (Mode->Stage != EArenaStage::Menu && !Mode->bPaused) { DrawFight(*Mode); }
	if (Mode->Stage == EArenaStage::Menu || Mode->bPaused)
	{
		if (Mode->Page == EArenaPage::Options) { DrawOptions(*Mode); }
		else if (Mode->Page == EArenaPage::Moves) { DrawMoves(*Mode); }
		else if (Mode->bPaused) { DrawPause(*Mode); }
		else { DrawHome(*Mode); }
	}
	FrameTime = FMath::Lerp(FrameTime, static_cast<float>(FApp::GetDeltaTime()), 0.05f);
	if (ArenaOptions::ShowRate()) { Number(FString::Printf(TEXT("%d kare/sn"), FMath::RoundToInt32(1.f / FMath::Max(0.001f, FrameTime))), W - 22.f, H - 42.f, 28.f, Teal, 1.f); }
}

// ---------- menü parçaları

// Yuvarlak düğme: seçili olan altın ışık, bekleyen buzlu cam. Basınca içeri çöker.
void AArenaHUD::Pill(int32 Row, int32 Item, const FString& Text, float X, float Y, float Wide, bool bOn, bool bCentre)
{
	const bool bOver = Spot(Row, Item, X, Y, Wide, 84.f);
	const float Lit = Warm(0, Row, Item, bOn), Heat = Warm(1, Row, Item, bOver), Drop = bOver && bPress ? 3.f : 0.f, Pen = bCentre ? X + Wide * 0.5f : X + 46.f, Align = bCentre ? 0.5f : 0.f;
	if (Lit < 0.98f) { Sprite(TEXT("Cam"), X, Y + Drop, Wide, 84.f, FLinearColor(1.f, 1.f, 1.f, 1.f - Lit)); }
	if (Lit > 0.02f) { Sprite(TEXT("CamAltin"), X, Y + Drop, Wide, 84.f, FLinearColor(1.f, 1.f, 1.f, Lit)); }
	if (Heat > 0.02f) { Sprite(TEXT("CamAltin"), X, Y + Drop, Wide, 84.f, Glow(0.10f * Heat), true); }
	Say(Text, EArenaWord::Pill, Pen, Y + Drop + 55.f, Fade(Cream, 1.f - Lit), Align);
	Say(Text, EArenaWord::PillInk, Pen, Y + Drop + 55.f, FLinearColor(1.f, 1.f, 1.f, Lit), Align);
}

void AArenaHUD::Picker(const AArenaGameMode& Mode, const FArenaRow& One, int32 Row, float From, float To, float Middle, float Y)
{
	const int32 Count = One.Items.Num();
	const float Here = Warm(0, Row, 0, Mode.Row == Row);
	Say(One.Items[One.Value], EArenaWord::Value, Middle, Y + 6.f, Cream, 0.5f, 1.f, To - From - 70.f);
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const float X = Side == 0 ? From : To - 12.f;
		const bool bOver = Spot(Row, (One.Value + (Side == 0 ? Count - 1 : 1)) % Count, X - 20.f, Y - 36.f, 52.f, 56.f);
		const float Heat = Warm(1, Row, 30 + Side, bOver), Push = (Side == 0 ? -1.f : 1.f) * (bOver && bPress ? 7.f : 4.f * Heat);
		Sprite(Side == 0 ? TEXT("OkSol") : TEXT("OkSag"), X + Push, Y - 21.f, 0.f, 0.f, Mix(Gold, Cream, FMath::Max(Heat, Here * (0.45f + 0.25f * FMath::Sin(Clock * 4.f)))));
	}
	for (int32 Item = 0; Item < Count; ++Item)
	{
		const float X = Middle + (Item - (Count - 1) * 0.5f) * 24.f;
		const bool bOver = Spot(Row, Item, X - 12.f, Y + 21.f, 24.f, 26.f);
		const float Lit = Warm(1, Row, Item, One.Value == Item), Heat = Warm(2, Row, Item, bOver), Size = 8.f + 2.f * Lit + 3.f * Heat;
		Sprite(TEXT("Nokta"), X - Size * 0.5f, Y + 34.f - Size * 0.5f, Size, Size, Mix(FLinearColor(1.f, 0.855f, 0.645f, 0.3f + 0.4f * Heat), Gold, Lit));
	}
}

// Kahraman kartları: bekleyenler gri, seçilen büyür, parlar ve altı çizilir.
void AArenaHUD::Cards(const AArenaGameMode& Mode, const FArenaRow& One, int32 Row, float X)
{
	const FLinearColor Mark = One.Kind == EArenaRow::Hero ? Gold : Teal;
	const float Floor = Up + 1470.f, Wide = 146.f, Here = Warm(3, Row, 0, Mode.Row == Row);
	Say(One.Title, EArenaWord::Head, X + 2.f, Up + 1206.f, Mark);
	for (int32 Item = 0; Item < One.Items.Num(); ++Item)
	{
		const float At = X + Item * 160.f;
		const FString Id = UTF8_TO_TCHAR(Arena::Roster()[Item].Id);
		const bool bOn = One.Value == Item, bOver = Spot(Row, Item, At, Floor - 236.f, Wide, 236.f);
		const float Lit = Warm(0, Row, Item, bOn), Heat = Warm(1, Row, Item, bOver && !bOn), High = 206.f + 30.f * Lit + 8.f * Heat, Top = Floor - High;
		if (Lit < 0.98f) { Sprite(TEXT("Sonuk_") + Id, At, Top, Wide, High); Sprite(TEXT("Yuz_") + Id, At, Top, Wide, High, FLinearColor(1.f, 1.f, 1.f, 0.55f * Heat)); }
		if (Lit > 0.02f) { Sprite(TEXT("Yuz_") + Id, At, Top, Wide, High, FLinearColor(1.f, 1.f, 1.f, Lit)); }
		if (Lit < 0.98f) { Sprite(TEXT("InceCerceve"), At, Top, Wide, High, FLinearColor(1.f, 0.855f, 0.645f, (0.26f + 0.5f * Heat) * (1.f - Lit))); }
		if (Lit > 0.02f) { Sprite(TEXT("Cerceve"), At, Top, Wide, High, Fade(Mark, Lit * (1.f - 0.16f * Here * (1.f + FMath::Sin(Clock * 3.2f))))); Box(At + 28.f, Floor + 16.f, Wide - 56.f, 4.f, Fade(Mark, Lit)); }
		Say(One.Items[Item], EArenaWord::Card, At + Wide * 0.5f, Up + 1454.f, Mix(Dim, Cream, FMath::Max(Lit, Heat)), 0.5f);
	}
}

void AArenaHUD::Skills(const AArenaGameMode& Mode, float X, float Y, float Step, bool bCost)
{
	const Arena::FFighterDef& Def = *Mode.Match.F[0].Def;
	for (int32 Index = 0; Index < 3; ++Index)
	{
		const Arena::FMoveDef& Skill = SkillOf(Def, Index);
		const float Top = Y + Index * Step;
		KeyCap(SkillKey(Index, Mode.Hand()), X - 2.f, Top, 68.f);
		const float Wide = Say(UTF8_TO_TCHAR(Skill.Name), EArenaWord::Skill, X + 94.f, Top + 30.f, Cream);
		if (bCost) { Say(FString::Printf(TEXT("%d takat"), FMath::RoundToInt32(Skill.Cost)), EArenaWord::Note, X + 94.f + Wide + 26.f, Top + 29.f, Teal); }
		if (Mode.Player < static_cast<int32>(UE_ARRAY_COUNT(SkillNotes))) { Say(SkillNotes[Mode.Player][Index], EArenaWord::Note, X + 94.f, Top + 64.f, Dim); }
	}
}

// Sinema düzeni: kahraman bütün ekrandadır; kimliği solda, seçimler altta, ustalık ile arena sağda durur. Ölçüler Art/Menu/sinema.html'den.
void AArenaHUD::DrawHome(const AArenaGameMode& Mode)
{
	Sprite(TEXT("GolgeYan"), 0.f, 0.f, 1500.f, H);
	Sprite(TEXT("GolgeAlt"), 0.f, Up + 860.f, W, 740.f);
	Sprite(TEXT("GolgeUst"), 0.f, 0.f, W, 260.f);
	Sprite(TEXT("Amblem"), MenuLeft - 2.f, 94.f, 0.f, 0.f, Gold);
	Say(TEXT("TÜRK ARENA"), EArenaWord::Logo, MenuLeft + 68.f, 135.f, Cream);

	const Arena::FFighterDef& Def = *Mode.Match.F[0].Def;
	Say(UTF8_TO_TCHAR(Def.Name), EArenaWord::Hero, MenuLeft - 6.f, Up + 570.f, FLinearColor::White);
	Line(MenuLeft + 4.f, Up + 634.f, 1006.f, Fade(Gold, 0.8f));
	Sprite(TEXT("Yildiz"), MenuLeft - 7.f, Up + 624.f, 22.f, 22.f, Gold);
	Say(UTF8_TO_TCHAR(Def.Role), EArenaWord::Role, MenuLeft + 4.f, Up + 702.f, Cream);
	double MostHp = 1, MostSpeed = 1;
	for (const Arena::FFighterDef& One : Arena::Roster()) { MostHp = FMath::Max(MostHp, One.Hp); MostSpeed = FMath::Max(MostSpeed, One.Speed); }
	const float Shares[] = { static_cast<float>(Def.Hp / MostHp) * 0.97f, static_cast<float>(Def.Speed / MostSpeed) * 0.97f }; // en güçlüsü de çubuğun ucuna dayanmaz
	for (int32 Index = 0; Index < 2; ++Index)
	{
		const float Y = Up + 768.f + 48.f * Index;
		Say(Index == 0 ? TEXT("Can") : TEXT("Hız"), EArenaWord::Stat, MenuLeft + 4.f, Y + 9.f, Dim);
		float& Shown = Heats.FindOrAdd(-1 - Index); // kahraman değişince çubuk yeni değere kayar
		Shown = FMath::FInterpTo(Shown, Shares[Index], static_cast<float>(FApp::GetDeltaTime()), 9.f);
		Bar(MenuLeft + 90.f, Y, 560.f, Shown, Index == 0 ? TEXT("Kirmizi") : TEXT("Turkuaz"));
	}
	Skills(Mode, MenuLeft + 4.f, Up + 872.f, 92.f, false);

	const TArray<FArenaRow> Lines = Mode.Rows();
	const float Right = W - 660.f;
	for (int32 Row = 0; Row < Lines.Num(); ++Row)
	{
		const FArenaRow& One = Lines[Row];
		const bool bHere = Mode.Row == Row;
		switch (One.Kind)
		{
		case EArenaRow::Hero: Cards(Mode, One, Row, MenuLeft); break;
		case EArenaRow::Rival: Cards(Mode, One, Row, MenuLeft + 880.f); break;
		case EArenaRow::Level:
		case EArenaRow::Place:
		{
			const float Y = Up + (One.Kind == EArenaRow::Level ? 1206.f : 1310.f);
			Say(One.Title, EArenaWord::Head, Right, Y, Mix(Gold, Cream, 0.6f * Warm(3, Row, 0, bHere)));
			Picker(Mode, One, Row, Right + 176.f, Right + 516.f, Right + 324.f, Y);
			break;
		}
		case EArenaRow::Start:
		{
			const bool bOver = Spot(Row, 0, Right, Up + 1372.f, 528.f, 118.f);
			const float Heat = Warm(1, Row, 0, bOver || bHere), Y = Up + 1372.f + (bOver && bPress ? 4.f : 0.f);
			Sprite(TEXT("Baslat"), Right, Y);
			Sprite(TEXT("Baslat"), Right, Y, 0.f, 0.f, Glow(0.16f * Heat), true);
			break;
		}
		default: // sağ üstteki sade yazılar, sağdan sola
		{
			float X = W - MenuLeft;
			for (int32 Item = One.Items.Num() - 1; Item >= 0; --Item)
			{
				const FWord* Word = Find(EArenaWord::Link, One.Items[Item]);
				const float Wide = Word ? Word->Wide : 160.f;
				X -= Wide;
				const float Lit = Warm(1, Row, Item, Spot(Row, Item, X - 26.f, 84.f, Wide + 52.f, 78.f) || (bHere && Mode.Button == Item));
				Say(One.Items[Item], EArenaWord::Link, X, 133.f, Mix(Dim, Cream, Lit));
				if (Lit > 0.02f) { Box(X + Wide * 0.5f * (1.f - Lit), 152.f, Wide * Lit, 3.f, Fade(Gold, Lit)); }
				X -= 74.f;
			}
			break;
		}
		}
	}
	Box(MenuLeft + 824.f, Up + 1262.f, 2.f, 206.f, FLinearColor(1.f, 0.855f, 0.645f, 0.25f));
}

float AArenaHUD::Sheet(const TCHAR* Title, float High)
{
	const float Top = FMath::Max(90.f, (H - High) * 0.5f);
	Box(0.f, 0.f, W, H, Fade(Night, 0.62f));
	Sprite(TEXT("GolgeYan"), 0.f, 0.f, W, H);
	Say(Title, EArenaWord::Title, MenuLeft - 4.f, Top + 120.f, FLinearColor::White);
	Line(MenuLeft + 4.f, Top + 176.f, 1006.f, Fade(Gold, 0.8f));
	Sprite(TEXT("Yildiz"), MenuLeft - 7.f, Top + 166.f, 22.f, 22.f, Gold);
	return Top + 236.f;
}

void AArenaHUD::DrawPause(const AArenaGameMode& Mode)
{
	const TArray<FArenaRow> Lines = Mode.Rows();
	float Y = Sheet(TEXT("Çay molası"), 860.f);
	for (int32 Row = 0; Row < Lines.Num(); ++Row) { Pill(Row, 0, Lines[Row].Items[0], MenuLeft, Y, 560.f, Mode.Row == Row, false); Y += 110.f; }
}

void AArenaHUD::DrawOptions(const AArenaGameMode& Mode)
{
	const TArray<FArenaRow> Lines = Mode.Rows();
	float Y = Sheet(TEXT("Ayarlar"), 1284.f) + 40.f;
	const float From = MenuLeft + 380.f, To = From + 560.f;
	for (int32 Row = 0; Row < Lines.Num(); ++Row)
	{
		const FArenaRow& One = Lines[Row];
		const float Here = Warm(3, Row, 0, Mode.Row == Row);
		if (One.Kind == EArenaRow::Back) { Pill(Row, 0, One.Items[0], MenuLeft, Y + 16.f, 260.f, Mode.Row == Row, true); continue; }
		Say(One.Title, EArenaWord::Skill, MenuLeft + 4.f, Y + 5.f, Mix(Cream, Gold, Here));
		if (One.Kind == EArenaRow::Volume || One.Kind == EArenaRow::Music || One.Kind == EArenaRow::Mouse) // çizgi: her basamağı ayrı tıklanır
		{
			const int32 Count = One.Items.Num();
			const float Each = (To - From) / Count, At = (One.Value + 0.5f) / Count;
			bool bOver = false;
			for (int32 Item = 0; Item < Count; ++Item) { bOver |= Spot(Row, Item, From + Item * Each, Y - 34.f, Each, 56.f); }
			const float Size = 24.f + 6.f * Warm(1, Row, 0, bOver || Mode.Row == Row);
			Bar(From, Y - 7.f, To - From, At, TEXT("Altin"));
			Sprite(TEXT("Nokta"), From + (To - From) * At - Size * 0.5f, Y - 7.f - Size * 0.5f, Size, Size, Cream);
		}
		else { Picker(Mode, One, Row, From, To, (From + To) * 0.5f, Y); }
		if (One.Kind == EArenaRow::Quality) { Say(TEXT("Dengeli, 60 kare ve üstü için önerilen ayardır"), EArenaWord::Note, To + 60.f, Y + 2.f, Dim); }
		if (One.Kind == EArenaRow::Mouse) { Say(TEXT("En solda fareyle bakış kapanır"), EArenaWord::Note, To + 60.f, Y + 2.f, Dim); }
		Y += 104.f;
	}
	// Yeniçerinin nidasındaki kayıtların lisansı isimlerin anılmasını şart koşuyor: Docs/KAYNAKLAR.md
	Say(TEXT("Ses kayıtları: LiamG_SFX, theuncertainman, JPolito, Slave2theLight. freesound.org, CC BY 3.0, değiştirilerek kullanıldı"), EArenaWord::Note, MenuLeft + 4.f, H - 60.f, Fade(Dim, 0.8f), 0.f, 0.85f);
}

void AArenaHUD::DrawMoves(const AArenaGameMode& Mode)
{
	Box(0.f, 0.f, W, H, Fade(Night, 0.45f)); // sağda da okunacak yazı var
	const float Top = Sheet(TEXT("Hareketler"), 1200.f) + 20.f;
	struct FKeyLine { const TCHAR* What; const TCHAR* Names[3]; }; // sütunlar AArenaGameMode::Hand sırasıyla
	const FKeyLine Keys[] = {
		{ TEXT("Yürü"), { TEXT("WASD"), TEXT("Sol çubuk"), TEXT("WASD") } }, { TEXT("Etrafa bak"), { nullptr, TEXT("Sağ çubuk"), TEXT("Fare") } }, { TEXT("Hafif vuruş"), { TEXT("J"), TEXT("X"), TEXT("Sol tık") } }, { TEXT("Ağır vuruş"), { TEXT("K"), TEXT("Y"), TEXT("Sağ tık") } },
		{ TEXT("Blok"), { TEXT("L"), TEXT("RT"), TEXT("Ctrl") } }, { TEXT("Kaçın"), { TEXT("Boşluk"), TEXT("A"), TEXT("Boşluk") } }, { TEXT("1. beceri"), { TEXT("U"), TEXT("LB"), TEXT("Q") } }, { TEXT("2. beceri"), { TEXT("O"), TEXT("RB"), TEXT("E") } },
		{ TEXT("Özel hareket"), { TEXT("I"), TEXT("B"), TEXT("R") } }, { TEXT("Duraklat"), { TEXT("Esc"), TEXT("Start"), TEXT("Esc") } } };
	const TCHAR* const Hands[] = { TEXT("KLAVYE"), TEXT("GAMEPAD"), TEXT("FARE İLE") };
	const float Columns[] = { 530.f, 730.f, 320.f };
	for (int32 Hand = 0; Hand < 3; ++Hand) { Say(Hands[Hand], EArenaWord::Head, MenuLeft + Columns[Hand], Top + 8.f, Mode.Hand() == Hand ? Gold : Dim); }
	float Y = Top + 40.f;
	for (const FKeyLine& One : Keys)
	{
		Say(One.What, EArenaWord::Skill, MenuLeft + 4.f, Y + 39.f, Cream);
		for (int32 Hand = 0; Hand < 3; ++Hand) { if (One.Names[Hand]) { KeyCap(One.Names[Hand], MenuLeft + Columns[Hand], Y, 54.f, 0.f, Mode.Hand() == Hand ? 1.f : 0.45f); } }
		Y += 72.f;
	}
	const float X = MenuLeft + 1080.f;
	Box(X - 90.f, Top - 10.f, 2.f, 750.f, FLinearColor(1.f, 0.855f, 0.645f, 0.25f));
	const Arena::FFighterDef& Def = *Mode.Match.F[0].Def;
	Say(UTF8_TO_TCHAR(Def.Name), EArenaWord::Hero, X - 4.f, Top + 58.f, FLinearColor::White, 0.f, 0.46f);
	Say(UTF8_TO_TCHAR(Def.Role), EArenaWord::Role, X, Top + 116.f, Cream, 0.f, 0.9f);
	Skills(Mode, X + 2.f, Top + 170.f, 112.f, true);
	const TCHAR* const Tips[] = { TEXT("Takat vurdukça dolar, becerilere harcanır"), TEXT("Vuruş gelirken tam o anda blok yaparsan savuşturursun"), TEXT("Maçı kazandıran vuruşta bitirici kendiliğinden oynar"), TEXT("Fareyle istediğin yöne dön, vurunca yine rakibine bakarsın") };
	for (int32 Index = 0; Index < 4; ++Index)
	{
		const float At = Top + 566.f + 48.f * Index;
		Sprite(TEXT("Yildiz"), X, At - 18.f, 18.f, 18.f, Gold);
		Say(Tips[Index], EArenaWord::Note, X + 36.f, At, Cream);
	}
	Pill(0, 0, Mode.Rows()[0].Items[0], MenuLeft, Y + 34.f, 260.f, true, true);
}

// ---------- dövüş

void AArenaHUD::DrawTitle(const AArenaGameMode& Mode) // tanıtım: yalnızca isim, menüdeki yerinde
{
	const Arena::FFighterDef& Def = *Mode.Match.F[Mode.Introducing].Def;
	const float In = static_cast<float>(Mode.TitleShare()), Away = 1.f - In, X = MenuLeft - 90.f * Away * Away * Away; // soldan gelir, yavaşlayarak oturur
	Sprite(TEXT("GolgeAlt"), 0.f, H - 620.f, W, 620.f, FLinearColor(1.f, 1.f, 1.f, (Mode.IsLifted() ? 0.5f : 0.9f) * In)); // koyu giysili kahramanın zırhı yazının gölgesinde kaybolmaz
	Say(UTF8_TO_TCHAR(Def.Name), EArenaWord::Hero, X - 6.f, H - 216.f, FLinearColor(1.f, 1.f, 1.f, In));
	Line(X + 4.f, H - 158.f, 1006.f * In, Fade(Gold, 0.8f * In));
	Sprite(TEXT("Yildiz"), X - 7.f, H - 168.f, 22.f, 22.f, Fade(Gold, In));
	Say(UTF8_TO_TCHAR(Def.Role), EArenaWord::Role, X + 4.f, H - 92.f, Fade(Cream, In));
	const TCHAR* const Key = Mode.bPad ? TEXT("A") : TEXT("Enter");
	const float Wide = KeyCap(Key, W - 300.f, 48.f, 54.f, 0.f, 0.85f);
	Say(TEXT("Geç"), EArenaWord::Link, W - 300.f + Wide + 20.f, 86.f, Cream);
}

// Bir dövüşçünün yüzü, canı, takatı ve kazandığı güreşler. Sağdaki soldakinin aynasıdır.
void AArenaHUD::DrawSide(const AArenaGameMode& Mode, int32 Side)
{
	const Arena::FFighter& State = Mode.Match.F[Side];
	const bool bMirror = Side == 1;
	const FLinearColor Mark = bMirror ? Teal : Gold;
	const float Health = static_cast<float>(State.Hp / State.Def->Hp), Energy = static_cast<float>(State.Energy / 100.0);
	Trail[Side] = Health > Trail[Side] ? Health : FMath::FInterpTo(Trail[Side], Health, GetWorld()->GetDeltaSeconds(), 3.f);
	const float Head = 136.f, Edge = 52.f, Top = 44.f, X = Edge + Head + 32.f, Long = W * 0.5f - 130.f - X, Store = Long * 0.62f, Low = Top + 60.f;
	const auto At = [this, bMirror](float From, float Wide) { return bMirror ? W - From - Wide : From; }; // hep kendi kenarından ölçülür
	Sprite(FString(TEXT("Portre_")) + UTF8_TO_TCHAR(State.Def->Id), At(Edge, Head), Top);
	Sprite(TEXT("Cerceve"), At(Edge, Head), Top, Head, Head, Fade(Mark, 0.9f));
	// Can merkeze doğru değil, kenardan azalır: dolu kısım yüzün yanında kalır.
	Bar(At(X, Long), Top + 20.f, Long, Health, TEXT("Kirmizi"), true, Trail[Side], bMirror);
	Bar(At(X, Store), Low, Store, Energy, Energy >= 1.f ? TEXT("Altin") : TEXT("Turkuaz"), false, 0.f, bMirror);
	for (int32 Index = 0; Index < 2; ++Index) { Box(At(X + Store * static_cast<float>(SkillOf(*State.Def, Index).Cost / 100.0), 3.f), Low - 8.f, 3.f, 16.f, Fade(Cream, 0.7f)); } // becerilerin istediği takat
	Say(UTF8_TO_TCHAR(State.Def->Name), EArenaWord::Value, bMirror ? W - X : X, Top + 118.f, Cream, bMirror ? 1.f : 0.f);
	for (int32 Pip = 0; Pip < 2; ++Pip) { Sprite(Mode.Wins[Side] > Pip ? TEXT("Yildiz") : TEXT("YildizBos"), At(X + Long - 32.f - Pip * 44.f, 32.f), Low - 16.f, 0.f, 0.f, Mode.Wins[Side] > Pip ? Gold : Dim); }
}

// Oyuncunun becerileri: tuşu, adı, dolan takatı. Hazır olanın tuşu altın olur. İki kişilikte herkesinki kendi köşesindedir.
void AArenaHUD::DrawSkills(const AArenaGameMode& Mode, int32 Who)
{
	const Arena::FFighter& State = Mode.Match.F[Who];
	const bool bHalf = Mode.bDuo;
	const int32 Hand = Mode.Hand(Who);
	const float Each = bHalf ? 372.f : 500.f, Gap = bHalf ? 24.f : 44.f, Long = 3.f * Each + 2.f * Gap, Cap = bHalf ? 66.f : 80.f, Air = bHalf ? 18.f : 28.f, Y = H - 122.f;
	const float Start = !bHalf ? (W - Long) * 0.5f : Who == 0 ? 52.f : W - 52.f - Long;
	for (int32 Index = 0; Index < 3; ++Index)
	{
		const Arena::FMoveDef& Skill = SkillOf(*State.Def, Index);
		const float X = Start + Index * (Each + Gap), Full = static_cast<float>(FMath::Clamp(State.Energy / FMath::Max(1.0, Skill.Cost), 0.0, 1.0));
		const float Lit = Warm(0, 20 + Who, Index, Full >= 1.f), Key = KeyCap(SkillKey(Index, Hand), X, Y + (80.f - Cap) * 0.5f, Cap, Lit), Pen = X + Key + Air, Room = Each - Key - Air;
		Say(UTF8_TO_TCHAR(Skill.Name), EArenaWord::Skill, Pen, Y + 34.f, Mix(Dim, Cream, FMath::Max(Lit, 0.45f)), 0.f, bHalf ? 0.88f : 1.f, Room);
		Bar(Pen, Y + 62.f, Room, Full, Full >= 1.f ? TEXT("Altin") : TEXT("Turkuaz"));
	}
	if (Mode.Round > 1 || Mode.Match.Time < Arena::RoundTime - 14.0) { return; } // ilk güreşin başında temel tuşlar
	struct FHint { const TCHAR* Names[5]; const TCHAR* What; };
	const FHint Hints[] = { { { nullptr, TEXT("Sol çubuk"), TEXT("WASD"), TEXT("WASD"), TEXT("Ok tuşları") }, TEXT("yürü") }, { { TEXT("J"), TEXT("X"), TEXT("Sol tık"), TEXT("F"), TEXT("J") }, TEXT("hafif") }, { { TEXT("K"), TEXT("Y"), TEXT("Sağ tık"), TEXT("G"), TEXT("K") }, TEXT("ağır") },
		{ { TEXT("L"), TEXT("RT"), TEXT("Ctrl"), TEXT("Ctrl"), TEXT("L") }, TEXT("blok") }, { { TEXT("Boşluk"), TEXT("A"), TEXT("Boşluk"), TEXT("Boşluk"), TEXT("M") }, TEXT("kaçın") } };
	float X = bHalf ? Start : W * 0.5f - (Hand == 2 ? 520.f : 430.f);
	for (const FHint& Hint : Hints)
	{
		if (!bHalf && &Hint == Hints) { continue; } // tek kişilikte yürüme tuşu yazılmaz
		X += KeyCap(Hint.Names[Hand], X, Y - (bHalf ? 84.f : 92.f), bHalf ? 46.f : 56.f) + (bHalf ? 12.f : 18.f);
		X += Say(Hint.What, EArenaWord::Stat, X, Y - (bHalf ? 51.f : 54.f), Cream) + (bHalf ? 24.f : 50.f);
	}
}

void AArenaHUD::DrawFight(const AArenaGameMode& Mode)
{
	if (Mode.Stage == EArenaStage::Finisher) // bitirici: sinema bandı ve ad
	{
		Box(0.f, 0.f, W, H * 0.1f, FLinearColor::Black);
		Box(0.f, H * 0.9f, W, H * 0.1f, FLinearColor::Black);
		if (Mode.CalloutTime > 0.f) { Say(Mode.Callout, EArenaWord::Callout, W * 0.5f, H * 0.85f, Cream, 0.5f, 1.35f); }
		return;
	}
	const bool bEnd = Mode.Stage == EArenaStage::RoundEnd || Mode.Stage == EArenaStage::MatchEnd;
	Sprite(TEXT("GolgeUst"), 0.f, 0.f, W, 340.f);
	Sprite(TEXT("GolgeAlt"), 0.f, H - 330.f, W, 330.f, FLinearColor(1.f, 1.f, 1.f, Mode.bDuo ? 1.f : 0.8f));
	if (Mode.bDuo) { Sprite(TEXT("GolgeAlt"), 0.f, H - 270.f, W, 270.f, FLinearColor(1.f, 1.f, 1.f, 0.9f)); } // yazılar kamera yandan bakınca parkenin üstüne düşer
	DrawSide(Mode, 0);
	DrawSide(Mode, 1);
	const bool bLate = Mode.Match.Time < 10.0 && !bEnd;
	Number(FString::FromInt(FMath::CeilToInt32(Mode.Match.Time)), W * 0.5f, 22.f, 110.f, bLate ? Mix(Gold, FLinearColor(1.f, 0.19f, 0.09f), 0.5f + 0.5f * FMath::Sin(Clock * 8.f)) : Cream, 0.5f);
	Line(W * 0.5f - 90.f, 154.f, 180.f, Gold, true);
	for (int32 Who = 0; Who < (bEnd ? 0 : Mode.bDuo ? 2 : 1); ++Who) { DrawSkills(Mode, Who); }
	if (Mode.CalloutTime > 0.f && !bEnd) // sonuçta kazananın yüzü orada
	{
		Sprite(TEXT("GolgeBant"), W * 0.5f - 620.f, H * 0.25f, 1240.f, 116.f, FLinearColor(1.f, 1.f, 1.f, 0.45f));
		Say(Mode.Callout, EArenaWord::Callout, W * 0.5f, H * 0.25f + 82.f, Cream, 0.5f);
	}
	const float Y = bEnd ? H * 0.68f : H * 0.36f; // kazananın yüzü yazının üstünde kalır
	if (!Mode.Banner.IsEmpty())
	{
		Sprite(TEXT("GolgeBant"), 0.f, Y, W, 236.f);
		Line(W * 0.14f, Y, W * 0.72f, Fade(Gold, 0.8f), true);
		Line(W * 0.14f, Y + 234.f, W * 0.72f, Fade(Gold, 0.8f), true);
		Say(Mode.Banner, EArenaWord::Banner, W * 0.5f, Y + 166.f, FLinearColor::White, 0.5f, 1.f, W * 0.8f);
	}
	if (Mode.Stage == EArenaStage::MatchEnd)
	{
		if (Mode.bDuo) { Say(UTF8_TO_TCHAR(Mode.Match.F[Mode.Wins[0] > Mode.Wins[1] ? 0 : 1].Def->Name), EArenaWord::Hero, W * 0.5f, Y - 26.f, FLinearColor::White, 0.5f, 0.5f); }
		const FArenaRow One = Mode.Rows()[0];
		for (int32 Item = 0; Item < One.Items.Num(); ++Item) { Pill(0, Item, One.Items[Item], W * 0.5f + (Item == 0 ? -440.f : 20.f), Y + 290.f, 420.f, Mode.Button == Item, true); }
	}
}
