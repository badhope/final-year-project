using System.Text.Json;
using Rubbish.Client;
using Windows.Security.Cryptography;
using Windows.Security.Cryptography.DataProtection;

namespace Rubbish.Desktop;

internal sealed class WindowsVault(Uri api) : ISessionStore
{
  private readonly string folder = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
      "Rubbish", api == JournalClient.OfficialApi ? "Desktop" : $"Desktop-Test-{api.Port}");

  public async Task<Session?> LoadAsync()
  {
    var path = Path.Combine(folder, "session.dat");
    if (!File.Exists(path)) return null;
    var sealedData = CryptographicBuffer.CreateFromByteArray(await File.ReadAllBytesAsync(path));
    var raw = await new DataProtectionProvider().UnprotectAsync(sealedData);
    return JsonSerializer.Deserialize<Session>(CryptographicBuffer.ConvertBinaryToString(BinaryStringEncoding.Utf8, raw));
  }

  public async Task SaveAsync(Session? session)
  {
    var path = Path.Combine(folder, "session.dat");
    if (session is null) { File.Delete(path); return; }
    Directory.CreateDirectory(folder);
    var raw = CryptographicBuffer.ConvertStringToBinary(JsonSerializer.Serialize(session), BinaryStringEncoding.Utf8);
    var protectedData = await new DataProtectionProvider("LOCAL=user").ProtectAsync(raw);
    CryptographicBuffer.CopyToByteArray(protectedData, out var bytes);
    var temp = path + "." + Guid.NewGuid().ToString("N");
    try { await File.WriteAllBytesAsync(temp, bytes); File.Move(temp, path, true); }
    finally { File.Delete(temp); }
  }
}
