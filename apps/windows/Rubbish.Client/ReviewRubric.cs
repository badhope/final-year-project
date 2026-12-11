using System.Text.Json.Nodes;

namespace Rubbish.Client;

public sealed record Criterion(string Key, string Label, int Weight);
public static class ReviewRubric
{
  public static readonly Criterion[] Academic = [new("question","主题与问题",20),new("argument","结构与逻辑",25),
        new("method","材料与写法",20),new("evidence","表达与完成度",20),new("integrity","规范与诚信",15)];
  public static readonly Criterion[] Absurd = [new("absurdity","荒诞度",20),new("concept","荒诞设定与原创",20),
        new("coherence","内部自洽",15),new("execution","一本正经的执行",20),new("material","材料与梗的可核查",15),new("voice","文风与节奏",10)];
  public static readonly Choice[] Recommendations = [new("accept","接受"),new("minor_revision","小改"),
        new("major_revision","大改"),new("reject","拒稿")];
  public static Criterion[] Criteria(string track) => track switch
  { "academic" => Academic, "absurd" => Absurd, _ => throw new InvalidDataException("请选择评审标准。") };

  public static JsonObject Report(JsonObject draft)
  {
    string track = draft.Text("track");
    var dimensions = new JsonObject();
    int weighted = 0, minimum = 100, integrity = -1;
    foreach (var criterion in Criteria(track))
    {
      var input = draft["dimensions"]?[criterion.Key];
      if (!int.TryParse(input.Text("score"), out int score) || score is < 0 or > 100)
        throw new InvalidDataException("请为「" + criterion.Label + "」填写 0 至 100 的整数。");
      var entry = new JsonObject { ["score"] = score };
      foreach (string field in new[] { "reason", "evidence", "suggestion" })
        if (input.Text(field).Length > 0) entry[field] = input.Text(field);
      dimensions[criterion.Key] = entry;
      weighted += score * criterion.Weight;
      minimum = Math.Min(minimum, score);
      if (criterion.Key == "integrity") integrity = score;
    }
    double total = Math.Round(weighted / 100.0, 1, MidpointRounding.AwayFromZero);
    if (integrity == 0) total = 0;
    else if (minimum is >= 50 and < 60) total = Math.Min(total, 79);
    string grade = minimum < 50 ? "NA" : total switch
    { >= 95 => "T1+", >= 90 => "T1", >= 80 => "Q1", >= 70 => "Q2", >= 60 => "Q3", >= 50 => "Q4", _ => "R" };
    if (!Recommendations.Any(r => r.Key == draft.Text("recommendation"))) throw new InvalidDataException("请选择评审建议。");
    var report = new JsonObject
    {
      ["recommendation"] = draft.Text("recommendation"),
      ["is_anonymous"] = draft["is_anonymous"]?.DeepClone() ?? true,
      ["scores"] = new JsonObject { ["rubric_version"] = "5.1", ["track"] = track, ["dimensions"] = dimensions, ["score"] = total, ["grade"] = grade },
      ["special_issue"] = draft["special_issue"]?.DeepClone() ?? false
    };
    foreach (var key in new[] { "comments_to_author", "comments_to_editor" })
    {
      var text = draft.Text(key);
      if (text.Length > 20000) throw new InvalidDataException("评审意见不能超过 20000 字。");
      if (text.Length > 0) report[key] = text;
    }
    if (report["special_issue"]!.GetValue<bool>())
    {
      string reason = draft.Text("special_issue_reason");
      if (reason.Length is < 10 or > 500) throw new InvalidDataException("特别篇理由应为 10 至 500 字。");
      report["special_issue_reason"] = reason;
    }
    return report;
  }
}
