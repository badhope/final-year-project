using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;
using Rubbish.Client;
using Windows.System;

namespace Rubbish.Desktop;

public sealed partial class MainWindow : Window
{
  internal JournalClient Api { get; }
  private readonly Dictionary<string, DeskPage> pages = new();
  private string resume = "library";
  private bool closingAfterSave;
  private bool closingDialog;
  internal MainWindow(JournalClient api)
  {
    Api = api;
    InitializeComponent();
    AppWindow.SetIcon(Path.Combine(AppContext.BaseDirectory, "Assets", "Rubbish.ico"));
    SizeToDesktop(this, 1240, 850);
    var find = new KeyboardAccelerator { Key = VirtualKey.K, Modifiers = VirtualKeyModifiers.Control };
    find.Invoked += (_, e) => { Nav.SelectedItem = LibraryItem; (Host.Content as LibraryPage)?.FocusSearch(); e.Handled = true; };
    Root.KeyboardAccelerators.Add(find);
    var open = new KeyboardAccelerator { Key = VirtualKey.Enter, Modifiers = VirtualKeyModifiers.Control };
    open.Invoked += (_, e) => { if (Host.Content is LibraryPage library) { library.OpenSelected(); e.Handled = true; } };
    Root.KeyboardAccelerators.Add(open);
    Api.AccountChanged += () => DispatcherQueue.TryEnqueue(() =>
    {
      DismissNotice();
      foreach (var doc in documents.ToArray()) doc.Close();
      foreach (var page in pages.Values) page.Dispose();
      pages.Clear();
      var to = Api.Account == null ? "account" : resume;
      Navigate(to);
      Show(to);
    });
    Closed += (_, _) => { foreach (var page in pages.Values) page.Dispose(); foreach (var doc in documents.ToArray()) doc.Close(); };
    AppWindow.Closing += async (_, e) =>
    {
      if (closingAfterSave || !pages.TryGetValue("review", out var view) || view is not ReviewPage { HasPending: true } review) return;
      e.Cancel = true;
      if (closingDialog) return;
      closingDialog = true;
      try
      {
        try { await review.Flush(); }
        catch (Exception ex)
        {
          if (!await Confirm("评审草稿尚未保存", Ui.Error(ex) + " 关闭窗口会丢失尚未同步的编辑。", "放弃编辑并关闭")) return;
        }
        closingAfterSave = true; Close();
      }
      finally { closingDialog = false; }
    };
    Root.Loaded += Start;
  }

  private async void Start(object sender, RoutedEventArgs e)
  {
    Root.Loaded -= Start;
    try { await Api.InitializeAsync(); }
    catch (Exception ex) { Notify(ex.Message, true); }
    Nav.SelectedItem = LibraryItem;
    Show("library");
  }
  private void SelectPage(NavigationView sender, NavigationViewSelectionChangedEventArgs args)
  {
    if (Host != null && args.SelectedItem is NavigationViewItem item && item.Tag is string tag) Show(tag);
  }
  internal void Navigate(string tag)
  {
    Nav.SelectedItem = Nav.MenuItems.Concat(Nav.FooterMenuItems).OfType<NavigationViewItem>().First(i => Equals(i.Tag, tag));
  }
  private void Show(string tag)
  {
    if (tag is not ("account" or "library") && Api.Account == null)
    {
      resume = tag; Navigate("account"); return;
    }
    if (!pages.TryGetValue(tag, out var page))
    {
      page = tag switch
      {
        "library" => new LibraryPage(this),
        "shelf" => new ShelfPage(this),
        "author" => new AuthorPage(this),
        "review" => new ReviewPage(this),
        _ => new AccountPage(this)
      };
      pages[tag] = page;
    }
    Host.Content = page;
  }

  internal async Task<bool> Confirm(string title, string message, string yes = "确认")
  {
    var dialog = new ContentDialog
    {
      XamlRoot = Root.XamlRoot,
      Title = title,
      Content = Ui.Text(message),
      PrimaryButtonText = yes,
      CloseButtonText = "返回",
      DefaultButton = ContentDialogButton.Close
    };
    return await dialog.ShowAsync() == ContentDialogResult.Primary;
  }
  internal Task SavePendingReview() => pages.TryGetValue("review", out var view) && view is ReviewPage review
      ? review.Flush() : Task.CompletedTask;

  internal void DismissNotice() => Notice.IsOpen = false;

  internal void Notify(string message, bool error = false)
  {
    Notice.Title = error ? "请求未完成" : "";
    Notice.Message = message;
    Notice.Severity = error ? InfoBarSeverity.Warning : InfoBarSeverity.Informational;
    Notice.IsOpen = true;
  }
}
