using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Xunit;

namespace NeuralResonanceEngine.DNNE.Tests;
public sealed class NativeEvidenceTextArchiveTests
{
    private static readonly JsonSerializerOptions Json=new(JsonSerializerDefaults.Web);
    private sealed class Fixture:IDisposable
    {
        internal readonly string Root;
        internal readonly NativeEvidenceTextArchive Archive;
        private readonly bool _retained;
        internal Fixture(string name)
        {
            string? parent=Environment.GetEnvironmentVariable("NRE_NATIVE_TEXT_ARCHIVE_EVIDENCE_DIR");
            _retained=!string.IsNullOrEmpty(parent);
            Root=Path.Combine(parent??Path.GetTempPath(),_retained?name:"native-text-"+Guid.NewGuid().ToString("N"));
            if(Directory.Exists(Root))throw new IOException("Fresh control directory required.");
            Directory.CreateDirectory(Root);Archive=new(Root,Json);
        }
        internal JsonDocument Write(object value)
        {
            string text=JsonSerializer.Serialize(value,Archive.Options);
            File.WriteAllText(Path.Combine(Root,"record.json"),text,new UTF8Encoding(false,true));return JsonDocument.Parse(text);
        }
        public void Dispose(){if(!_retained)Directory.Delete(Root,true);}
    }
    [Fact] public void Small_strings_retain_the_original_wire_text()
    {
        using var f=new Fixture("small");var value=new{Text="quotes\" slash\\ newline\n null\0 Ω 🧠",Null=(string?)null,Names=new[]{"a","b"},Map=new Dictionary<string,string>{{"quoted\"key","value"}}};
        using var doc=f.Write(value);
        Assert.Equal(JsonSerializer.Serialize(value,Json),doc.RootElement.GetRawText());
        Assert.Empty(File.ReadAllLines(Path.Combine(f.Root,"text-evidence/index.jsonl")));
    }
    [Fact] public void Exact_limit_is_inline_and_next_character_is_archived()
    {
        using var f=new Fixture("threshold");string text=new('x',NativeEvidenceTextArchive.InlineCharacterLimit);
        using var doc=f.Write(new{Inline=text,Archived=text+"y"});
        Assert.Equal(text,doc.RootElement.GetProperty("inline").GetString());Verify(f.Root,doc.RootElement.GetProperty("archived"),text+"y");
    }
    [Fact] public void Repeated_nested_strings_share_one_exact_blob()
    {
        using var f=new Fixture("nested");string text=new string('z',NativeEvidenceTextArchive.InlineCharacterLimit)+"🧠\n\"\\Ω";
        string sha=NativeEvidenceTextArchive.HashText(text);
        using var doc=f.Write(new{Sha256=sha,CanonicalJson=text,Nested=new{Original=text}});
        Verify(f.Root,doc.RootElement.GetProperty("canonicalJson"),text);
        Assert.Equal(doc.RootElement.GetProperty("canonicalJson").GetRawText(),doc.RootElement.GetProperty("nested").GetProperty("original").GetRawText());
        Assert.Equal(sha,doc.RootElement.GetProperty("sha256").GetString());
        Assert.Single(File.ReadAllLines(Path.Combine(f.Root,"text-evidence/index.jsonl")));
    }
    [Fact] public void Original_failure_sized_text_is_saved_without_a_json_string_token()
    {
        using var f=new Fixture("original-size");string text=new string('x',197_008_951)+"Ω🧠\n\"\\";
        using var doc=f.Write(new{CanonicalJson=text});
        Assert.True(doc.RootElement.GetRawText().Length<1024);
        Verify(f.Root,doc.RootElement.GetProperty("canonicalJson"),text);
    }
    [Fact] public void Existing_archive_is_not_reopened_or_overwritten()
    {
        using var f=new Fixture("existing");using var doc=f.Write(new{Text=new string('x',NativeEvidenceTextArchive.InlineCharacterLimit+1)});
        string index=File.ReadAllText(Path.Combine(f.Root,"text-evidence/index.jsonl"));
        Assert.Throws<IOException>(()=>new NativeEvidenceTextArchive(f.Root,Json));
        Assert.Equal(index,File.ReadAllText(Path.Combine(f.Root,"text-evidence/index.jsonl")));
    }
    [Fact] public void Invalid_unicode_is_rejected_without_a_published_record()
    {
        using var f=new Fixture("invalid");string text=new string('x',NativeEvidenceTextArchive.InlineCharacterLimit)+"\uD800";
        Assert.Throws<EncoderFallbackException>(()=>JsonSerializer.Serialize(new{Text=text},f.Archive.Options));
        Assert.Empty(File.ReadAllLines(Path.Combine(f.Root,"text-evidence/index.jsonl")));
        Assert.False(File.Exists(Path.Combine(f.Root,"record.json")));
    }
    private static void Verify(string root,JsonElement reference,string original)
    {
        Assert.Equal(1,reference.GetProperty("$nativeEvidenceText").GetInt32());
        Assert.Equal(original.Length,reference.GetProperty("utf16CodeUnits").GetInt64());
        Assert.Equal(Encoding.UTF8.GetByteCount(original),reference.GetProperty("utf8Bytes").GetInt64());
        using var file=File.OpenRead(Path.Combine(root,reference.GetProperty("path").GetString()!));using var zip=new GZipStream(file,CompressionMode.Decompress);
        Assert.Equal(NativeEvidenceTextArchive.HashText(original),Convert.ToHexString(SHA256.HashData(zip)));
        Assert.Equal(NativeEvidenceTextArchive.HashText(original),reference.GetProperty("sha256").GetString());
    }
}
