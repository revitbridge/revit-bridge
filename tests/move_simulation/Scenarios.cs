// Offline model in mm. Revit may silently ignore a non-spatial element.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;

namespace Autodesk.Revit.Exceptions {
    class ArgumentException : Exception { }
    class ArgumentNullException : ArgumentException { }
    class InvalidOperationException : Exception { }
}
enum BuiltInCategory : long { }
enum UnitTypeId { Millimeters }
static class UnitUtils {
    public static double ConvertToInternalUnits(double n, UnitTypeId _) => n;
    public static double ConvertFromInternalUnits(double n, UnitTypeId _) => n;
}
record ElementId(long Id) { public override string ToString() => Id.ToString(); }
record XYZ(double X, double Y, double Z) {
    public static XYZ operator +(XYZ a, XYZ b) => new(a.X + b.X, a.Y + b.Y, a.Z + b.Z);
    public static XYZ operator -(XYZ a, XYZ b) => new(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
    public static bool IsWithinLengthLimits(XYZ p) => true;
    public double GetLength() => Math.Sqrt(X * X + Y * Y + Z * Z);
    public double DistanceTo(XYZ p) => (this - p).GetLength();
}
class Location { }
class LocationPoint : Location { public XYZ Point = new(0, 0, 0); }
class Curve { public XYZ GetEndPoint(int i) => new(0, 0, 0); }
class LocationCurve : Location { public Curve Curve; }
class Element { public Location Location; public bool Pinned => false; }
class ElementType : Element { }
class View : Element { }
class Level : Element { }
class Grid : Element { }
class Floor : Element { }
class RoofBase : Element { }
class Ceiling : Element { }
class UIDocument {
    public UIDocument(Document document) { }
    public UIDocument Selection => this;
    public List<ElementId> GetElementIds() => new();
}
class Document {
    public readonly Dictionary<long, Element> Elements = new() {
        [1] = new Element { Location = new LocationPoint() },
        [2] = new Floor(), [3] = new RoofBase(), [4] = new Ceiling(),
        [5] = new Element { Location = new Location() },
    };
    public List<long> Submitted = new();
    public Element GetElement(ElementId id) => Elements.GetValueOrDefault(id.Id) ?? new Element();
    public void Regenerate() { }
}
static class ElementTransformUtils {
    public static void MoveElements(Document doc, ICollection<ElementId> ids, XYZ vector) {
        foreach (var id in ids) {
            doc.Submitted.Add(id.Id);
            if (doc.GetElement(id).Location is LocationPoint p) p.Point += vector;
        }
    }
}
class Program {
    public static void Main() {
        var doc = new Document();
        try { Rendered.Invalid(doc); }
        catch (InvalidOperationException ex) when (ex.Message.StartsWith("REFUSED:")) {
            if (doc.Submitted.Count == 0 && Enumerable.Range(11, 6).All(id => ex.Message.Contains(id.ToString())))
                Console.WriteLine("PASS refused all six ids before moving");
        }

        doc = new Document();
        var result = JsonSerializer.SerializeToElement(Rendered.Mixed(doc));
        var point = JsonSerializer.SerializeToElement(Rendered.Point(new Document()));
        if (doc.Submitted.SequenceEqual(new long[] { 1, 2, 3, 4, 5 })
            && result.GetProperty("Status").GetString() == "Submitted (position not read back)"
            && result.GetProperty("PositionNotReadBackIds").EnumerateArray().Select(id => id.GetInt64())
                .SequenceEqual(new long[] { 2, 3, 4, 5 })
            && point.GetProperty("Status").GetString() == "Moved"
            && point.GetProperty("PositionNotReadBackIds").GetArrayLength() == 0)
            Console.WriteLine("PASS submitted hosts and verified point");
    }
}
