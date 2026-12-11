using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Rubbish.Client;

namespace Rubbish.Desktop;

internal sealed class AccountPage : DeskPage
{
  private readonly StackPanel page = Ui.Column(15);
  internal AccountPage(MainWindow shell) : base(shell)
  {
    page.MaxWidth = 520; page.HorizontalAlignment = HorizontalAlignment.Left;
    Content = Ui.Scroll(page);
    page.Children.Add(Ui.Text("账号", 29, true));
    if (Api.Account != null)
    {
      page.Children.Add(Ui.Text(Api.Account.Username, 22, true));
      var details = Ui.Text(""); page.Children.Add(details);
      _ = Run(async () =>
      {
        var profile = await Api.Profile(Ct);
        details.Text = string.Join(" · ", new[] { profile.Text("display_name"), profile.Text("permission_role_label") }.Where(t => t.Length > 0));
      });
      page.Children.Add(Action("退出登录", async () =>
      {
        if (await Shell.Confirm("退出当前账号？", "本机将清除登录凭据并关闭已打开的稿件。", "退出登录"))
        {
          await Shell.SavePendingReview();
          await Api.Logout(Ct);
        }
      }));
      return;
    }
    page.Children.Add(Ui.Text("使用期刊账号登录", 20, true));
    var user = Ui.Field("用户名或邮箱"); user.MinWidth = 260;
    var password = new PasswordBox { Header = "密码" };
    var code = Ui.Field("两步验证码或恢复码"); code.Visibility = Visibility.Collapsed;
    string? pending = null;
    async Task Login()
    {
      if (pending == null)
      {
        if (string.IsNullOrWhiteSpace(user.Text) || password.Password.Length == 0) throw new InvalidDataException("请填写账号和密码。");
        pending = await Api.Login(user.Text, password.Password, Ct);
        if (pending != null)
        {
          password.Password = ""; user.IsEnabled = password.IsEnabled = false;
          code.Visibility = Visibility.Visible; code.Focus(FocusState.Programmatic);
        }
      }
      else { if (string.IsNullOrWhiteSpace(code.Text)) throw new InvalidDataException("请填写验证码。"); await Api.VerifyFactor(pending, code.Text, Ct); }
    }
    var submit = Action("登录", Login, true);
    async void Enter(object sender, Microsoft.UI.Xaml.Input.KeyRoutedEventArgs e)
    {
      if (e.Key != Windows.System.VirtualKey.Enter) return;
      e.Handled = true;
      await Run(Login);
    }
    password.KeyDown += Enter; code.KeyDown += Enter;
    page.Children.Add(user); page.Children.Add(password); page.Children.Add(code); page.Children.Add(submit);
    page.Children.Add(new HyperlinkButton { Content = "注册期刊账号", NavigateUri = new("https://rubbish.argjiemi.cn/register") });
  }
}
