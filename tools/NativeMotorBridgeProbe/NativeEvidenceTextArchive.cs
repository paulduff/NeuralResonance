#nullable enable
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;

// Observation storage only. Original canonical strings, SHA identities and
// owner acknowledgements are unchanged. Large strings are exact UTF-8 blobs,
// never clipped or interpreted as replacement neuronal state.
internal sealed class NativeEvidenceTextArchive : IDisposable
{
    internal const string DirectoryName="text-evidence";
    internal const int InlineCharacterLimit=1_048_576;
    private static readonly UTF8Encoding Utf8=new(false,true);
    private readonly string _folder;
    private readonly NativeFeedbackBlockStore? _blocks;
    private readonly int _owner=Environment.CurrentManagedThreadId;
    private readonly Dictionary<string,Entry> _entries=new();
    private sealed record Entry(string Sha256,long Utf8Bytes,long Utf16CodeUnits,string Path);
    internal JsonSerializerOptions Options {get;}

    internal NativeEvidenceTextArchive(string caseDirectory,JsonSerializerOptions original,bool useBlocks=false)
    {
        if(!Path.IsPathFullyQualified(caseDirectory)||!Directory.Exists(caseDirectory))
            throw new ArgumentException("Use an existing absolute case directory.");
        _folder=Path.Combine(caseDirectory,DirectoryName);
        if(Directory.Exists(_folder)||File.Exists(_folder))throw new IOException("Do not overwrite an earlier text archive.");
        Directory.CreateDirectory(_folder);
        using(var index=new FileStream(Path.Combine(_folder,"index.jsonl"),FileMode.CreateNew)){}
        Options=new(original);Options.Converters.Insert(0,new TextConverter(this));
        if(useBlocks)_blocks=new(_folder);
    }
    public void Dispose()=>_blocks?.Dispose();
    internal static string HashText(string value)
    {
        using var hash=SHA256.Create();
        using(var target=new CryptoStream(Stream.Null,hash,CryptoStreamMode.Write,leaveOpen:true))
        {WriteUtf8(target,value);target.FlushFinalBlock();}
        return Convert.ToHexString(hash.Hash!);
    }
    private static void WriteUtf8(Stream target,string value)
    {using var writer=new StreamWriter(target,Utf8,16_384,leaveOpen:true);writer.Write(value);writer.Flush();}
    private Entry Store(string value)
    {
        if(Environment.CurrentManagedThreadId!=_owner)throw new InvalidOperationException("The evidence archive has one writer.");
        string sha=HashText(value);long bytes=Utf8.GetByteCount(value);
        if(_entries.TryGetValue(sha,out var saved))
        {
            if(saved.Utf8Bytes!=bytes||saved.Utf16CodeUnits!=value.Length)throw new InvalidDataException("Conflicting text identity.");
            return saved;
        }
        string name=_blocks is null?StoreGzip(sha,value):_blocks.Store(sha,value);
        var entry=new Entry(sha,bytes,value.Length,DirectoryName+"/"+name);
        using(var index=new StreamWriter(new FileStream(Path.Combine(_folder,"index.jsonl"),FileMode.Append,FileAccess.Write,FileShare.Read),Utf8))
            index.WriteLine(JsonSerializer.Serialize(entry,new JsonSerializerOptions(JsonSerializerDefaults.Web)));
        _entries.Add(sha,entry);return entry;
    }
    private string StoreGzip(string sha,string value)
    {
        string name=sha+".utf8.gz",path=Path.Combine(_folder,name),temporary=path+".partial";
        // A failed partial write stays as evidence; no overwrite or retry.
        using(var file=new FileStream(temporary,FileMode.CreateNew,FileAccess.Write,FileShare.Read))
        using(var zip=new GZipStream(file,CompressionLevel.Fastest))WriteUtf8(zip,value);
        File.Move(temporary,path,overwrite:false);
        return name;
    }
    private sealed class TextConverter(NativeEvidenceTextArchive archive):JsonConverter<string>
    {
        public override string? Read(ref Utf8JsonReader reader,Type type,JsonSerializerOptions options)=>
            throw new NotSupportedException("Use the independent verified archive reader; this writer does not load state.");
        public override void WriteAsPropertyName(Utf8JsonWriter writer,string value,JsonSerializerOptions options)=>writer.WritePropertyName(value);
        public override void Write(Utf8JsonWriter writer,string value,JsonSerializerOptions options)
        {
            if(value.Length<=InlineCharacterLimit){writer.WriteStringValue(value);return;}
            var entry=archive.Store(value);
            writer.WriteStartObject();writer.WriteNumber("$nativeEvidenceText",1);
            writer.WriteString("sha256",entry.Sha256);writer.WriteNumber("utf8Bytes",entry.Utf8Bytes);
            writer.WriteNumber("utf16CodeUnits",entry.Utf16CodeUnits);writer.WriteString("path",entry.Path);writer.WriteEndObject();
        }
    }
}
