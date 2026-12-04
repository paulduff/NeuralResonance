"""Decode exact archived strings for saved evidence; never load neuronal state."""
import gzip
import hashlib
import json
from pathlib import Path
import re

LIMIT=1_048_576
MARKER='$nativeEvidenceText'
KEYS={'sha256','utf8Bytes','utf16CodeUnits','path'}
def _unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('Duplicate JSON field: '+key)
        result[key]=value
    return result
def loads(text):return json.loads(text,object_pairs_hook=_unique)
class Reader:
    def __init__(self,folder):
        self.folder=Path(folder);self.entries={};self.seen=set()
        for line in (self.folder/'text-evidence/index.jsonl').read_text(encoding='utf-8').splitlines():
            entry=loads(line);self._metadata(entry)
            if entry['sha256'] in self.entries:raise ValueError('Duplicate blob index identity.')
            self.entries[entry['sha256']]=entry
        actual={p.name for p in (self.folder/'text-evidence').iterdir()}
        expected={'index.jsonl'}|{e['path'].split('/')[-1] for e in self.entries.values()}
        if actual!=expected:raise ValueError('Incomplete or unexpected archive files.')
    @staticmethod
    def _metadata(entry):
        if set(entry)!=KEYS:raise ValueError('Invalid archive metadata fields.')
        sha=entry['sha256']
        if not isinstance(sha,str) or not re.fullmatch('[0-9A-F]{64}',sha):raise ValueError('Invalid text hash.')
        if entry['path']!='text-evidence/'+sha+'.utf8.gz':raise ValueError('Invalid archive path.')
        for key in ('utf8Bytes','utf16CodeUnits'):
            if type(entry[key]) is not int or entry[key]<=0:raise ValueError('Invalid archive size.')
        if entry['utf16CodeUnits']<=LIMIT:raise ValueError('Small text must remain inline.')
    def _text(self,entry):
        self._metadata(entry)
        if self.entries.get(entry['sha256'])!=entry:raise ValueError('Unindexed or changed text reference.')
        with gzip.open(self.folder/entry['path'],'rb') as stream:
            data=stream.read(entry['utf8Bytes']+1)
        if len(data)!=entry['utf8Bytes'] or hashlib.sha256(data).hexdigest().upper()!=entry['sha256']:
            raise ValueError('Archived UTF-8 bytes differ from the original string.')
        text=data.decode('utf-8',errors='strict')
        if len(text)+len(re.findall('[\U00010000-\U0010ffff]',text))!=entry['utf16CodeUnits']:
            raise ValueError('Original UTF-16 length differs.')
        self.seen.add(entry['sha256']);return text
    def inflate(self,value,cache=None):
        if cache is None:cache={}
        if isinstance(value,dict):
            if MARKER in value:
                if type(value[MARKER]) is not int or value[MARKER]!=1 or set(value)!=KEYS|{MARKER}:
                    raise ValueError('Invalid text-reference envelope.')
                entry={k:v for k,v in value.items() if k!=MARKER};self._metadata(entry)
                if self.entries.get(entry['sha256'])!=entry:raise ValueError('Reference differs from index.')
                if entry['sha256'] not in cache:cache[entry['sha256']]=self._text(entry)
                return cache[entry['sha256']]
            return {k:self.inflate(v,cache) for k,v in value.items()}
        if isinstance(value,list):return [self.inflate(v,cache) for v in value]
        return value
    def read(self,path):return self.inflate(loads(Path(path).read_text(encoding='utf-8-sig')))
    def rows(self,path):
        path=Path(path)
        with (gzip.open(path,'rt',encoding='utf-8-sig') if path.suffix=='.gz' else path.open(encoding='utf-8-sig')) as stream:
            for line in stream:yield self.inflate(loads(line))
    def verify_all(self):
        for sha,entry in self.entries.items():
            if sha not in self.seen:self._text(entry)
        return dict(exactTextBlobs=len(self.entries),originalUtf8Bytes=sum(e['utf8Bytes'] for e in self.entries.values()),
            originalStringsReconstructed=True,neuronalStateLoaded=False)
