using System.Net;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json.Nodes;

namespace Rubbish.Client;

public sealed partial class JournalClient(HttpClient http, Uri apiRoot, ISessionStore store)
{
  private readonly SemaphoreSlim auth = new(1, 1);
  private volatile Session? session;
  private int generation;
  public Session? Account => session;
  public event Action? AccountChanged;
  public static readonly Uri OfficialApi = new("https://rubbish.argjiemi.cn/api/");

  public Task InitializeAsync() => Load();
  private async Task Load() => session = await store.LoadAsync();

  private Uri Address(string path)
  {
    if (path.Length == 0 || !char.IsAsciiLetter(path[0]) || path.Contains('\\') || path.Contains('#') ||
        path.Split('?')[0].Split('/').Any(s => s is "" or "." or ".."))
      throw new ArgumentException("站内地址无效。", nameof(path));
    var uri = new Uri(apiRoot, path);
    if (!apiRoot.IsBaseOf(uri)) throw new ArgumentException("站内地址无效。", nameof(path));
    return uri;
  }

  public static string Query(string value) => Uri.EscapeDataString(value);
  private static StringContent Body(JsonNode value) => new(value.ToJsonString(), Encoding.UTF8, "application/json");
  private static JsonObject Decode(string text) => string.IsNullOrWhiteSpace(text) ? new() :
      JsonNode.Parse(text) as JsonObject ?? throw new InvalidDataException("服务返回了无法识别的数据。");

  private static async Task CheckAsync(HttpResponseMessage response, CancellationToken ct)
  {
    if (response.IsSuccessStatusCode) return;
    string detail = "";
    try
    {
      var obj = JsonNode.Parse(await response.Content.ReadAsStringAsync(ct));
      var error = obj?["detail"];
      detail = error is JsonObject ? error.Text("message") : error is JsonValue ? error.ToString() : "";
      if (detail.Length == 0) detail = obj.Text("message");
    }
    catch (System.Text.Json.JsonException) { }
    string message = response.StatusCode switch
    {
      HttpStatusCode.Unauthorized => "请登录后继续。",
      HttpStatusCode.Forbidden => "当前账号或所在地区无权访问这项内容。",
      HttpStatusCode.NotFound => "该内容已移除，或当前账号无权查看。",
      HttpStatusCode.TooManyRequests => "请求较频繁，请稍后再试。",
      _ => $"请求未完成（HTTP {(int)response.StatusCode}）。"
    };
    if (detail.Length is > 0 and <= 320) message += " " + detail;
    throw new JournalException(response.StatusCode, message);
  }

  private HttpRequestMessage Request(HttpMethod method, string path, Session? account, HttpContent? content = null)
  {
    var request = new HttpRequestMessage(method, Address(path)) { Content = content };
    if (account is not null) request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", account.Access);
    return request;
  }

  private async Task<string> Exchange(HttpRequestMessage request, int seconds, CancellationToken ct)
  {
    using (request)
    using (var budget = CancellationTokenSource.CreateLinkedTokenSource(ct))
    {
      budget.CancelAfter(TimeSpan.FromSeconds(seconds));
      try
      {
        using var response = await http.SendAsync(request, budget.Token);
        await CheckAsync(response, budget.Token);
        return await response.Content.ReadAsStringAsync(budget.Token);
      }
      catch (OperationCanceledException) when (!ct.IsCancellationRequested && budget.IsCancellationRequested)
      {
        throw new TimeoutException("服务响应超时，请稍后重试。");
      }
    }
  }

  private async Task SetAccount(Session? next, bool switchUser)
  {
    if (switchUser) Interlocked.Increment(ref generation);
    session = next;
    try { await store.SaveAsync(next); }
    finally { if (switchUser) AccountChanged?.Invoke(); }
  }

  private async Task Refresh(Session prior, int epoch, CancellationToken ct)
  {
    await auth.WaitAsync(ct);
    try
    {
      EnsureOwner(epoch, prior.UserId);
      if (!ReferenceEquals(session, prior)) return;
      var req = Request(HttpMethod.Post, "auth/refresh", null, Body(new JsonObject { ["refresh_token"] = prior.Refresh }));
      try
      {
        var next = Session.Parse(Decode(await Exchange(req, 20, ct)));
        if (prior.UserId != next.UserId) throw new InvalidDataException("刷新会话时账号发生变化。");
        await SetAccount(next, false);
      }
      catch (JournalException ex) when (ex.Status is HttpStatusCode.Unauthorized or HttpStatusCode.Forbidden)
      {
        await SetAccount(null, true);
        throw;
      }
    }
    finally { auth.Release(); }
  }

  private void EnsureOwner(int epoch, long? required)
  {
    if (epoch != Volatile.Read(ref generation) || (required.HasValue && session?.UserId != required))
      throw new JournalException(HttpStatusCode.Unauthorized, "账号已切换，请重新打开此页。");
  }

