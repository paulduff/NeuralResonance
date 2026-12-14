#nullable enable
using System.IO.Compression;
using System.Text;
using System.Text.Json;

// Exercise only the saved-text writer. No state is imported into a simulation.
internal static class NativeFeedbackArchiveStudy
{
    private static readonly UTF8Encoding Utf8=new(false,true);
    internal static void Run(string native,string output)
    {
        if(!Path.IsPathFullyQualified(native)||!Path.IsPathFullyQualified(output)||
            !Directory.Exists(native)||Directory.Exists(output)||File.Exists(output))
            throw new ArgumentException("Use an original native folder and a fresh absolute output path.");
        Directory.CreateDirectory(output);
        string control=Path.Combine(output,"controls");Directory.CreateDirectory(control);
        using(var archive=new NativeEvidenceTextArchive(control,new(),useBlocks:true))
        using(var saved=new StreamWriter(Path.Combine(control,"records.jsonl"),false,Utf8))
        {
            string edge=new('x',NativeEvidenceTextArchive.InlineCharacterLimit);
            // Place a surrogate pair across a possible block boundary.
            string big=new string('z',524287)+"\U0001F9E0"+new string('z',524288)+"\r\n\u03b1\0";
            foreach(string s in new[]{"",edge,edge+"!",big,big,"shift"+big})
                saved.WriteLine(JsonSerializer.Serialize(s,archive.Options));
        }
        foreach(var (name,count) in new[]{("sensory-8192",130),("sensory-16384",258)})
        {
            string input=Path.Combine(native,name,"text-evidence");
            string folder=Path.Combine(output,name);Directory.CreateDirectory(folder);
            using var archive=new NativeEvidenceTextArchive(folder,new(),useBlocks:true);
            using var records=new StreamWriter(Path.Combine(folder,"records.jsonl"),false,Utf8){AutoFlush=true};
            int total=0;
            foreach(string line in File.ReadLines(Path.Combine(input,"index.jsonl"),Utf8))
            {
                using var doc=JsonDocument.Parse(line);
                var item=doc.RootElement;string sha=item.GetProperty("sha256").GetString()!;
                if(sha.Length!=64||sha.Any(c=>!char.IsAsciiHexDigitUpper(c))||
                    item.GetProperty("path").GetString()!="text-evidence/"+sha+".utf8.gz")
                    throw new InvalidDataException("Original blob path is invalid.");
                using var file=File.OpenRead(Path.Combine(input,sha+".utf8.gz"));
                using var unzip=new GZipStream(file,CompressionMode.Decompress);
                using var stream=new StreamReader(unzip,Utf8,false,65536);
                string original=stream.ReadToEnd();
                if(original.Length!=item.GetProperty("utf16CodeUnits").GetInt32()||
                   Utf8.GetByteCount(original)!=item.GetProperty("utf8Bytes").GetInt32()||
                   NativeEvidenceTextArchive.HashText(original)!=sha)
                    throw new InvalidDataException("Saved text hash or length differs.");
                records.WriteLine(JsonSerializer.Serialize(original,archive.Options));
                total++;
                if(total==1||total%8==0||total==count)Console.WriteLine($"PACK SAVED TEXT {name} {total}/{count}");
            }
            if(total!=count)throw new InvalidDataException("Incomplete set of original archives.");
        }
    }
}
