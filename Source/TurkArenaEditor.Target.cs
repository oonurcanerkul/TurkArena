using UnrealBuildTool;

public class TurkArenaEditorTarget : TargetRules
{
	public TurkArenaEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("TurkArena");
	}
}
