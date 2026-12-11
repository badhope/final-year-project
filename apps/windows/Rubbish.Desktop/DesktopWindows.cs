using System.Runtime.InteropServices;
using Microsoft.UI.Windowing;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.Windows.Storage.Pickers;
using Rubbish.Client;
using Windows.Graphics;

namespace Rubbish.Desktop;

public sealed partial class MainWindow
{
  private readonly List<Window> documents = [];
  [DllImport("user32.dll")]
  private static extern uint GetDpiForWindow(IntPtr hwnd);

  internal static void SizeToDesktop(Window win, int width, int height)
  {
    var area = DisplayArea.GetFromWindowId(win.AppWindow.Id, DisplayAreaFallback.Primary).WorkArea;
    double scale = Math.Max(96, GetDpiForWindow(WinRT.Interop.WindowNative.GetWindowHandle(win))) / 96d;
    var w = (int)Math.Min(width * scale, area.Width * .96);
    var h = (int)Math.Min(height * scale, area.Height * .94);
    win.AppWindow.MoveAndResize(new RectInt32(area.X + (area.Width - w) / 2, area.Y + (area.Height - h) / 2, w, h));
  }

  internal CancellationToken NewDocument(string title, StackPanel contents)
  {
    var lifetime = new CancellationTokenSource();
    var scroll = Ui.Scroll(contents); scroll.Padding = new Thickness(24);
    var panel = new Grid { Background = (Microsoft.UI.Xaml.Media.Brush)Application.Current.Resources["ApplicationPageBackgroundThemeBrush"] };
    panel.Children.Add(scroll);
    var window = new Window { Title = title + " · Rubbish", Content = panel };
    window.AppWindow.SetIcon(Path.Combine(AppContext.BaseDirectory, "Assets", "Rubbish.ico"));
    SizeToDesktop(window, 760, 850);
    documents.Add(window);
    window.Closed += (_, _) => { lifetime.Cancel(); documents.Remove(window); };
    window.Activate();
    return lifetime.Token;
  }

  internal async void OpenPaper(Paper paper)
  {
    var box = Ui.Column(14); box.MaxWidth = 820;
    box.Children.Add(Ui.Text(paper.Title, 28, true)); box.Children.Add(Ui.Text(paper.Byline));
    if (paper.Abstract.Length > 0) { box.Children.Add(Ui.Text("摘要", 17, true)); box.Children.Add(Ui.Text(DocumentText.Plain(paper.Abstract), 16)); }
    var body = new ContentControl { HorizontalContentAlignment = HorizontalAlignment.Stretch };
    var token = NewDocument(paper.Title, box);
    box.Children.Add(Ui.Button("保存原件", async (_, _) =>
    {
      try { await SaveFile($"catalog/{paper.Id}/file", token); } catch (Exception ex) { if (!token.IsCancellationRequested) Notify(Ui.Error(ex), true); }
    }));
    box.Children.Add(Ui.Text("正文", 17, true)); box.Children.Add(body);
    body.Content = new ProgressRing { IsActive = true, Width = 24, Height = 24 };
    try
    {
      string md = await Api.ReadText($"catalog/{paper.Id}/manuscript", token);
      if (!token.IsCancellationRequested) body.Content = DocumentText.Render(md);
    }
    catch (Exception ex) { if (!token.IsCancellationRequested) body.Content = Ui.Text(Ui.Error(ex)); }
  }

  internal async Task SaveFile(string apiPath, CancellationToken ct, long? owner = null)
  {
    string temp = Path.Combine(Path.GetTempPath(), "rubbish-" + Guid.NewGuid().ToString("N") + ".part");
    try
    {
      string name;
      await using (var stream = new FileStream(temp, FileMode.CreateNew, FileAccess.Write, FileShare.None, 65536, true))
        name = Ui.SafeName(await Api.Download(apiPath, stream, ct, owner));
      var picker = new FileSavePicker(AppWindow.Id) { SuggestedFileName = Path.GetFileNameWithoutExtension(name) };
      string ext = Path.GetExtension(name);
      picker.FileTypeChoices.Add("稿件", new List<string> { ext.Length > 1 ? ext : ".bin" });
      var target = await picker.PickSaveFileAsync();
      if (target == null) return;
      ct.ThrowIfCancellationRequested();
      string intermediate = target.Path + "." + Guid.NewGuid().ToString("N") + ".part";
      try
      {
        File.Copy(temp, intermediate); ct.ThrowIfCancellationRequested(); File.Move(intermediate, target.Path, true);
      }
      finally { File.Delete(intermediate); }
      Notify("文件已保存。");
    }
    finally { File.Delete(temp); }
  }
}
