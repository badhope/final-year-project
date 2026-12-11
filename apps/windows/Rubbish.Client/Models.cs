using System.Globalization;
using System.Net;
using System.Text.Json.Nodes;

namespace Rubbish.Client;

public sealed class Session
{
  public long UserId { get; init; }
  public required string Username { get; init; }
  public required string Access { get; init; }
  public required string Refresh { get; init; }

  public static Session Parse(JsonNode node)
  {
    var session = new Session
    {
      UserId = node.Id("user_id"),
      Username = node.Text("username"),
      Access = node.Text("access_token"),
      Refresh = node.Text("refresh_token")
    };
    if (session.UserId <= 0 || session.Access.Length == 0 || session.Refresh.Length == 0)
      throw new InvalidDataException("登录响应缺少会话信息。");
    return session;
  }
}

public interface ISessionStore
{
  Task<Session?> LoadAsync();
  Task SaveAsync(Session? session);
}

public sealed class JournalException(HttpStatusCode status, string reason) : Exception(reason)
{
  public HttpStatusCode Status { get; } = status;
}

public static class JsonFields
{
  public static string Text(this JsonNode? obj, string field) => obj?[field]?.ToString().Trim() ?? "";
  public static long Id(this JsonNode? obj, string field = "id") =>
      long.TryParse(obj.Text(field), NumberStyles.Integer, CultureInfo.InvariantCulture, out var value) ? value : 0;
  public static IEnumerable<JsonObject> Rows(this JsonNode? obj, string field) =>
      obj?[field] is JsonArray rows ? rows.OfType<JsonObject>() : [];
  public static string[] Strings(this JsonNode? obj, string field) =>
      obj?[field] is JsonArray array ? array.Select(v => v?.ToString().Trim() ?? "").Where(s => s.Length > 0).ToArray() : [];
  public static JsonArray ArrayOf(IEnumerable<string> values) => new(values.Select(s => (JsonNode?)JsonValue.Create(s)).ToArray());
}

public sealed record Paper(long Id, string Title, string Authors, string Abstract, string Discipline, string Year, string SiteId)
{
  public static Paper From(JsonObject obj) => new(obj.Id(), obj.Text("title"), string.Join("、", obj.Strings("authors")),
      obj.Text("abstract"), obj.Text("discipline"), obj.Text("year"), obj.Text("site_id"));
  public string Byline => string.Join(" · ", new[] { Authors, Discipline, Year }.Where(s => s.Length > 0));
  public override string ToString() => Title;
}

public sealed record CatalogPage(IReadOnlyList<Paper> Papers, int Page, int Pages, long Total);
public sealed record Choice(string Key, string Label)
{
  public override string ToString() => Label;
}
public sealed record DeskItem(long Id, string Title, string Status)
{
  public override string ToString() => Title;
}
public sealed record FilePolicy(long MaxBytes, string[] Extensions)
{
  public static FilePolicy From(JsonNode node) => new(node.Id("upload_max_bytes"), node.Strings("upload_extensions"));
  public void Check(FileInfo file)
  {
    if (!file.Exists || file.Length == 0) throw new InvalidDataException("请选择一个有内容的文件。");
    if (file.Length > MaxBytes) throw new InvalidDataException($"文件超过官网上限 {MaxBytes / 1048576} MiB。");
    if (!Extensions.Any(ext => file.Name.EndsWith("." + ext.TrimStart('.'), StringComparison.OrdinalIgnoreCase)))
      throw new InvalidDataException("支持的文件格式为 " + string.Join("、", Extensions));
  }
}
