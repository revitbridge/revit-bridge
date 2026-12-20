// Lengths are in mm. The nominal wall height does not describe an edited profile.
// Regeneration updates the location and facing and can restore the family sill.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;

namespace Autodesk.Revit.DB.Structure { enum StructuralType { NonStructural } }
namespace Autodesk.Revit.Exceptions {
    class ArgumentException : Exception { public ArgumentException(string message) : base(message) { } }
    class ArgumentNullException : ArgumentException { public ArgumentNullException(string message) : base(message) { } }
    class InvalidOperationException : Exception { public InvalidOperationException(string message) : base(message) { } }
}
enum BuiltInCategory : long { OST_Doors, OST_Windows }
enum BuiltInParameter { DOOR_WIDTH, FAMILY_WIDTH_PARAM, WINDOW_WIDTH, DOOR_HEIGHT, FAMILY_HEIGHT_PARAM,
                        WINDOW_HEIGHT, INSTANCE_SILL_HEIGHT_PARAM, INSTANCE_HEAD_HEIGHT_PARAM,
                        WALL_BASE_CONSTRAINT, WALL_BASE_OFFSET, WALL_USER_HEIGHT_PARAM }
enum WallKind { Basic, Curtain, Stacked }
enum StorageType { Double, ElementId }
enum FamilyPlacementType { OneLevelBasedHosted }
enum UnitTypeId { Millimeters }
static class UnitUtils {
    public static double ConvertToInternalUnits(double n, UnitTypeId _) => n;
    public static double ConvertFromInternalUnits(double n, UnitTypeId _) => n;
}
record ElementId(long Id) { public override string ToString() => Id.ToString(); }
record XYZ(double X, double Y, double Z) {
    public static bool IsWithinLengthLimits(XYZ _) => true;
    public double DistanceTo(XYZ p) => Math.Sqrt(Math.Pow(X-p.X, 2) + Math.Pow(Y-p.Y, 2) + Math.Pow(Z-p.Z, 2));
}
record IntersectionResult(XYZ XYZPoint);
class Curve {
    public double Length => 5000;
    public XYZ Evaluate(double f, bool _) => new(f * Length, 0, 0);
    public XYZ GetEndPoint(int i) => Evaluate(i, true);
    public IntersectionResult Project(XYZ p) => new(new XYZ(p.X, 0, 0));
}
class Line : Curve { }
class Arc : Curve { }
record LocationCurve(Curve Curve);
record LocationPoint(XYZ Point);
class Parameter {
    double value;
    readonly ElementId id;
    public Parameter(double n) { value = n; }
    public Parameter(ElementId e) { id = e; }
    public bool HasValue { get; set; } = true;
    public StorageType StorageType => id != null ? StorageType.ElementId : StorageType.Double;
    public bool IsReadOnly => false;
    public double AsDouble() => value;
    public ElementId AsElementId() => id;
    public bool Set(double n) { value = n; return true; }
}
class Element {
    public ElementId Id;
    public string Name;
    public object Location;
    public Dictionary<BuiltInParameter, Parameter> Parameters = new();
    public Parameter get_Parameter(BuiltInParameter key) => Parameters.GetValueOrDefault(key);
}
class Level : Element { public double ProjectElevation; }
class WallType { public WallKind Kind => WallKind.Basic; }
class Wall : Element {
    public WallType WallType = new();
    public ElementId LevelId = new(1);
    public double Width => 200;
    // Based on level Base (elevation 0) with no offset, 6000 high.
    public Wall() { Range(1, 0, 6000); }
    public void Range(long baseLevel, double offset, double height) {
        Parameters[BuiltInParameter.WALL_BASE_CONSTRAINT] = new(new ElementId(baseLevel));
        Parameters[BuiltInParameter.WALL_BASE_OFFSET] = new(offset);
        Parameters[BuiltInParameter.WALL_USER_HEIGHT_PARAM] = new(height);
    }
}
class Family { public FamilyPlacementType FamilyPlacementType => FamilyPlacementType.OneLevelBasedHosted; }
class FamilySymbol : Element {
    public string FamilyName => "Family";
    public Family Family = new();
    public bool IsActive = true;
    public bool Activated;
    public void Activate() { Activated = true; IsActive = true; }
}
class FamilyInstance : Element {
    public Wall Host;
    public bool CanFlipFacing => true;
    public bool Flipped;
    public bool flipFacing() { Flipped = true; return true; }
}
class FilteredElementCollector : List<Element> {
    public FilteredElementCollector(Document d) : base(new Element[] { d.Symbol, d.Base, d.Upper }) { }
    public FilteredElementCollector OfClass(Type t) { RemoveAll(e => !t.IsInstanceOfType(e)); return this; }
    public FilteredElementCollector OfCategory(BuiltInCategory _) => this;
}
class Application { public double ShortCurveTolerance => 0.01; }
class Document {
    public Wall Wall = new() { Id = new(101), Location = new LocationCurve(new Arc()) };
    public Level Base = new() { Id = new(1), Name = "Base" };
    public Level Upper = new() { Id = new(2), Name = "Upper", ProjectElevation = 3000 };
    public FamilySymbol Symbol = new() { Id = new(7), Name = "Opening" };
    public FamilyInstance Instance;
    public XYZ Asked;
    public Application Application = new();
    public bool RejectPlacement, WrongHost, MissingSill;
    public double? SillAtCreation;     // the family's default sill, instead of the one the point asked for
    public bool ClampSill;             // the family puts its default sill back on regeneration
    public bool PointAvailable = true;
    public bool PlaceAsAsked;          // otherwise the family shifts the insertion point
    public int Regenerations;
    public Document Create => this;
    public Element GetElement(ElementId id) =>
        id == Wall.Id ? Wall : id == Base.Id ? Base : id == Upper.Id ? Upper : null;
    XYZ Placed() => PlaceAsAsked ? Asked : new(Asked.X - (Instance.Flipped ? 42 : 35), Asked.Y + 12, Asked.Z);
    public FamilyInstance NewFamilyInstance(XYZ p, FamilySymbol symbol, Wall wall, Level level, Autodesk.Revit.DB.Structure.StructuralType usage) {
        if (!symbol.IsActive) throw new Exception("the type was placed before it was activated");
        if (RejectPlacement) throw new Autodesk.Revit.Exceptions.ArgumentException("Cannot cut this host.");
        Asked = p;
        Instance = new FamilyInstance { Id = new(201), Host = WrongHost ? null : wall };
        if (PointAvailable) Instance.Location = new LocationPoint(new XYZ(0, 0, 0));
        if (!MissingSill) Instance.Parameters[BuiltInParameter.INSTANCE_SILL_HEIGHT_PARAM] = new(SillAtCreation ?? p.Z - level.ProjectElevation);
        return Instance;
    }
    public void Regenerate() {
        Regenerations++;
        if (Instance == null) return;
        if (PointAvailable) Instance.Location = new LocationPoint(Placed());
        var sill = Instance.get_Parameter(BuiltInParameter.INSTANCE_SILL_HEIGHT_PARAM);
        if (ClampSill) sill.Set(SillAtCreation ?? 0);
    }
}
class Program {
    static void Expect(bool ok, string what) { if (!ok) throw new Exception("Unexpected: " + what); }
    static void Refused(Document doc, string message, bool beforePlacement, Func<Document, object> run = null) {
        try { (run ?? Rendered.Default)(doc); }
        catch (InvalidOperationException ex) when (ex.Message.StartsWith("REFUSED:") && ex.Message.Contains(message)) {
            Expect(beforePlacement == (doc.Instance == null), "refused at the wrong step: " + message); return;
        }
        throw new Exception("Expected refusal: " + message);
    }
    static void Failed(Document doc, string message, Func<Document, object> run) {
        try { run(doc); }
        catch (InvalidOperationException ex) when (!ex.Message.StartsWith("REFUSED:") && ex.Message.StartsWith(message)) { return; }
        throw new Exception("Expected failure: " + message);
    }
    static JsonElement Placed(Document doc, Func<Document, object> run, int regenerations, string what) {
        var result = JsonSerializer.SerializeToElement(run(doc));
        Expect(doc.Regenerations == regenerations, what + ": " + doc.Regenerations + " regenerations, not " + regenerations);
        return result;
    }
    public static void Main() {
        var gable = new Document();
        gable.Wall.Range(1, 0, 2800);
        var high = Placed(gable, Rendered.High, 1, "gable");
        Expect(gable.Asked.Z == 3000 && high.GetProperty("HostId").GetInt64() == 101, "gable placement");
        Console.WriteLine("PASS nominal wall height does not limit placement");
        Refused(new Document { RejectPlacement = true }, "Cannot cut this host.", true);
        Failed(new Document { WrongHost = true }, "Revit did not place", Rendered.Default);
        Console.WriteLine("PASS Revit placement refusal and host readback");

        var doc = new Document();
        var result = Placed(doc, Rendered.Default, 1, "default");
        bool window = result.TryGetProperty("HeightChecked", out _);
        bool point = result.TryGetProperty("ZMm", out _);        // create_window reports the point on the wall
        var probe = new Document { SillAtCreation = 915 };       // does the Sill case set a sill (not create_door)
        Rendered.Sill(probe);
        bool sill = probe.Instance.get_Parameter(BuiltInParameter.INSTANCE_SILL_HEIGHT_PARAM).AsDouble() != 915;
        Expect(result.GetProperty("SillHeightMm").GetDouble() == (window ? 900 : 0), "default sill");
        if (window) Expect(!result.GetProperty("HeightChecked").GetBoolean(), "height check claimed");
        Expect(result.GetProperty("HostId").GetInt64() == 101 && doc.Asked.X == 1500, "host and asked point");
        Expect(result.GetProperty("XMm").GetDouble() == (point ? 1465 : 1500), "X");
        Expect(result.GetProperty("YMm").GetDouble() == (point ? 12 : 0), "Y");
        if (point) Expect(result.GetProperty("ZMm").GetDouble() == (window ? 900 : 0), "Z");
        Console.WriteLine("PASS default placement and final point");

        var upper = new Document();
        // create_window returns the wall point, so a flip alone needs no further regeneration.
        result = Placed(upper, Rendered.Upper, point ? 2 : 1, "flip");
        Expect(result.GetProperty("Level").GetString() == "Upper" && upper.Instance.Flipped, "level and flip");
        if (point) {
            Expect(result.GetProperty("XMm").GetDouble() == 1458 && result.GetProperty("YMm").GetDouble() == 12, "XY after flip");
            Expect(result.GetProperty("ZMm").GetDouble() == upper.Asked.Z, "Z after flip");
            Console.WriteLine("PASS actual XYZ after flip");
        }
        Console.WriteLine("PASS cross-level placement and flip");

        var inactive = new Document();
        inactive.Symbol.IsActive = false;
        Placed(inactive, Rendered.Default, 2, "inactive type");
        Expect(inactive.Symbol.Activated, "activation");
        var combined = new Document { SillAtCreation = sill ? 915 : null };
        combined.Symbol.IsActive = false;
        Placed(combined, Rendered.Upper, 3, "activation, placement and changes");
        Console.WriteLine("PASS one extra regeneration for type activation");

        if (sill) {
            // The new instance has the family's default sill: the pack sets it, regenerates once, reads it back.
            var set = new Document { SillAtCreation = 915 };
            result = Placed(set, Rendered.Sill, 2, "sill set");
            Expect(set.Instance.get_Parameter(BuiltInParameter.INSTANCE_SILL_HEIGHT_PARAM).AsDouble() == 300, "sill value");
            Expect(result.GetProperty("SillHeightMm").GetDouble() == 300, "reported sill");
            Placed(new Document(), Rendered.Sill, 1, "sill already held");
            var clamped = new Document { SillAtCreation = 915, ClampSill = true };
            if (window) Failed(clamped, "Revit did not keep the sill height", Rendered.Sill);
            else Refused(clamped, "did not keep the requested sill height", false, Rendered.Sill);
            Expect(clamped.Regenerations == 2, "regeneration after placement and after setting the sill");
            Console.WriteLine("PASS one extra regeneration for a changed sill");
        }

        if (point) Refused(new Document { PointAvailable = false }, "location", false);
        if (window) return;
        var familySill = Placed(new Document { SillAtCreation = 25 }, Rendered.Default, 1, "family sill");
        Expect(familySill.GetProperty("SillHeightMm").GetDouble() == 25, "actual door sill");
        var noSill = Placed(new Document { MissingSill = true }, Rendered.Default, 1, "no sill");
        Expect(noSill.GetProperty("SillHeightMm").ValueKind == JsonValueKind.Null, "unavailable door sill");

        // No activation or subsequent edit can mask a missing regeneration after placement.
        var atBase = new Document { PlaceAsAsked = true };
        if (sill) atBase.Wall.Range(1, 725, 2275);
        result = Placed(atBase, Rendered.AtBase, 1, "door at wall bottom");
        Expect(result.GetProperty("Status").GetString() == "Created", "door fits at wall bottom");
        Expect(result.GetProperty("XMm").GetDouble() == 1500, "door X after placement");
        Expect(result.GetProperty("ZMm").GetDouble() == (sill ? 725 : 0), "door bottom after placement");
        Console.WriteLine("PASS door at wall bottom reports X 1500");
    }
}
