using Microsoft.UI.Text;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Automation;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Media;
using Rubbish.Client;

namespace Rubbish.Desktop;

internal static class Ui
{
  internal static TextBlock Text(string text, double size = 14, bool strong = false) => new()
  {
    Text = text,
    FontSize = size,
    FontWeight = strong ? FontWeights.SemiBold : FontWeights.Normal,
    TextWrapping = TextWrapping.Wrap,
    IsTextSelectionEnabled = true
  };
  internal static StackPanel Column(double gap = 12) => new() { Spacing = gap };
  internal static StackPanel Row(double gap = 8) => new() { Spacing = gap, Orientation = Orientation.Horizontal };
  internal static Button Button(string label, RoutedEventHandler action, bool primary = false)
  {
    var button = new Button { Content = label, MinHeight = 36 };
    if (primary) button.Style = (Style)Application.Current.Resources["AccentButtonStyle"];
    button.Click += action;
    return button;
  }
  internal static TextBox Field(string label, bool multiline = false, double minHeight = 0) => new()
  {
    Header = label,
    AcceptsReturn = multiline,
    TextWrapping = multiline ? TextWrapping.Wrap : TextWrapping.NoWrap,
    MinHeight = minHeight,
    HorizontalAlignment = HorizontalAlignment.Stretch
  };
  internal static ComboBox Choices(string label, IEnumerable<Choice> options)
  {
    var combo = new ComboBox
    {
      Header = label,
      ItemsSource = options.ToArray(),
      SelectedIndex = 0,
      HorizontalAlignment = HorizontalAlignment.Stretch
    };
    return combo;
  }
  internal static string Key(ComboBox box) => (box.SelectedItem as Choice)?.Key ?? "";
  internal static void Select(ComboBox box, string key)
  {
    box.SelectedItem = box.Items.OfType<Choice>().FirstOrDefault(x => x.Key == key);
  }
  internal static void Name(DependencyObject control, string name) => AutomationProperties.SetName(control, name);
  internal static ScrollViewer Scroll(UIElement content) => new()
  {
    Content = content,
    HorizontalScrollBarVisibility = ScrollBarVisibility.Disabled,
    VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
    HorizontalContentAlignment = HorizontalAlignment.Stretch
  };
  internal static string State(string state) => state switch
  {
    "pending" => "待处理",
    "accepted" => "已接受",
    "completed" => "已完成",
    "declined" => "已婉拒",
    "reviewing" or "under_review" => "评审中",
    "rejected" => "已拒绝",
    "published" or "approved" => "已发布",
    "minor_revision" => "小改",
    "major_revision" => "大改",
    "rework_requested" => "待修改",
    _ => state
  };
  internal static string Error(Exception ex) => ex switch
  {
    HttpRequestException => "连接期刊服务失败，请检查网络后重试。",
    OperationCanceledException => "请求已取消。",
    _ => ex.Message
  };

  internal static string SafeName(string name)
  {
    string file = Path.GetFileName(name);
    foreach (char c in Path.GetInvalidFileNameChars()) file = file.Replace(c, '_');
    return string.IsNullOrWhiteSpace(file) ? "稿件.bin" : file;
  }
}

internal abstract class DeskPage : UserControl, IDisposable
{
  protected MainWindow Shell { get; }
  protected JournalClient Api => Shell.Api;
  protected CancellationTokenSource Lifetime { get; } = new();
  protected CancellationToken Ct => Lifetime.Token;
  protected long Owner { get; }
  private bool acting;

  protected DeskPage(MainWindow shell)
  {
    Shell = shell;
    Owner = shell.Api.Account?.UserId ?? 0;
    HorizontalContentAlignment = HorizontalAlignment.Stretch;
    VerticalContentAlignment = VerticalAlignment.Stretch;
  }

  protected async Task Run(Func<Task> work)
  {
    if (acting || Ct.IsCancellationRequested) return;
    acting = true;
    try { await work(); }
    catch (OperationCanceledException) when (Lifetime.IsCancellationRequested) { }
    catch (Exception ex) { if (!Lifetime.IsCancellationRequested) Shell.Notify(Ui.Error(ex), true); }
    finally { acting = false; }
  }

  protected Button Action(string label, Func<Task> work, bool primary = false) =>
      Ui.Button(label, async (_, _) => await Run(work), primary);
  protected void Message(string text) { if (!Lifetime.IsCancellationRequested) Shell.Notify(text); }
  public virtual void Dispose() => Lifetime.Cancel();
}
