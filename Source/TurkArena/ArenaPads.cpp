#include "ArenaPads.h"
#include "HAL/PlatformProcess.h"

#if PLATFORM_WINDOWS
namespace
{
	struct FXiGamepad { uint16 Buttons; uint8 LeftTrigger, RightTrigger; int16 ThumbLX, ThumbLY, ThumbRX, ThumbRY; };
	struct FXiState { uint32 Packet; FXiGamepad Gamepad; };
	struct FXiVibration { uint16 LeftMotor, RightMotor; };
	using FXiGetState = uint32(__stdcall*)(uint32, FXiState*);
	using FXiSetState = uint32(__stdcall*)(uint32, FXiVibration*);
	FXiGetState XiGetState = nullptr;
	FXiSetState XiSetState = nullptr;
	void* GXiDll = nullptr;
	ArenaPads::FPad GXiPads[4];
	uint16 GXiPrevious[4] = {};
	bool GXiFake[4] = {};
	float GXiRumbleTime[4] = {}, GXiLow[4] = {}, GXiHigh[4] = {};
	uint16 GXiMotorLow[4] = {}, GXiMotorHigh[4] = {};
	float GXiProbeTime = 0.f;
	int32 GXiNextProbe = 0;
	bool GXiFirstPoll = true;

	void XiInit()
	{
		if (XiGetState) return;
		const TCHAR* XiNames[] = { TEXT("xinput1_4.dll"), TEXT("xinput9_1_0.dll") };
		for (const TCHAR* XiName : XiNames)
		{
			void* XiHandle = FPlatformProcess::GetDllHandle(XiName);
			if (!XiHandle) continue;
			FXiGetState XiGet = reinterpret_cast<FXiGetState>(FPlatformProcess::GetDllExport(XiHandle, TEXT("XInputGetState")));
			FXiSetState XiSet = reinterpret_cast<FXiSetState>(FPlatformProcess::GetDllExport(XiHandle, TEXT("XInputSetState")));
			if (XiGet && XiSet) { GXiDll = XiHandle; XiGetState = XiGet; XiSetState = XiSet; return; }
			FPlatformProcess::FreeDllHandle(XiHandle);
		}
	}

	void XiSetMotor(int32 XiIndex, uint16 XiLow, uint16 XiHigh)
	{
		if (!XiSetState || (GXiMotorLow[XiIndex] == XiLow && GXiMotorHigh[XiIndex] == XiHigh)) return;
		GXiMotorLow[XiIndex] = XiLow;
		GXiMotorHigh[XiIndex] = XiHigh;
		FXiVibration XiVibration{ XiLow, XiHigh };
		XiSetState(static_cast<uint32>(XiIndex), &XiVibration);
	}

	void XiClear(int32 XiIndex)
	{
		GXiPads[XiIndex] = {};
		GXiPrevious[XiIndex] = 0;
	}

	void XiRead(int32 XiIndex)
	{
		FXiState XiState{};
		if (XiGetState(static_cast<uint32>(XiIndex), &XiState) != 0) { XiClear(XiIndex); return; }
		ArenaPads::FPad& XiPad = GXiPads[XiIndex];
		XiPad.bOn = true;
		XiPad.Held = XiState.Gamepad.Buttons;
		XiPad.LeftTrigger = static_cast<float>(XiState.Gamepad.LeftTrigger) / 255.f;
		XiPad.RightTrigger = static_cast<float>(XiState.Gamepad.RightTrigger) / 255.f;
		const double XiRawX = static_cast<double>(XiState.Gamepad.ThumbLX) / 32767.0;
		const double XiRawY = static_cast<double>(XiState.Gamepad.ThumbLY) / 32767.0;
		const double XiLength = FMath::Sqrt(XiRawX * XiRawX + XiRawY * XiRawY);
		const double XiScale = XiLength > 0.24 ? FMath::Clamp((XiLength - 0.24) / 0.71, 0.0, 1.0) / XiLength : 0.0;
		XiPad.X = XiRawX * XiScale;
		XiPad.Y = XiRawY * XiScale;
	}
}
#endif

