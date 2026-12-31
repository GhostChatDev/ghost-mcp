// Used by code-in-skills-test.py. Reads blocks.json [{id, guide, kind: "unity"|"godot"|"plain", code}] and says what Microsoft's compiler finds in each, as id|line|code|message.
using System.Text.Json; using Microsoft.CodeAnalysis; using Microsoft.CodeAnalysis.CSharp;
var home = Environment.GetEnvironmentVariable("NUGET_PACKAGES") ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".nuget", "packages");
IEnumerable<MetadataReference> Dlls(params string[] at) { var d = Path.Combine(new[] { home }.Concat(at).ToArray()); return Directory.Exists(d) ? Directory.GetFiles(d, "*.dll").Select(f => (MetadataReference)MetadataReference.CreateFromFile(f)) : []; }
var net = ((string)AppContext.GetData("TRUSTED_PLATFORM_ASSEMBLIES")!).Split(Path.PathSeparator).Where(f => Path.GetFileName(f) is var n && (n.StartsWith("System.") || n is "mscorlib.dll" or "netstandard.dll") ).Select(f => (MetadataReference)MetadataReference.CreateFromFile(f)).ToList();
var unity = net.Concat(Dlls("unityengine.modules", "2021.3.33", "lib", "netstandard2.0")).ToList(); if (Directory.Exists(Path.Combine(home, "unity3d.sdk", "2021.1.14.1", "lib"))) unity.Add(MetadataReference.CreateFromFile(Path.Combine(home, "unity3d.sdk", "2021.1.14.1", "lib", "UnityEditor.dll")));
var godot = net.Concat(Dlls("godotsharp", "4.8.0", "lib", "net10.0")).Concat(Dlls("godotsharpeditor", "4.8.0", "lib", "net10.0")).ToList();
Console.WriteLine($"#refs unity {unity.Count - net.Count} godot {godot.Count - net.Count}");
var opt = new CSharpCompilationOptions(OutputKind.DynamicallyLinkedLibrary, allowUnsafe: true, nullableContextOptions: NullableContextOptions.Disable); var how = new CSharpParseOptions(LanguageVersion.Latest, preprocessorSymbols: ["UNITY_EDITOR", "ENABLE_INPUT_SYSTEM", "UNITY_6000_0_OR_NEWER"]);
var all = JsonSerializer.Deserialize<List<Block>>(File.ReadAllText(args[0]))!;
foreach (var b in all) {
  var lib = b.kind == "godot" ? "using Godot;" : b.kind == "unity" ? "using UnityEngine; using UnityEngine.Events; using UnityEngine.SceneManagement; using UnityEditor; using Object = UnityEngine.Object; using Random = UnityEngine.Random;" : ""; var self = b.kind == "godot" ? "Node3D" : b.kind == "unity" ? "MonoBehaviour" : "object";
  var lines = b.code.Split('\n'); var uses = string.Join("\n", lines.Select(l => System.Text.RegularExpressions.Regex.IsMatch(l, @"^\s*using [\w.= ]+;") ? l : "")); var rest = string.Join("\n", lines.Select(l => System.Text.RegularExpressions.Regex.IsMatch(l, @"^\s*using [\w.= ]+;") ? "" : l));
  var pre = "using System; using System.Collections; using System.Collections.Generic; using System.Linq; using System.Threading; using System.Threading.Tasks; " + lib;
  // as a file, as the inside of a class, as the inside of a method: the way with the fewest slips of writing is how it was meant
  var ways = new[] { (pre + "\n" + b.code, 1), (pre + uses.Replace("\n", " ") + $" public partial class Block : {self} {{\n" + rest + "\n}", 1), (pre + uses.Replace("\n", " ") + $" public partial class Block : {self} {{ void Inside() {{\n" + rest + "\n} }", 1), (pre + uses.Replace("\n", " ") + $" public partial class Block : {self} {{ async Task Inside() {{\n" + rest + "\n} }", 1) };
  var best = ways.Select(w => (w, t: CSharpSyntaxTree.ParseText(w.Item1, how))).OrderBy(x => x.t.GetDiagnostics().Count(d => d.Severity == DiagnosticSeverity.Error) + (x.t.GetRoot().ChildNodes().Any(n => n is Microsoft.CodeAnalysis.CSharp.Syntax.GlobalStatementSyntax) ? 0.5 : 0)).First();
  // the classes that other examples of the same guide show, when they are whole: then calls between them are checked too
  var mine = Names(best.t); var near = new List<SyntaxTree>();
  foreach (var o in all.Where(o => o != b && o.guide == b.guide && o.kind == b.kind)) {
    var tree = CSharpSyntaxTree.ParseText(pre + "\n" + o.code, how); if (tree.GetDiagnostics().Any(d => d.Severity == DiagnosticSeverity.Error) || tree.GetRoot().ChildNodes().Any(n => n is Microsoft.CodeAnalysis.CSharp.Syntax.GlobalStatementSyntax)) continue;
    var names = Names(tree); if (names.Count == 0 || names.Overlaps(mine)) continue; mine.UnionWith(names); near.Add(tree);
  }
  var made = CSharpCompilation.Create("b", near.Prepend(best.t), b.kind == "godot" ? godot : b.kind == "unity" ? unity : net, opt);
  foreach (var d in made.GetDiagnostics().Where(d => d.Location.SourceTree == best.t).Where(d => d.Severity == DiagnosticSeverity.Error || d.Id is "CS0618" or "CS0612" or "CS0619"))
    Console.WriteLine($"{b.id}|{d.Location.GetLineSpan().StartLinePosition.Line}|{d.Id}|{d.GetMessage().Replace("\n", " ")}");
}
static HashSet<string> Names(SyntaxTree t) => t.GetRoot().DescendantNodes().OfType<Microsoft.CodeAnalysis.CSharp.Syntax.BaseTypeDeclarationSyntax>().Select(n => n.Identifier.Text).ToHashSet();
record Block(string id, string guide, string kind, string code);
