// RefPatch.cs  -  builds the "Unity 6 shimmed" reference assemblies for the offline compile check (Tools/world/unity/compile_check.sh).
// Input : UnityEngine.dll + UnityEditor.dll of the NuGet package unity3d.sdk 2021.1.14.1 (reference only, never shipped).
// Output: the same two DLLs with the Unity 6 API differences the project code uses grafted on, written to a cache dir outside the repo.
// EVERY ENTRY BELOW IS AN API THE CHECK DOES NOT VERIFY: the shim only makes the 2021 reference look like Unity 6 for that name.
// The list is repeated in the header of compile_check.sh. Bodies are `throw null` (reference only, nothing here ever runs).
// Usage: dotnet RefPatch.dll <in UnityEngine.dll> <in UnityEditor.dll> <out dir>
using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class RefPatch
{
    static ModuleDefinition eng;
    static TypeReference T(string ns, string name) { return eng.GetType(ns, name) ?? throw new Exception("type missing in reference: " + ns + "." + name); }

    static int Main(string[] a)
    {
        if (a.Length != 3) { Console.Error.WriteLine("usage: RefPatch <UnityEngine.dll> <UnityEditor.dll> <outdir>"); return 2; }
        Directory.CreateDirectory(a[2]);
        var resolver = new DefaultAssemblyResolver(); resolver.AddSearchDirectory(Path.GetDirectoryName(Path.GetFullPath(a[0])));
        var rp = new ReaderParameters { AssemblyResolver = resolver, ReadingMode = ReadingMode.Immediate };
        var engAsm = AssemblyDefinition.ReadAssembly(a[0], rp); eng = engAsm.MainModule;

        // ---- 1. type renames (Unity 6: PhysicMaterial -> PhysicsMaterial, PhysicMaterialCombine -> PhysicsMaterialCombine)
        Rename(eng, "UnityEngine", "PhysicMaterial", "PhysicsMaterial");
        Rename(eng, "UnityEngine", "PhysicMaterialCombine", "PhysicsMaterialCombine");

        // ---- 2. enums new in 2021.3.18 / 2022.2 (FindObjectsInactive, FindObjectsSortMode)
        var inactive = eng.GetType("UnityEngine", "FindObjectsInactive") ?? AddEnum("UnityEngine", "FindObjectsInactive", "Exclude", "Include");
        var sort = eng.GetType("UnityEngine", "FindObjectsSortMode") ?? AddEnum("UnityEngine", "FindObjectsSortMode", "None", "InstanceID");

        // ---- 3. static finders on UnityEngine.Object (Unity 2023.1+ / 6: FindObjectsByType, FindFirstObjectByType, FindAnyObjectByType)
        var obj = eng.GetType("UnityEngine", "Object");
        AddGenericFinder(obj, "FindObjectsByType", true, sort);
        AddGenericFinder(obj, "FindObjectsByType", true, inactive, sort);
        AddGenericFinder(obj, "FindFirstObjectByType", false);
        AddGenericFinder(obj, "FindFirstObjectByType", false, inactive);
        AddGenericFinder(obj, "FindAnyObjectByType", false);
        AddGenericFinder(obj, "FindAnyObjectByType", false, inactive);
        var typeRef = CoreType("System", "Type");
        AddMethod(obj, "FindObjectsByType", new ArrayType(obj), true, typeRef, sort);
        AddMethod(obj, "FindObjectsByType", new ArrayType(obj), true, typeRef, inactive, sort);
        AddMethod(obj, "FindFirstObjectByType", obj, true, typeRef);
        AddMethod(obj, "FindFirstObjectByType", obj, true, typeRef, inactive);
        AddMethod(obj, "FindAnyObjectByType", obj, true, typeRef);
        AddMethod(obj, "FindAnyObjectByType", obj, true, typeRef, inactive);

        // ---- 4. Unity 6 properties used by the project (Rigidbody.linearVelocity is the 2023 rename of velocity)
        AddProperty(eng.GetType("UnityEngine", "Rigidbody"), "linearVelocity", T("UnityEngine", "Vector3"));
        AddProperty(eng.GetType("UnityEngine", "Rigidbody"), "angularDamping", eng.TypeSystem.Single);
        AddProperty(eng.GetType("UnityEngine", "Rigidbody"), "linearDamping", eng.TypeSystem.Single);

        // ---- 4b. QualitySettings.globalTextureMipmapLimit (2022.2; was masterTextureLimit)
        AddStaticProperty(eng.GetType("UnityEngine", "QualitySettings"), "globalTextureMipmapLimit", eng.TypeSystem.Int32);

        // ---- 4c. UnityEngine.DisplayInfo + Screen.mainWindowDisplayInfo (2021.2)
        var di = eng.GetType("UnityEngine", "DisplayInfo");
        if (di == null)
        {
            di = new TypeDefinition("UnityEngine", "DisplayInfo", TypeAttributes.Public | TypeAttributes.Sealed | TypeAttributes.SequentialLayout, CoreType("System", "ValueType"));
            di.Fields.Add(new FieldDefinition("width", FieldAttributes.Public, eng.TypeSystem.Int32));
            di.Fields.Add(new FieldDefinition("height", FieldAttributes.Public, eng.TypeSystem.Int32));
            di.Fields.Add(new FieldDefinition("refreshRate", FieldAttributes.Public, eng.GetType("UnityEngine", "RefreshRate") ?? (TypeReference)eng.TypeSystem.Int32));
            di.Fields.Add(new FieldDefinition("name", FieldAttributes.Public, eng.TypeSystem.String));
            eng.Types.Add(di);
        }
        AddStaticProperty(eng.GetType("UnityEngine", "Screen"), "mainWindowDisplayInfo", di);

        // ---- 4d. UnityEventBase.GetPersistentListenerState(int) (2022.1+)
        var ueb = eng.GetType("UnityEngine.Events", "UnityEventBase");
        AddMethod(ueb, "GetPersistentListenerState", eng.GetType("UnityEngine.Events", "UnityEventCallState"), false, eng.TypeSystem.Int32);

        // ---- 4e. LightingSettings.lightmapCompression + UnityEngine.LightmapCompression (2021.2; the Unity 6 replacement of compressLightmaps,
        //          found on the first Unity run 2026-12-09: values None, LowQuality, NormalQuality, HighQuality as in UnityEngine.CoreModule)
        var lightingSettings = eng.GetType("UnityEngine", "LightingSettings");
        var lmc = eng.GetType("UnityEngine", "LightmapCompression") ?? AddEnum("UnityEngine", "LightmapCompression", "None", "LowQuality", "NormalQuality", "HighQuality");
        AddProperty(lightingSettings, "lightmapCompression", lmc);

        // ---- 4f. Component / GameObject.GetComponentInParent<T>(bool includeInactive) (2021.2+; used by IwWorldValidate / IwWorldCapture,
        //          found when the town-audio offline check 2026-12-13 got past IwDevConsole for the first time)
        AddGenericInstance(eng.GetType("UnityEngine", "Component"), "GetComponentInParent", eng.TypeSystem.Boolean);
        AddGenericInstance(eng.GetType("UnityEngine", "GameObject"), "GetComponentInParent", eng.TypeSystem.Boolean);

        // ---- 4g. names the later phases use (added in phase AQ, 2026-12-25, so that the check passes again): Shader.keywordSpace / FindSubshaderTagValue (2021.2),
        //          GraphicsFormatUtility.ComputeMipChainSize (2022.2), Object.GetEntityId + UnityEngine.EntityId (6000.2), LightDataGI.InitNoBake(EntityId)
        var shader = eng.GetType("UnityEngine", "Shader"); var tagId = eng.GetType("UnityEngine.Rendering", "ShaderTagId");
        var lk = eng.GetType("UnityEngine.Rendering", "LocalKeyword") ?? AddStruct("UnityEngine.Rendering", "LocalKeyword"); AddProperty(lk, "isValid", eng.TypeSystem.Boolean);
        var lks = eng.GetType("UnityEngine.Rendering", "LocalKeywordSpace") ?? AddStruct("UnityEngine.Rendering", "LocalKeywordSpace"); AddMethod(lks, "FindKeyword", lk, false, eng.TypeSystem.String);
        AddProperty(shader, "keywordSpace", lks);
        AddMethod(shader, "FindSubshaderTagValue", tagId, false, eng.TypeSystem.Int32, tagId);
        AddMethod(eng.GetType("UnityEngine.Experimental.Rendering", "GraphicsFormatUtility"), "ComputeMipChainSize", eng.TypeSystem.UInt32, true,
                  eng.TypeSystem.Int32, eng.TypeSystem.Int32, eng.GetType("UnityEngine.Experimental.Rendering", "GraphicsFormat"), eng.TypeSystem.Int32);
        var entity = eng.GetType("UnityEngine", "EntityId") ?? AddStruct("UnityEngine", "EntityId");
        AddMethod(obj, "GetEntityId", entity, false);
        AddMethod(eng.GetType("UnityEngine.Experimental.GlobalIllumination", "LightDataGI"), "InitNoBake", eng.TypeSystem.Void, false, entity);

        // ---- 5. Span overloads (Unity 2022.2+ / 6): AudioClip.GetData(Span<float>, int), AudioClip.SetData(ReadOnlySpan<float>, int)
        var ns21 = new AssemblyNameReference("netstandard", new Version(2, 1, 0, 0)) { PublicKeyToken = new byte[] { 0xcc, 0x7b, 0x13, 0xff, 0xcd, 0x2d, 0xdd, 0x51 } };
        eng.AssemblyReferences.Add(ns21);
        var spanF = new GenericInstanceType(new TypeReference("System", "Span`1", eng, ns21, true) { GenericParameters = { } });
        spanF.ElementType.GenericParameters.Add(new GenericParameter(spanF.ElementType));
        spanF.GenericArguments.Add(eng.TypeSystem.Single);
        var roSpanF = new GenericInstanceType(new TypeReference("System", "ReadOnlySpan`1", eng, ns21, true));
        roSpanF.ElementType.GenericParameters.Add(new GenericParameter(roSpanF.ElementType));
        roSpanF.GenericArguments.Add(eng.TypeSystem.Single);
        var clip = eng.GetType("UnityEngine", "AudioClip");
        AddMethod(clip, "GetData", eng.TypeSystem.Boolean, false, spanF, eng.TypeSystem.Int32);
        AddMethod(clip, "SetData", eng.TypeSystem.Boolean, false, roSpanF, eng.TypeSystem.Int32);

        // ---- 5b. members obsolete in Unity 6 but not yet in 2021.1: marked [Obsolete] so compile_check.sh reports CS0618 (fails Iwatsuki*)
        MarkObsolete(obj, "FindObjectOfType", "Unity 2023.1+: use FindFirstObjectByType / FindAnyObjectByType");
        MarkObsolete(obj, "FindObjectsOfType", "Unity 2023.1+: use FindObjectsByType");
        MarkObsolete(eng.GetType("UnityEngine", "Rigidbody"), "velocity", "Unity 6: use linearVelocity");
        MarkObsolete(eng.GetType("UnityEngine", "Rigidbody"), "drag", "Unity 6: use linearDamping");
        MarkObsolete(eng.GetType("UnityEngine", "Rigidbody"), "angularDrag", "Unity 6: use angularDamping");
        MarkObsolete(eng.GetType("UnityEngine", "QualitySettings"), "masterTextureLimit", "Unity 2022.2+: use globalTextureMipmapLimit");
        MarkObsolete(lightingSettings, "autoGenerate", "Unity 6: Auto Generate lighting is no longer supported (first Unity run 2026-12-09)");
        MarkObsolete(lightingSettings, "compressLightmaps", "Unity 6: use LightingSettings.lightmapCompression (first Unity run 2026-12-09)");

        engAsm.Write(Path.Combine(a[2], "UnityEngine.dll"));

        // ---- UnityEditor: follow the renames (its member signatures mention PhysicMaterial)
        var resolver2 = new DefaultAssemblyResolver(); resolver2.AddSearchDirectory(a[2]);
        var edAsm = AssemblyDefinition.ReadAssembly(a[1], new ReaderParameters { AssemblyResolver = resolver2, ReadingMode = ReadingMode.Immediate });
        foreach (var tr in edAsm.MainModule.GetTypeReferences())
        {
            if (tr.Namespace == "UnityEngine" && tr.Name == "PhysicMaterial") tr.Name = "PhysicsMaterial";
            if (tr.Namespace == "UnityEngine" && tr.Name == "PhysicMaterialCombine") tr.Name = "PhysicsMaterialCombine";
        }
        var ed = edAsm.MainModule; eng = ed;     // helpers below now work on UnityEditor
        // ---- 6. UnityEditor.Build.NamedBuildTarget (2021.2) + PlayerSettings.Get/SetScriptingBackend(NamedBuildTarget, ...)
        var nbt = ed.GetType("UnityEditor.Build", "NamedBuildTarget");
        if (nbt == null)
        {
            nbt = new TypeDefinition("UnityEditor.Build", "NamedBuildTarget", TypeAttributes.Public | TypeAttributes.Sealed | TypeAttributes.SequentialLayout | TypeAttributes.BeforeFieldInit, CoreType("System", "ValueType"));
            foreach (var f in new[] { "Unknown", "Standalone", "Server", "iOS", "Android", "WebGL", "WindowsStoreApps", "PS4", "PS5", "XboxOne", "tvOS", "VisionOS", "NintendoSwitch", "LinuxHeadlessSimulation", "EmbeddedLinux", "QNX" })
                nbt.Fields.Add(new FieldDefinition(f, FieldAttributes.Public | FieldAttributes.Static | FieldAttributes.InitOnly, nbt));
            nbt.Fields.Add(new FieldDefinition("<TargetName>k__BackingField", FieldAttributes.Private, ed.TypeSystem.String));
            ed.Types.Add(nbt);
            AddProperty(nbt, "TargetName", ed.TypeSystem.String);
            AddMethod(nbt, "ToBuildTargetGroup", ed.GetType("UnityEditor", "BuildTargetGroup"), false);
            AddMethod(nbt, "FromBuildTargetGroup", nbt, true, ed.GetType("UnityEditor", "BuildTargetGroup"));
        }
        var ps = ed.GetType("UnityEditor", "PlayerSettings");
        var impl = ed.GetType("UnityEditor", "ScriptingImplementation");
        AddMethod(ps, "SetScriptingBackend", ed.TypeSystem.Void, true, nbt, impl);
        AddMethod(ps, "GetScriptingBackend", impl, true, nbt);
        AddMethod(ps, "GetScriptingDefineSymbols", ed.TypeSystem.String, true, nbt);
        AddMethod(ps, "SetScriptingDefineSymbols", ed.TypeSystem.Void, true, nbt, ed.TypeSystem.String);
        // ---- 6c. PlayerSettings.Get/SetIcons(NamedBuildTarget, ..., IconKind) (2021.2), BuildOptions.CleanBuildCache (2021.2)
        var tex2d = new ArrayType(ed.GetTypeReferences().First(t => t.FullName == "UnityEngine.Texture2D")); var kind = ed.GetType("UnityEditor", "IconKind");
        AddMethod(ps, "GetIcons", tex2d, true, nbt, kind);
        AddMethod(ps, "SetIcons", ed.TypeSystem.Void, true, nbt, tex2d, kind);
        var opts = ed.GetType("UnityEditor", "BuildOptions");
        if (!opts.Fields.Any(f => f.Name == "CleanBuildCache")) opts.Fields.Add(new FieldDefinition("CleanBuildCache", FieldAttributes.Public | FieldAttributes.Static | FieldAttributes.Literal | FieldAttributes.HasDefault, opts) { Constant = 128 });
        // ---- 6b. ShaderData.GetSerializedSubshader(int) (2021.2+; the 2021.1 name is GetSubshader)
        var sd = ed.GetType("UnityEditor", "ShaderData");
        var sub = sd != null ? sd.NestedTypes.FirstOrDefault(t => t.Name == "Subshader") : null;
        if (sd != null && sub != null) AddMethod(sd, "GetSerializedSubshader", sub, false, ed.TypeSystem.Int32);
        // ---- 7. AssetDatabase.SaveAssetIfDirty(Object) (2020.3.16 / 2021.1.17+), AudioImporterSampleSettings.preloadAudioData (2022.2 field)
        var uobj = ed.GetTypeReferences().First(t => t.FullName == "UnityEngine.Object");
        AddMethod(ed.GetType("UnityEditor", "AssetDatabase"), "SaveAssetIfDirty", ed.TypeSystem.Void, true, uobj);
        var ais = ed.GetType("UnityEditor", "AudioImporterSampleSettings");
        if (ais != null && !ais.Fields.Any(f => f.Name == "preloadAudioData")) ais.Fields.Add(new FieldDefinition("preloadAudioData", FieldAttributes.Public, ed.TypeSystem.Boolean));
        // ---- 8. UnityEditor members obsolete in Unity 6 (see 5b)
        MarkObsolete(ed.GetType("UnityEditor", "Lightmapping"), "giWorkflowMode", "Unity 6: obsolete; LightingSettings.autoGenerate decides on-demand bakes");
        MarkObsolete(ed.GetType("UnityEditor", "LightmapEditorSettings"), null, "Unity 2020+: use LightingSettings");
        edAsm.Write(Path.Combine(a[2], "UnityEditor.dll"));
        Console.WriteLine("RefPatch OK -> " + a[2]);
        return 0;
    }

    static TypeReference CoreType(string ns, string name) { return new TypeReference(ns, name, eng, eng.TypeSystem.CoreLibrary); }

    /// <summary>Adds [Obsolete(message)] to every property and method named `member` of `owner` (member null = the type itself), unless the
    /// reference already marks it. Unity 6 obsoletions the 2021.1 reference does not know (UNVERIFIED list, compile_check.sh header).</summary>
    static void MarkObsolete(TypeDefinition owner, string member, string message)
    {
        if (owner == null) return;
        var attrType = CoreType("System", "ObsoleteAttribute");
        var ctor = new MethodReference(".ctor", eng.TypeSystem.Void, attrType) { HasThis = true };
        ctor.Parameters.Add(new ParameterDefinition(eng.TypeSystem.String));
        Func<Mono.Collections.Generic.Collection<CustomAttribute>, bool> has = c => c.Any(x => x.AttributeType.Name == "ObsoleteAttribute");
        Action<Mono.Collections.Generic.Collection<CustomAttribute>> add = c =>
        {
            if (has(c)) return;
            var ca = new CustomAttribute(ctor); ca.ConstructorArguments.Add(new CustomAttributeArgument(eng.TypeSystem.String, message)); c.Add(ca);
        };
        if (member == null) { add(owner.CustomAttributes); return; }
        foreach (var p in owner.Properties.Where(x => x.Name == member)) add(p.CustomAttributes);
        foreach (var m in owner.Methods.Where(x => x.Name == member)) add(m.CustomAttributes);
    }

    static void Rename(ModuleDefinition m, string ns, string from, string to)
    {
        var t = m.GetType(ns, from);
        if (t != null && m.GetType(ns, to) == null) t.Name = to;
    }

    static TypeDefinition AddEnum(string ns, string name, params string[] values)
    {
        var e = new TypeDefinition(ns, name, TypeAttributes.Public | TypeAttributes.Sealed, CoreType("System", "Enum"));
        e.Fields.Add(new FieldDefinition("value__", FieldAttributes.Public | FieldAttributes.SpecialName | FieldAttributes.RTSpecialName, eng.TypeSystem.Int32));
        for (int i = 0; i < values.Length; i++)
            e.Fields.Add(new FieldDefinition(values[i], FieldAttributes.Public | FieldAttributes.Static | FieldAttributes.Literal | FieldAttributes.HasDefault, e) { Constant = i });
        eng.Types.Add(e);
        return e;
    }

    static TypeDefinition AddStruct(string ns, string name)
    {
        var t = new TypeDefinition(ns, name, TypeAttributes.Public | TypeAttributes.Sealed | TypeAttributes.SequentialLayout, CoreType("System", "ValueType"));
        t.Fields.Add(new FieldDefinition("raw", FieldAttributes.Private, eng.TypeSystem.Int32));
        eng.Types.Add(t);
        return t;
    }

    static void ThrowBody(MethodDefinition m)
    {
        var il = m.Body.GetILProcessor();
        il.Append(il.Create(OpCodes.Ldnull)); il.Append(il.Create(OpCodes.Throw));
    }

    static bool Exists(TypeDefinition owner, string name, int genericCount, TypeReference[] ps)
    {
        return owner.Methods.Any(x => x.Name == name && x.GenericParameters.Count == genericCount && x.Parameters.Count == ps.Length &&
                                      x.Parameters.Select(p => p.ParameterType.FullName).SequenceEqual(ps.Select(p => p.FullName)));
    }

    static void AddGenericFinder(TypeDefinition obj, string name, bool array, params TypeReference[] ps)
    {
        if (Exists(obj, name, 1, ps)) return;
        var m = new MethodDefinition(name, MethodAttributes.Public | MethodAttributes.Static | MethodAttributes.HideBySig, eng.TypeSystem.Void);
        var gp = new GenericParameter("T", m); gp.Constraints.Add(new GenericParameterConstraint(obj));
        m.GenericParameters.Add(gp);
        m.ReturnType = array ? (TypeReference)new ArrayType(gp) : gp;
        int i = 0; foreach (var p in ps) m.Parameters.Add(new ParameterDefinition("p" + (i++), ParameterAttributes.None, p));
        ThrowBody(m); obj.Methods.Add(m);
    }

    /// <summary>Instance method `T name<T>(ps)` without a constraint (GetComponentInParent<T>(bool) style).</summary>
    static void AddGenericInstance(TypeDefinition owner, string name, params TypeReference[] ps)
    {
        if (owner == null || Exists(owner, name, 1, ps)) return;
        var m = new MethodDefinition(name, MethodAttributes.Public | MethodAttributes.HideBySig, eng.TypeSystem.Void);
        var gp = new GenericParameter("T", m); m.GenericParameters.Add(gp); m.ReturnType = gp;
        int i = 0; foreach (var p in ps) m.Parameters.Add(new ParameterDefinition("p" + (i++), ParameterAttributes.None, p));
        ThrowBody(m); owner.Methods.Add(m);
    }

    static void AddMethod(TypeDefinition owner, string name, TypeReference ret, bool isStatic, params TypeReference[] ps)
    {
        if (Exists(owner, name, 0, ps)) return;
        var attrs = MethodAttributes.Public | MethodAttributes.HideBySig | (isStatic ? MethodAttributes.Static : 0);
        var m = new MethodDefinition(name, attrs, ret);
        int i = 0; foreach (var p in ps) m.Parameters.Add(new ParameterDefinition("p" + (i++), ParameterAttributes.None, p));
        ThrowBody(m); owner.Methods.Add(m);
    }

    static void AddStaticProperty(TypeDefinition owner, string name, TypeReference type)
    {
        if (owner == null || owner.Properties.Any(p => p.Name == name)) return;
        var get = new MethodDefinition("get_" + name, MethodAttributes.Public | MethodAttributes.Static | MethodAttributes.HideBySig | MethodAttributes.SpecialName, type); ThrowBody(get);
        var set = new MethodDefinition("set_" + name, MethodAttributes.Public | MethodAttributes.Static | MethodAttributes.HideBySig | MethodAttributes.SpecialName, eng.TypeSystem.Void);
        set.Parameters.Add(new ParameterDefinition("value", ParameterAttributes.None, type)); ThrowBody(set);
        owner.Methods.Add(get); owner.Methods.Add(set);
        owner.Properties.Add(new PropertyDefinition(name, PropertyAttributes.None, type) { GetMethod = get, SetMethod = set });
    }

    static void AddProperty(TypeDefinition owner, string name, TypeReference type)
    {
        if (owner == null || owner.Properties.Any(p => p.Name == name)) return;
        var get = new MethodDefinition("get_" + name, MethodAttributes.Public | MethodAttributes.HideBySig | MethodAttributes.SpecialName, type); ThrowBody(get);
        var set = new MethodDefinition("set_" + name, MethodAttributes.Public | MethodAttributes.HideBySig | MethodAttributes.SpecialName, eng.TypeSystem.Void);
        set.Parameters.Add(new ParameterDefinition("value", ParameterAttributes.None, type)); ThrowBody(set);
        owner.Methods.Add(get); owner.Methods.Add(set);
        var p = new PropertyDefinition(name, PropertyAttributes.None, type) { GetMethod = get, SetMethod = set };
        owner.Properties.Add(p);
    }
}
