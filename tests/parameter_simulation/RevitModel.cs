// Offline stand-ins for the Revit API members set_parameter uses. A model on a Revit whose UI is in
// another language: the names Definition.Name shows are not English, LabelUtils knows the English labels.
// The rendered snippet already imports System, System.Linq and System.Collections.Generic.
global using Autodesk.Revit.DB;
global using Autodesk.Revit.UI;
using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;

namespace Autodesk.Revit.Exceptions
{
    class ArgumentException : Exception { public ArgumentException(string m) : base(m) { } }
    class ArgumentNullException : ArgumentException { public ArgumentNullException(string m) : base(m) { } }
    class InvalidOperationException : Exception { public InvalidOperationException(string m) : base(m) { } }
}

enum BuiltInParameter
{
    INVALID = -1,
    ALL_MODEL_MARK = -1001203,
    DOOR_NUMBER = -1001204,
    ALL_MODEL_INSTANCE_COMMENTS = -1010106,
    HOST_AREA_COMPUTED = -1002000,
    NO_ENGLISH_LABEL = -1002001,
    P01 = -2000001, P02 = -2000002, P03 = -2000003, P04 = -2000004, P05 = -2000005,
    P06 = -2000006, P07 = -2000007, P08 = -2000008, P09 = -2000009, P10 = -2000010,
    P11 = -2000011, P12 = -2000012, P13 = -2000013, P14 = -2000014, P15 = -2000015,
    P16 = -2000016, P17 = -2000017, P18 = -2000018, P19 = -2000019, P20 = -2000020,
    P21 = -2000021, P22 = -2000022,
}
namespace Autodesk.Revit.ApplicationServices
{
    enum LanguageType { Unknown, English_USA, Chinese_Simplified }
}
enum StorageType { None, Integer, Double, String, ElementId }
namespace Autodesk.Revit.DB
{
    enum UnitTypeId { Millimeters }
}

static class LabelUtils
{
    // Every member this model knows, by its English label. A member without a label throws, as the
    // API documents (InvalidOperationException); a value outside the enum is a pack error here.
    public static readonly Dictionary<BuiltInParameter, int> Calls = new();
    public static string GetLabelFor(BuiltInParameter member, Autodesk.Revit.ApplicationServices.LanguageType language)
    {
        if (language != Autodesk.Revit.ApplicationServices.LanguageType.English_USA)
            throw new Exception("the pack asked for a label in " + language);
        if (!Enum.IsDefined(typeof(BuiltInParameter), member))
            throw new Exception("the pack asked for the label of an undefined member " + (int)member);
        Calls[member] = Calls.GetValueOrDefault(member) + 1;
        switch (member)
        {
            case BuiltInParameter.ALL_MODEL_MARK: return "Mark";
            case BuiltInParameter.DOOR_NUMBER: return "Mark";
            case BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS: return "Comments";
            case BuiltInParameter.HOST_AREA_COMPUTED: return "Area";
            case BuiltInParameter.NO_ENGLISH_LABEL:
            case BuiltInParameter.INVALID:
                throw new Autodesk.Revit.Exceptions.InvalidOperationException("The BuiltInParameter cannot be found.");
            default: return "Extra " + member.ToString().Substring(1);
        }
    }
}

static class UnitUtils
{
    public static double ConvertToInternalUnits(double value, UnitTypeId unit) => value / 304.8;
}

class ForgeTypeId
{
    readonly string id;
    public ForgeTypeId(string id) { this.id = id; }
    public override bool Equals(object other) => other is ForgeTypeId f && f.id == id;
    public override int GetHashCode() => id.GetHashCode();
}
static class SpecTypeId
{
    public static class Boolean { public static readonly ForgeTypeId YesNo = new("yesno"); }
    public static class String { public static readonly ForgeTypeId Text = new("text"); }
    public static readonly ForgeTypeId Length = new("length");
    public static readonly ForgeTypeId Number = new("number");
}

record ElementId(long Value)
{
    public static readonly ElementId InvalidElementId = new(-1);
    public override string ToString() => Value.ToString();
    public static bool TryParse(string text, out ElementId id)
    {
        id = long.TryParse(text, out long n) ? new ElementId(n) : null;
        return id != null;
    }
}

class Definition
{
    public string Name;
    public ForgeTypeId Spec = SpecTypeId.String.Text;
    public ForgeTypeId GetDataType() => Spec;
}
// On an element every parameter's Definition is an InternalDefinition; a shared or project parameter
// has BuiltInParameter.INVALID.
class InternalDefinition : Definition { public BuiltInParameter BuiltInParameter = BuiltInParameter.INVALID; }

class Parameter
{
    public Definition Definition;
    public ElementId Id;
    public StorageType StorageType = StorageType.String;
    public bool IsReadOnly, IsShared;
    public Guid GUID;
    string text;
    public bool HasValue => text != null;
    public string AsString() => text;
    public int AsInteger() => 0;
    public double AsDouble() => 0;
    public ElementId AsElementId() => ElementId.InvalidElementId;
    public bool Set(string value) { text = value; return true; }
    public bool Set(int value) => false;
    public bool Set(double value) => false;
    public bool Set(ElementId value) => false;

    public static Parameter Text(string shown, BuiltInParameter member, bool readOnly = false) =>
        new() { Id = new((long)member), Definition = new InternalDefinition { Name = shown, BuiltInParameter = member }, IsReadOnly = readOnly };
}

// Revit's ParameterSet is a non-generic collection.
class ParameterSet : IEnumerable
{
    readonly List<Parameter> items;
    public ParameterSet(List<Parameter> items) { this.items = items; }
    public IEnumerator GetEnumerator() => items.GetEnumerator();
}

class Element
{
    public ElementId Id;
    public List<Parameter> All = new();
    public ParameterSet Parameters => new(All);
    public Parameter get_Parameter(BuiltInParameter member) =>
        All.FirstOrDefault(p => ((InternalDefinition)p.Definition).BuiltInParameter == member);
    public Parameter get_Parameter(Guid guid) => All.FirstOrDefault(p => p.IsShared && p.GUID == guid);
    // Revit matches the name the UI shows.
    public IList<Parameter> GetParameters(string name) => All.Where(p => p.Definition.Name == name).ToList();
}
class ElementType : Element { }

class Selection { public ICollection<ElementId> GetElementIds() => new List<ElementId>(); }
namespace Autodesk.Revit.UI
{
    class UIDocument
    {
        public UIDocument(Document document) { }
        public Selection Selection => new();
    }
}

class Document
{
    public Dictionary<long, Element> Elements = new();
    public Element GetElement(ElementId id) => Elements.GetValueOrDefault(id.Value);
    public void Regenerate() { }
}
