using Microsoft.UI.Text;
using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Documents;
using Microsoft.UI.Xaml.Media;
using System.Text.RegularExpressions;

namespace Rubbish.Desktop;

internal static partial class DocumentText
{
  [GeneratedRegex(@"(\*\*[^*\n]+\*\*|\x60[^\x60\n]+\x60|\[[^\]\n]+\]\(https?://[^)\s]+\))")]
  private static partial Regex InlineTokens();
  [GeneratedRegex(@"^#{1,6}\s+")]
  private static partial Regex Heading();
  internal static string Plain(string value) => Regex.Replace(value, @"\*\*([^*\n]+)\*\*", "$1");

  // Build selectable native paragraphs. Links launch only after the reader clicks them.
  internal static RichTextBlock Render(string source)
  {
    var text = new RichTextBlock { IsTextSelectionEnabled = true, TextWrapping = TextWrapping.Wrap, FontSize = 16 };
    bool code = false;
    var lines = source.Replace("\r\n", "\n").Split('\n');
    var paragraphLines = new List<string>();
    void Flush()
    {
      if (paragraphLines.Count == 0) return;
      Add(string.Join("\n", paragraphLines), 0, code);
      paragraphLines.Clear();
    }
    void Add(string value, int heading, bool mono)
    {
      var para = new Paragraph { Margin = new Thickness(0, heading > 0 ? 9 : 0, 0, 10) };
      if (heading > 0) { para.FontSize = heading == 1 ? 24 : 20; para.FontWeight = FontWeights.SemiBold; }
      if (mono) para.FontFamily = new FontFamily("Consolas");
      if (mono) para.Inlines.Add(new Run { Text = value });
      else foreach (string part in InlineTokens().Split(value))
      {
        if (part.StartsWith("**") && part.EndsWith("**") && part.Length >= 4)
          para.Inlines.Add(new Run { Text = part[2..^2], FontWeight = FontWeights.SemiBold });
        else if (part.Length > 2 && part[0] == (char)96 && part[^1] == (char)96)
          para.Inlines.Add(new Run { Text = part[1..^1], FontFamily = new FontFamily("Consolas") });
        else if (part.StartsWith('[') && part.IndexOf("](", StringComparison.Ordinal) is var end && end > 0 &&
                 Uri.TryCreate(part[(end + 2)..^1], UriKind.Absolute, out var uri) && uri.Scheme is "https" or "http")
        {
          var link = new Hyperlink { NavigateUri = uri }; link.Inlines.Add(new Run { Text = part[1..end] }); para.Inlines.Add(link);
        }
        else para.Inlines.Add(new Run { Text = part });
      }
      text.Blocks.Add(para);
    }
    foreach (var line in lines)
    {
      if (line.StartsWith(new string((char)96, 3), StringComparison.Ordinal)) { Flush(); code = !code; continue; }
      if (code) { paragraphLines.Add(line); continue; }
      if (string.IsNullOrWhiteSpace(line)) { Flush(); continue; }
      var heading = Heading().Match(line);
      if (heading.Success) { Flush(); Add(line[heading.Length..], heading.Length - 1, false); }
      else if (line.StartsWith("- ") || line.StartsWith("* ")) { Flush(); Add("• " + line[2..], 0, false); }
      else if (line.StartsWith('|')) { Flush(); Add(line, 0, true); }
      else paragraphLines.Add(line);
    }
    Flush();
    return text;
  }
}
