"""Decode exact DNNEBLK1 evidence. Nothing here advances a model."""
from hashlib import sha256
from pathlib import Path
import re
import struct
import zlib

import native_evidence_text_archive as legacy

HEADER=struct.Struct('<32sII')
MAGIC=b'DNNEBLK1'
MAX_BYTES=3*524288


def require(ok,message):
    if not ok:raise ValueError(message)


class Reader(legacy.Reader):
    def __init__(self,folder):
        self.folder=Path(folder)
        directory=self.folder/'text-evidence'
        self.entries={};self.seen=set();self.offsets={};self.used=set()
        self.pack=directory/'blocks.bin'
        expected={'blocks.bin','index.jsonl'}
        for line in (directory/'index.jsonl').read_text(encoding='utf-8').splitlines():
            entry=legacy.loads(line)
            self._metadata(entry)
            key=entry['sha256']
            require(key not in self.entries,'Duplicate packed identity')
            self.entries[key]=entry
            expected.add(key+'.blocks')
        require(expected=={p.name for p in directory.iterdir()},'Unexpected or missing files')
        size=self.pack.stat().st_size
        with self.pack.open('rb') as stream:
            require(stream.read(len(MAGIC))==MAGIC,'Unknown block store version')
            while stream.tell()<size:
                header=stream.read(HEADER.size)
                require(len(header)==HEADER.size,'Incomplete block header')
                digest,length,compressed=HEADER.unpack(header)
                require(digest not in self.offsets,'Duplicate packed block')
                require(0<length<=MAX_BYTES and 0<compressed<=MAX_BYTES+65536,'Invalid block lengths')
                require(stream.tell()+compressed<=size,'Truncated compressed data')
                self.offsets[digest]=(stream.tell(),length,compressed)
                stream.seek(compressed,1)

    @staticmethod
    def _metadata(entry):
        require(isinstance(entry,dict) and entry.keys()==legacy.KEYS,'Incorrect packed entry')
        key=entry['sha256']
        require(isinstance(key,str) and re.fullmatch('[0-9A-F]{64}',key),'Invalid packed SHA')
        require(entry['path']=='text-evidence/'+key+'.blocks','Invalid block list path')
        require(all(type(entry[k]) is int for k in ('utf16CodeUnits','utf8Bytes')),'Invalid length type')
        chars=entry['utf16CodeUnits']
        require(legacy.LIMIT<chars<=entry['utf8Bytes']<=3*chars,'Invalid text lengths')

    def _text(self,entry):
        self._metadata(entry)
        key=entry['sha256']
        require(self.entries.get(key)==entry,'Changed block list identity')
        order=(self.folder/entry['path']).read_bytes()
        require(len(order)>0 and len(order)%32==0,'Invalid block list')
        data=bytearray()
        with self.pack.open('rb') as stream:
            for i in range(0,len(order),32):
                block=order[i:i+32]
                require(block in self.offsets,'Unregistered packed block')
                offset,n,c=self.offsets[block]
                require(len(data)+n<=entry['utf8Bytes'],'Oversize reconstructed record')
                stream.seek(offset)
                decoder=zlib.decompressobj()
                try:part=decoder.decompress(stream.read(c),n+1)
                except zlib.error as exc:raise ValueError('Bad compressed data') from exc
                require(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail,'Incorrect compressed boundary')
                require(len(part)==n and sha256(part).digest()==block,'Block identity mismatch')
                data.extend(part)
                self.used.add(block)
        require(len(data)==entry['utf8Bytes'] and sha256(data).hexdigest().upper()==key,'Full record mismatch')
        value=data.decode('utf-8',errors='strict')
        units=len(value) if value.isascii() else len(value.encode('utf-16-le'))//2
        require(units==entry['utf16CodeUnits'],'UTF-16 length mismatch')
        self.seen.add(key)
        return value

    def verify_all(self):
        proof=super().verify_all()
        require(self.used==self.offsets.keys(),'Unreferenced data in block store')
        return dict(**proof,blocks=len(self.used),packedBytes=sum(p.stat().st_size for p in self.pack.parent.iterdir()))
