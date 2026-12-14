#nullable enable
using System.Buffers.Binary;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;

// Only the evidence writer uses block boundaries. The body and the
// neuronal owners still exchange and acknowledge their original text.
internal sealed class NativeFeedbackBlockStore : IDisposable
{
    private const int MinChars=32768, MaxChars=524288;
    private readonly string _directory;
    private readonly FileStream _file;
    private readonly HashSet<string> _stored=new(StringComparer.Ordinal);
    private readonly MemoryStream _compressed=new();
    private readonly byte[] _buffer=new byte[3*MaxChars];
    private static readonly UTF8Encoding Utf8=new(false,true);
    private static readonly uint[] Gear=Table();
    internal NativeFeedbackBlockStore(string directory)
    {
        _directory=directory;
        _file=new(Path.Combine(directory,"blocks.bin"),FileMode.CreateNew,FileAccess.Write,FileShare.Read,65536);
        _file.Write("DNNEBLK1"u8);
    }

    // A rolling hash selects boundaries even if a counter in the header
    // changes the offsets of every subsequent field. Only SHA-256 identifies
    // content. The partition has no bearing on the whole-string digest.
    private static uint[] Table()
    {
        uint x=0x7612f08d;
        var values=new uint[256];
        for(int i=0;i<values.Length;i++)
        {
            x^=x<<13;x^=x>>17;x^=x<<5;
            values[i]=x;
        }
        return values;
    }

    private static int Take(ReadOnlySpan<char> text)
    {
        int limit=Math.Min(text.Length,MaxChars);
        uint hash=0;
        for(int i=MinChars;i<limit;i++)
        {
            hash=unchecked((hash<<1)+Gear[text[i]&255]);
            if((hash&0x1ffff)==0){limit=i+1;break;}
        }
        // Each slice is a complete UTF-8 sequence. Never separate a pair.
        if(limit<text.Length&&char.IsHighSurrogate(text[limit-1]))limit--;
        return limit;
    }

    internal string Store(string sha,string original)
    {
        string name=sha+".blocks",path=Path.Combine(_directory,name);
        var rest=original.AsSpan();
        Span<byte> header=stackalloc byte[40];
        using(var recipe=new FileStream(path+".partial",FileMode.CreateNew,FileAccess.Write,FileShare.None))
        {
            while(!rest.IsEmpty)
            {
                int count=Take(rest);
                int n=Utf8.GetBytes(rest[..count],_buffer);
                var data=_buffer.AsSpan(0,n);
                SHA256.HashData(data,header[..32]);
                if(_stored.Add(Convert.ToHexString(header[..32])))
                {
                    _compressed.SetLength(0);
                    using(var zip=new ZLibStream(_compressed,CompressionLevel.Optimal,leaveOpen:true))
                        zip.Write(data);
                    BinaryPrimitives.WriteInt32LittleEndian(header[32..],n);
                    BinaryPrimitives.WriteInt32LittleEndian(header[36..],checked((int)_compressed.Length));
                    _file.Write(header);
                    _file.Write(_compressed.GetBuffer(),0,(int)_compressed.Length);
                }
                recipe.Write(header[..32]);
                rest=rest[count..];
            }
            _file.Flush();
        }
        File.Move(path+".partial",path,overwrite:false);
        return name;
    }

    public void Dispose(){_file.Dispose();_compressed.Dispose();}
}
