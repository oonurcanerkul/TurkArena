using UnrealBuildTool;

public class TurkArena : ModuleRules
{
	public TurkArena(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicIncludePaths.Add(ModuleDirectory);
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "RHI", "RenderCore", "AnimGraphRuntime", "InputCore", "Niagara", "Slate", "SlateCore" });
	}
}
