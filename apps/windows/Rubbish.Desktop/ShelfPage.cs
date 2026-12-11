using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Rubbish.Client;
using System.Text.Json.Nodes;

namespace Rubbish.Desktop;

public sealed partial class MainWindow
{
  internal async Task AddToList(long resourceId, CancellationToken ct)
  {
    if (Api.Account == null) { Notify("请登录后将论文加入云书单。"); Navigate("account"); return; }
    long owner = Api.Account.UserId;
    var list = new ComboBox { Header = "选择云书单", MinWidth = 240 };
    for (int page = 1; ; page++)
    {
      var data = await Api.Get($"reading-lists?page={page}&page_size=50", ct, owner);
      foreach (var row in data.Rows("data")) list.Items.Add(new Choice(row.Id().ToString(), row.Text("name")));
      if (page >= data["meta"].Id("total_pages")) break;
    }
    if (list.Items.Count == 0) { Navigate("shelf"); Notify("请先创建一个云书单。"); return; }
    list.SelectedIndex = 0;
    var dialog = new ContentDialog { XamlRoot = Root.XamlRoot, Title = "加入书单", Content = list, PrimaryButtonText = "加入", CloseButtonText = "取消" };
    if (await dialog.ShowAsync() != ContentDialogResult.Primary) return;
    await Api.Write(HttpMethod.Post, $"reading-lists/{Ui.Key(list)}/items", owner, new JsonObject { ["resource_id"] = resourceId }, ct);
    Notify("已加入云书单。");
  }
}

internal sealed class ShelfPage : DeskPage
{
  private readonly StackPanel box = Ui.Column(10), rows = Ui.Column(6);
  private int page = 1;
  internal ShelfPage(MainWindow shell) : base(shell)
  {
    box.Children.Add(Ui.Text("云书单", 29, true));
    var buttons = Ui.Row();
    buttons.Children.Add(Action("新建书单", NewList, true));
    buttons.Children.Add(Action("刷新", Load));
    box.Children.Add(buttons); box.Children.Add(rows); Content = Ui.Scroll(box);
    _ = Run(Load);
  }
  private async Task NewList()
  {
    var field = Ui.Field("书单名称"); field.MaxLength = 100;
    var dialog = new ContentDialog { XamlRoot = XamlRoot, Title = "新建私人书单", Content = field, PrimaryButtonText = "创建", CloseButtonText = "取消" };
    if (await dialog.ShowAsync() != ContentDialogResult.Primary || string.IsNullOrWhiteSpace(field.Text)) return;
    await Api.Write(HttpMethod.Post, "reading-lists", Owner, new JsonObject { ["name"] = field.Text.Trim(), ["visibility"] = "private" }, Ct);
    page = 1; await Load();
  }
  private async Task Load()
  {
    var data = await Api.Get($"reading-lists?page={page}&page_size=25", Ct, Owner);
    rows.Children.Clear();
    foreach (var list in data.Rows("data"))
      rows.Children.Add(Action(list.Text("name") + "  ·  " + list.Id("item_count") + " 篇", () => Open(list.Id())));
    if (!data.Rows("data").Any()) rows.Children.Add(Ui.Text("还没有云书单。"));
    var buttons = Ui.Row();
    if (page > 1) buttons.Children.Add(Action("上一页", async () => { page--; await Load(); }));
    if (page < data["meta"].Id("total_pages")) buttons.Children.Add(Action("下一页", async () => { page++; await Load(); }));
    rows.Children.Add(buttons);
  }
  private async Task Open(long id)
  {
    var data = await Api.Get($"reading-lists/{id}", Ct, Owner);
    rows.Children.Clear(); rows.Children.Add(Action("返回书单", Load)); rows.Children.Add(Ui.Text(data.Text("name"), 22, true));
    foreach (var row in data.Rows("items"))
    {
      if (row["resource"] is not JsonObject resource) continue;
      var paper = Paper.From(resource);
      var item = Ui.Column(3); item.Children.Add(Ui.Text(paper.Title, 16, true));
      var actions = Ui.Row();
      actions.Children.Add(Action("阅读", async () => Shell.OpenPaper(Paper.From(await Api.Get($"catalog/{paper.Id}", Ct, Owner)))));
      if (data["is_owner"]?.GetValue<bool>() == true)
        actions.Children.Add(Action("移出书单", async () =>
        {
          if (!await Shell.Confirm("从书单移出这篇论文？", paper.Title, "移出")) return;
          await Api.Write(HttpMethod.Delete, $"reading-lists/{id}/items/{paper.Id}", Owner, ct: Ct); await Open(id);
        }));
      item.Children.Add(actions); rows.Children.Add(item);
    }
    if (!data.Rows("items").Any()) rows.Children.Add(Ui.Text("这份书单还没有作品。"));
  }
}
