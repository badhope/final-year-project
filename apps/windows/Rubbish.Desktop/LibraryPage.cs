using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;
using Rubbish.Client;
using Windows.System;

namespace Rubbish.Desktop;

internal sealed class LibraryPage : DeskPage
{
  private readonly TextBox search = new() { PlaceholderText = "搜题名、作者或摘要  Ctrl+K", MinWidth = 120 };
  private readonly ComboBox section = new() { ItemsSource = new Choice[] { new("", "全部作品"), new("serious", "实证研究"), new("absurd", "荒诞写作"), new("essay", "自由创作") }, SelectedIndex = 0 };
  private readonly ListView list = new() { IsItemClickEnabled = true, SelectionMode = ListViewSelectionMode.Single };
  private readonly Grid split = new(), results = new();
  private readonly StackPanel pageControls = Ui.Row(), article = Ui.Column(14);
  private readonly ScrollViewer reader;
  private readonly TextBlock count = Ui.Text("", 12);
  private readonly Button previous, next, back;
  private CancellationTokenSource? query, reading;
  private bool narrow, readingNarrow;
  private int page = 1, pages = 1;
  private Paper? selected;

  internal LibraryPage(MainWindow shell) : base(shell)
  {
    var layout = new Grid { RowSpacing = 12 };
    layout.RowDefinitions.Add(new() { Height = GridLength.Auto }); layout.RowDefinitions.Add(new() { Height = new(1, GridUnitType.Star) });
    var header = Ui.Column(10);
    header.Children.Add(Ui.Text("文库", 29, true));
    var bar = new Grid { ColumnSpacing = 8 };
    bar.ColumnDefinitions.Add(new() { Width = new(1, GridUnitType.Star) }); bar.ColumnDefinitions.Add(new() { Width = GridLength.Auto });
    Ui.Name(search, "检索文库"); Ui.Name(section, "作品类型");
    bar.Children.Add(search); Grid.SetColumn(section, 1); bar.Children.Add(section); header.Children.Add(bar);
    layout.Children.Add(header);
    split.ColumnDefinitions.Add(new()); split.ColumnDefinitions.Add(new()); split.ColumnSpacing = 18;
    Grid.SetRow(split, 1); layout.Children.Add(split);
    results.RowDefinitions.Add(new() { Height = GridLength.Auto }); results.RowDefinitions.Add(new()); results.RowDefinitions.Add(new() { Height = GridLength.Auto });
    results.Children.Add(count); Grid.SetRow(list, 1); results.Children.Add(list);
    list.ItemTemplate = (DataTemplate)Application.Current.Resources["PaperRow"]; Ui.Name(list, "检索结果");
    previous = Ui.Button("上一页", (_, _) => Fetch(page - 1)); next = Ui.Button("下一页", (_, _) => Fetch(page + 1));
    pageControls.Children.Add(previous); pageControls.Children.Add(next); Grid.SetRow(pageControls, 2); results.Children.Add(pageControls);
    split.Children.Add(results);
    back = Ui.Button("返回检索结果", (_, _) => { readingNarrow = false; Fit(); list.Focus(FocusState.Keyboard); });
    reader = Ui.Scroll(article); Grid.SetColumn(reader, 1); split.Children.Add(reader);
    article.Children.Add(Ui.Text("从左侧选择一篇作品", 20, true));
    search.TextChanged += (_, _) => Fetch(1, true);
    search.KeyDown += (_, e) => { if (e.Key == VirtualKey.Down) { list.Focus(FocusState.Keyboard); e.Handled = true; } };
    section.SelectionChanged += (_, _) => Fetch(1);
    list.SelectionChanged += (_, _) => { if (list.SelectedItem is Paper paper) Show(paper); };
    list.ItemClick += (_, args) => { if (args.ClickedItem is Paper paper) { readingNarrow = true; Fit(); Show(paper); } };
    SizeChanged += (_, _) => Fit();
    Content = layout;
    Fetch(1);
  }
  internal void FocusSearch() { search.Focus(FocusState.Keyboard); search.SelectAll(); }
  internal void OpenSelected() { if (selected != null) Shell.OpenPaper(selected); }
  private void Fit()
  {
    narrow = ActualWidth > 0 && ActualWidth < 690;
    results.Visibility = narrow && readingNarrow ? Visibility.Collapsed : Visibility.Visible;
    reader.Visibility = narrow && !readingNarrow ? Visibility.Collapsed : Visibility.Visible;
    back.Visibility = narrow ? Visibility.Visible : Visibility.Collapsed;
    split.ColumnDefinitions[0].Width = narrow ? (readingNarrow ? new(0) : new(1, GridUnitType.Star)) : new(0.88, GridUnitType.Star);
    split.ColumnDefinitions[1].Width = narrow && !readingNarrow ? new(0) : new(1.32, GridUnitType.Star);
    split.ColumnSpacing = narrow ? 0 : 18;
  }
  private async void Fetch(int target, bool debounce = false)
  {
    query?.Cancel();
    using var run = CancellationTokenSource.CreateLinkedTokenSource(Ct);
    query = run;
    try
    {
      if (debounce) await Task.Delay(280, run.Token);
      previous.IsEnabled = next.IsEnabled = false;
      count.Text = "正在检索…";
      var response = await Api.Catalog(search.Text, Ui.Key(section), Math.Max(1, target), run.Token);
      run.Token.ThrowIfCancellationRequested();
      page = response.Page; pages = response.Pages;
      selected = null; reading?.Cancel(); readingNarrow = false; Fit();
      list.ItemsSource = response.Papers;
      count.Text = response.Total == 0 ? "没有符合条件的作品" : $"{response.Total} 篇作品 · 第 {page} / {pages} 页";
      if (response.Papers.Count > 0) list.SelectedIndex = 0;
      else { article.Children.Clear(); article.Children.Add(Ui.Text("试试其他关键词或作品类型。")); }
    }
    catch (OperationCanceledException) when (run.IsCancellationRequested) { }
    catch (Exception ex) { if (!run.IsCancellationRequested) { count.Text = "检索未完成"; Shell.Notify(Ui.Error(ex), true); } }
    finally
    {
      if (query == run) { query = null; previous.IsEnabled = page > 1; next.IsEnabled = page < pages; }
    }
  }
  private void Show(Paper paper)
  {
    if (selected == paper) return;
    reading?.Cancel(); selected = paper;
    article.Children.Clear(); article.Children.Add(back); back.Visibility = narrow ? Visibility.Visible : Visibility.Collapsed;
    reader.ChangeView(null, 0, null, true);
    article.Children.Add(Ui.Text(paper.SiteId, 13, true));
    article.Children.Add(Ui.Text(paper.Title, 25, true)); article.Children.Add(Ui.Text(paper.Byline, 13));
    var actions = Ui.Row();
    var bodyHost = new ContentControl { HorizontalContentAlignment = HorizontalAlignment.Stretch };
    actions.Children.Add(Ui.Button("阅读正文", async (_, _) =>
    {
      reading?.Cancel();
      using var run = CancellationTokenSource.CreateLinkedTokenSource(Ct);
      reading = run;
      try
      {
        bodyHost.Content = new ProgressRing { IsActive = true, Width = 24, Height = 24 };
        var md = await Api.ReadText($"catalog/{paper.Id}/manuscript", run.Token);
        if (!run.IsCancellationRequested) bodyHost.Content = DocumentText.Render(md);
      }
      catch (Exception ex) { if (!run.IsCancellationRequested) bodyHost.Content = Ui.Text(Ui.Error(ex)); }
      finally { if (reading == run) reading = null; }
    }, true));
    actions.Children.Add(Ui.Button("独立窗口", (_, _) => Shell.OpenPaper(paper)));
    article.Children.Add(actions);
    var extra = Ui.Row();
    extra.Children.Add(Action("保存原件", () => Shell.SaveFile($"catalog/{paper.Id}/file", Ct)));
    extra.Children.Add(Action("加入书单", () => Shell.AddToList(paper.Id, Ct)));
    article.Children.Add(extra);
    if (paper.Abstract.Length > 0) { article.Children.Add(Ui.Text("作者摘要", 16, true)); article.Children.Add(Ui.Text(DocumentText.Plain(paper.Abstract), 16)); }
    article.Children.Add(bodyHost);
  }
}