  public async Task<string> ReadText(string path, CancellationToken ct = default, long? owner = null, bool profile = false)
  {
    var epoch = Volatile.Read(ref generation);
    var budgets = profile ? new[] { 20, 40, 60 } : new[] { 25, 25 };
    bool rotated = false;
    for (int i = 0; ; i++)
    {
      EnsureOwner(epoch, owner);
      var prior = session;
      try
      {
        var text = await Exchange(Request(HttpMethod.Get, path, prior), budgets[i], ct);
        EnsureOwner(epoch, owner);
        return text;
      }
      catch (JournalException ex) when (i + 1 < budgets.Length && !rotated && prior is not null && ex.Status == HttpStatusCode.Unauthorized)
      {
        rotated = true;
        await Refresh(prior, epoch, ct);
      }
      catch (TimeoutException) when (profile && i + 1 < budgets.Length) { }
      catch (JournalException ex) when (profile && i + 1 < budgets.Length &&
          ex.Status is HttpStatusCode.BadGateway or HttpStatusCode.ServiceUnavailable or HttpStatusCode.GatewayTimeout)
      { }
    }
  }

  public async Task<JsonObject> Get(string path, CancellationToken ct = default, long? owner = null) =>
      Decode(await ReadText(path, ct, owner));
  public async Task<JsonObject> Profile(CancellationToken ct = default) =>
      Decode(await ReadText("me/profile", ct, Account?.UserId, profile: true));

  public async Task<JsonObject> Write(HttpMethod method, string path, long owner, JsonNode? data = null, CancellationToken ct = default) =>
      Decode(await SendWrite(method, path, owner, data is null ? null : Body(data), 45, ct));

  private async Task<string> SendWrite(HttpMethod method, string path, long owner, HttpContent? content, int seconds, CancellationToken ct)
  {
    using (content)
    {
      var epoch = Volatile.Read(ref generation);
      EnsureOwner(epoch, owner);
      var prior = session!;
      try
      {
        var result = await Exchange(Request(method, path, prior, content), seconds, ct);
        EnsureOwner(epoch, owner);
        return result;
      }
      catch (JournalException ex) when (ex.Status == HttpStatusCode.Unauthorized)
      {
        await Refresh(prior, epoch, ct);
        throw new JournalException(HttpStatusCode.Conflict, "会话已刷新，请核对当前状态后再提交。");
      }
    }
  }

  public async Task<string?> Login(string identifier, string password, CancellationToken ct = default) =>
      await Authorize("auth/login", new() { ["username"] = identifier.Trim(), ["password"] = password }, ct);
  public Task RequestEmailLoginCode(string email, CancellationToken ct = default) =>
      Exchange(Request(HttpMethod.Post, "auth/email-code/request", null,
          Body(new JsonObject { ["email"] = email.Trim() })), 30, ct);
  public Task<string?> LoginWithEmailCode(string email, string code, CancellationToken ct = default) =>
      Authorize("auth/email-code/verify", new() { ["email"] = email.Trim(), ["code"] = code.Trim() }, ct);
  public async Task<string?> VerifyFactor(string pending, string code, CancellationToken ct = default) =>
      await Authorize("auth/login/2fa", new() { ["pending_token"] = pending, ["code"] = code.Trim() }, ct);
  private async Task<string?> Authorize(string path, JsonObject body, CancellationToken ct)
  {
    await auth.WaitAsync(ct);
    try
    {
      var result = Decode(await Exchange(Request(HttpMethod.Post, path, null, Body(body)), 30, ct));
      if (result["two_factor_required"]?.GetValue<bool>() == true)
      {
        var pending = result.Text("pending_token");
        if (string.IsNullOrWhiteSpace(pending)) throw new InvalidDataException("登录响应缺少两步验证凭据，请重新登录。");
        return pending;
      }
      await SetAccount(Session.Parse(result), true);
      return null;
    }
    finally { auth.Release(); }
  }

  public async Task Logout(CancellationToken ct = default)
  {
    await auth.WaitAsync(ct);
    try
    {
      if (session is { } current)
      {
        var req = Request(HttpMethod.Post, "auth/logout", current);
        req.Headers.Add("Cookie", "rubbish_refresh=" + current.Refresh);
        try { await Exchange(req, 12, ct); }
        finally { await SetAccount(null, true); }
      }
    }
    finally { auth.Release(); }
  }

  public async Task<CatalogPage> Catalog(string term, string category, int page, CancellationToken ct = default)
  {
    var filter = category switch
    {
      "serious" or "absurd" => "&track=paper&paper_kind=" + category,
      "essay" => "&track=essay",
      _ => ""
    };
    var obj = await Get($"catalog?page={page}&page_size=24&sort=published_at&order=desc&q={Query(term.Trim())}{filter}", ct);
    var meta = obj["meta"];
    return new(obj.Rows("data").Select(Paper.From).ToArray(), (int)meta.Id("page"), (int)meta.Id("total_pages"), meta.Id("total"));
  }
}
