// set_parameter's lookup by name on a Revit whose UI is not in English. Shown names are written with
// escapes: \u6807\u8bb0 is the shown name of Mark, \u6ce8\u91ca of Comments.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;

static class Program
{
    static readonly Guid FireRating = new("0f2c6f4e-9d3b-4c5a-8e21-7a6b5c4d3e2f");

    static void Check(bool ok, string message)
    {
        if (!ok) throw new Exception(message);
    }

    // An instance as on a Revit in another language: a member without an English label first, a value
    // outside the enum, a shared parameter, Mark, Comments, and a read-only Area.
    static Element Instance(long id) => new()
    {
        Id = new ElementId(id),
        All = new()
        {
            Parameter.Text("\u5185\u90e8", BuiltInParameter.NO_ENGLISH_LABEL),
            Parameter.Text("\u672a\u77e5", (BuiltInParameter)(-9999999)),
            new Parameter { Id = new(700), Definition = new InternalDefinition { Name = "Fire Rating" }, IsShared = true, GUID = FireRating },
            Parameter.Text("\u6807\u8bb0", BuiltInParameter.ALL_MODEL_MARK),
            Parameter.Text("\u6ce8\u91ca", BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS),
            Parameter.Text("\u9762\u79ef", BuiltInParameter.HOST_AREA_COMPUTED, readOnly: true),
        },
    };

    static Document Model()
    {
        var doc = new Document();
        foreach (var element in new[] { Instance(101), Instance(105) })
            doc.Elements[element.Id.Value] = element;
        // Two members whose English label is Mark.
        doc.Elements[102] = new Element
        {
            Id = new ElementId(102),
            All = new() { Parameter.Text("\u6807\u8bb0", BuiltInParameter.ALL_MODEL_MARK),
                          Parameter.Text("\u7f16\u53f7", BuiltInParameter.DOOR_NUMBER) },
        };
        // More writable parameters than the refusal lists.
        var many = new Element { Id = new ElementId(103) };
        for (int n = 22; n >= 1; n--)
            many.All.Add(Parameter.Text("Param " + n.ToString("00"), Enum.Parse<BuiltInParameter>("P" + n.ToString("00"))));
        doc.Elements[103] = many;
        doc.Elements[104] = new ElementType { Id = new ElementId(104) };
        foreach (long id in new long[] { 106, 107, 108, 109 })
        {
            var element = Instance(id);
            doc.Elements[id] = element;
            if (id >= 108)
                element.get_Parameter(BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS).Definition.Name = "Comments";
            if (id == 106 || id == 108)
                element.get_Parameter(FireRating).Definition.Name = "Comments";
            if (id == 107)
                element.All.Add(new Parameter { Id = new(701), Definition = new InternalDefinition { Name = "Comments" } });
        }
        return doc;
    }

    static string Value(Document doc, long id, BuiltInParameter member) => doc.Elements[id].get_Parameter(member).AsString();

    static void Changed(string name, Func<Document, object> run, long[] ids, BuiltInParameter member, string value)
    {
        LabelUtils.Calls.Clear();
        var doc = Model();
        var body = JsonSerializer.SerializeToElement(run(doc));
        Check(body.GetProperty("Status").GetString() == "Changed", name + ": status");
        Check(body.GetProperty("ElementIds").EnumerateArray().Select(e => e.GetInt64()).SequenceEqual(ids), name + ": ids");
        foreach (long id in ids)
            Check(Value(doc, id, member) == value, name + ": value of " + id + " is " + Value(doc, id, member));
        Check(LabelUtils.Calls.Values.All(c => c == 1), name + ": a label was looked up twice");
        Console.WriteLine("PASS " + name);
    }

    static void Refused(string name, Func<Document, object> run, params string[] parts)
    {
        LabelUtils.Calls.Clear();
        var doc = Model();
        try { run(doc); }
        catch (InvalidOperationException ex) when (ex.Message.StartsWith("REFUSED: Nothing was changed: "))
        {
            foreach (string part in parts)
                Check(ex.Message.Contains(part), name + ": " + ex.Message + " lacks " + part);
            Check(doc.Elements.Values.SelectMany(e => e.All).All(p => !p.HasValue), name + ": something was set");
            Console.WriteLine("PASS " + name);
            return;
        }
        throw new Exception(name + ": expected a refusal");
    }

    public static void Main()
    {
        Changed("english name on another UI language", Rendered.EnglishMark, new long[] { 101 }, BuiltInParameter.ALL_MODEL_MARK, "D-01");
        Changed("english name ignores case", Rendered.EnglishComments, new long[] { 101 }, BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS, "Seen");
        Changed("shown name as before", Rendered.ShownMark, new long[] { 101 }, BuiltInParameter.ALL_MODEL_MARK, "D-02");
        Changed("identifier as before", Rendered.ByMember, new long[] { 101 }, BuiltInParameter.ALL_MODEL_MARK, "D-03");
        Changed("labels looked up once for two elements", Rendered.TwoElements, new long[] { 101, 105 }, BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS, "Both");
        Refused("shared name and English label", Rendered.SharedCollision,
                "106: 2 parameters", "ALL_MODEL_INSTANCE_COMMENTS", FireRating.ToString());
        Refused("project name and English label", Rendered.ProjectCollision,
                "107: 2 parameters", "ALL_MODEL_INSTANCE_COMMENTS", "701");
        Refused("same collision on English UI", Rendered.EnglishCollision,
                "108: 2 parameters", "ALL_MODEL_INSTANCE_COMMENTS", FireRating.ToString());
        Changed("same parameter matches both names", Rendered.SameParameter, new long[] { 109 },
                BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS, "x");
        Refused("two members with one english label", Rendered.Ambiguous,
                "102: 2 parameters are named \"Mark\" (ALL_MODEL_MARK, DOOR_NUMBER); use the BuiltInParameter identifier or the shared parameter GUID");
        Refused("english name of a read-only parameter", Rendered.ReadOnlyEnglish, "101: \"Area\" is read-only there");
        Refused("unknown name lists the writable parameters", Rendered.Unknown,
                "101: has no instance parameter \"Nope\" (type parameters are not changed by this tool). "
                + "Writable instance parameters of element 101: Fire Rating (" + FireRating + "), \u5185\u90e8 (NO_ENGLISH_LABEL), "
                + "\u672a\u77e5, \u6807\u8bb0 (ALL_MODEL_MARK), \u6ce8\u91ca (ALL_MODEL_INSTANCE_COMMENTS).");
        var first20 = string.Join(", ", Enumerable.Range(1, 20).Select(n => "Param " + n.ToString("00") + " (P" + n.ToString("00") + ")"));
        Refused("the list stops at twenty", Rendered.Capped, "Writable instance parameters of element 103: " + first20 + ", and 2 more.");
        Refused("the list is of the first element without the parameter", Rendered.MissingOnSecond,
                "1 of 2 selected elements", "102: has no instance parameter \"Comments\"",
                "Writable instance parameters of element 102: \u6807\u8bb0 (ALL_MODEL_MARK), \u7f16\u53f7 (DOOR_NUMBER).");
        Refused("a type is still refused", Rendered.Type, "104 is a type");
        Console.WriteLine("PASS set_parameter english names");
    }
}