namespace ArenaPads
{
	void Poll(float DeltaSeconds)
	{
#if PLATFORM_WINDOWS
		XiInit();
		if (XiGetState)
		{
			if (GXiFirstPoll)
			{
				for (int32 XiIndex = 0; XiIndex < 4; ++XiIndex) if (!GXiFake[XiIndex]) XiRead(XiIndex);
				GXiFirstPoll = false;
			}
			else
			{
				for (int32 XiIndex = 0; XiIndex < 4; ++XiIndex) if (GXiPads[XiIndex].bOn && !GXiFake[XiIndex]) XiRead(XiIndex);
				GXiProbeTime += FMath::Max(DeltaSeconds, 0.f);
				if (GXiProbeTime >= 0.7f)
				{
					GXiProbeTime -= 0.7f;
					if (!GXiPads[GXiNextProbe].bOn && !GXiFake[GXiNextProbe]) XiRead(GXiNextProbe);
					GXiNextProbe = (GXiNextProbe + 1) % 4;
				}
			}
			for (int32 XiIndex = 0; XiIndex < 4; ++XiIndex)
			{
				FPad& XiPad = GXiPads[XiIndex];
				XiPad.Hit = XiPad.bOn ? static_cast<uint16>(XiPad.Held & ~GXiPrevious[XiIndex]) : 0;
				GXiPrevious[XiIndex] = XiPad.bOn ? XiPad.Held : 0;
				if (GXiRumbleTime[XiIndex] > 0.f)
				{
					GXiRumbleTime[XiIndex] = FMath::Max(0.f, GXiRumbleTime[XiIndex] - FMath::Max(DeltaSeconds, 0.f));
					if (GXiRumbleTime[XiIndex] == 0.f) { GXiLow[XiIndex] = 0.f; GXiHigh[XiIndex] = 0.f; }
					if (!GXiFake[XiIndex]) XiSetMotor(XiIndex, static_cast<uint16>(GXiLow[XiIndex] * 65535.f), static_cast<uint16>(GXiHigh[XiIndex] * 65535.f));
				}
			}
		}
#endif
	}

	const FPad& Get(int32 Index)
	{
#if PLATFORM_WINDOWS
		static const FPad XiEmpty;
		return Index >= 0 && Index < 4 ? GXiPads[Index] : XiEmpty;
#else
		static const FPad XiEmpty;
		return XiEmpty;
#endif
	}

	int32 Count()
	{
		int32 XiCount = 0;
		for (int32 XiIndex = 0; XiIndex < 4; ++XiIndex) if (Get(XiIndex).bOn) ++XiCount;
		return XiCount;
	}

	int32 Nth(int32 Order)
	{
		for (int32 XiIndex = 0, XiFound = 0; XiIndex < 4; ++XiIndex)
			if (Get(XiIndex).bOn && XiFound++ == Order) return XiIndex;
		return INDEX_NONE;
	}

	void Rumble(int32 Index, float Low, float High, float Seconds)
	{
#if PLATFORM_WINDOWS
		if (Index < 0 || Index >= 4 || GXiFake[Index]) return;
		const float XiLowValue = FMath::Clamp(Low, 0.f, 1.f);
		const float XiHighValue = FMath::Clamp(High, 0.f, 1.f);
		if (Seconds <= 0.f) { GXiRumbleTime[Index] = 0.f; GXiLow[Index] = 0.f; GXiHigh[Index] = 0.f; XiSetMotor(Index, 0, 0); return; }
		if (GXiRumbleTime[Index] > 0.f && FMath::Max(XiLowValue, XiHighValue) <= FMath::Max(GXiLow[Index], GXiHigh[Index])) return;
		GXiRumbleTime[Index] = Seconds;
		GXiLow[Index] = XiLowValue;
		GXiHigh[Index] = XiHighValue;
		XiSetMotor(Index, static_cast<uint16>(XiLowValue * 65535.f), static_cast<uint16>(XiHighValue * 65535.f));
#endif
	}

	void Rest()
	{
#if PLATFORM_WINDOWS
		for (int32 XiIndex = 0; XiIndex < 4; ++XiIndex)
		{
			GXiRumbleTime[XiIndex] = 0.f;
			GXiLow[XiIndex] = 0.f;
			GXiHigh[XiIndex] = 0.f;
			if (!GXiFake[XiIndex]) XiSetMotor(XiIndex, 0, 0);
		}
#endif
	}

	void Fake(int32 Index, bool bOn, uint16 Held, double Across, double Deep, float Trigger)
	{
#if PLATFORM_WINDOWS
		if (Index < 0 || Index >= 4) return;
		GXiFake[Index] = bOn;
		if (!bOn) { XiClear(Index); return; }
		FPad& XiPad = GXiPads[Index];
		XiPad.bOn = true;
		XiPad.Held = Held;
		XiPad.X = FMath::Clamp(Across, -1.0, 1.0);
		XiPad.Y = FMath::Clamp(Deep, -1.0, 1.0);
		XiPad.RightTrigger = FMath::Clamp(Trigger, 0.f, 1.f);
		XiPad.LeftTrigger = 0.f;
#endif
	}
}
