"""Build one frame-accurate plan from local material. No network or publication."""
from __future__ import annotations
from pathlib import Path
from functools import lru_cache
import json
import math
import re
import subprocess

FPS = 24
PHOTOS = {'.png','.jpg','.jpeg','.bmp','.webp','.tiff','.tif'}
VIDEOS = {'.mp4','.mov','.m4v','.webm','.mkv','.avi'}
AUDIO = {'.mp3','.m4a','.wav','.aac','.flac','.ogg'}
THEME = dict(ground='#321833', gold='#d6ad67', ink='#512f3d', paper='#f9eedc')


def require(cond, why):
    if not cond:
        raise ValueError(why)


def number(x, where, lower=0.):
    require(type(x) in (float,int) and math.isfinite(x) and x>=lower, f'{where} 必须是 ≥ {lower} 的数字')
    return x


def split_lines(lines, count, where):
    require(isinstance(lines,list) and len(lines)<=count and
            all(isinstance(s,str) and s.strip() and '\n' not in s and '\r' not in s for s in lines),
            f'{where} 须用 0 至 {count} 行非空短句')
    return lines


def local(base, raw, types):
    require(isinstance(raw,str) and raw.strip() and '://' not in raw, '请指定可用的本地素材文件')
    path = (base/raw).resolve()
    require(path.is_file() and path.suffix.lower() in types, f'缺文件或格式不支持 {raw}')
    return str(path)


@lru_cache(maxsize=160)
def probe(path):
    args = ['ffprobe','-v','error','-show_entries',
            'stream=codec_type,width,height,duration:format=duration','-of','json',str(path)]
    data = json.loads(subprocess.check_output(args, timeout=45))
    tracks = data.get('streams',[])
    video = next((s for s in tracks if s['codec_type']=='video'), {})
    duration = None if Path(path).suffix.lower() in PHOTOS else (
        video.get('duration') or data.get('format',{}).get('duration'))
    return {'width':video.get('width'), 'height':video.get('height'),
            'duration':float(duration) if duration not in (None,'N/A') else None,
            'audio':any(s['codec_type']=='audio' for s in tracks)}


def inventory(folder):
    """Metadata-only inventory. No recursive copy, no guessed post dates."""
    folder = Path(folder).resolve(strict=True)
    require(folder.is_dir(), '请指定素材目录')
    out = []
    for f in sorted(folder.rglob('*')):
        if f.is_symlink() or not f.is_file() or f.suffix.lower() not in PHOTOS|VIDEOS|AUDIO:
            continue
        if not f.resolve().is_relative_to(folder):
            continue
        row = {'path':f.relative_to(folder).as_posix()}
        try:
            row.update(probe(str(f)))
        except (ValueError,subprocess.SubprocessError):
            row['error'] = '无法读取，需人工核对'
        out.append(row)
    return out


def read_plan(filename):
    path = Path(filename).resolve(strict=True)
    base = path.parent
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    require(isinstance(data,dict) and data.get('version') == 1,'需要 version 1 的 card.json')
    for key in ('recipient','sender','occasion'):
        require(isinstance(data.get(key),str) and data[key].strip(), f'请填写 {key}')
    theme = {**THEME, **data.get('theme',{})}
    require(set(theme)==set(THEME) and all(re.fullmatch('#[0-9a-fA-F]{6}',x) for x in theme.values()),
            '色板只接受 ground、gold、paper、ink 与六位十六进制颜色')
    limit = number(data.get('limit',60),'limit',1)
    sources = {}
    for item in data.get('sources',[]):
        key = item['id']
        require(isinstance(key,str) and key.strip() and key not in sources, f'来源编号缺失或重复 {key}')
        sources[key] = item
    warnings = []
    def media(raw, length, place, still=False):
        item = {'path':raw} if isinstance(raw,str) else dict(raw)
        f = local(base,item['path'], PHOTOS if still else PHOTOS|VIDEOS)
        focus = item.get('focus',[.5,.5])
        require(len(focus)==2 and all(number(v,place)<=1 for v in focus), f'{place} 焦点须在 0 到 1 之间')
        start = number(item.get('start',0),place)
        info = probe(f)
        require(info['width'] and info['height'],f'{place} 没有可用画面')
        if Path(f).suffix.lower() in VIDEOS:
            require(info['duration'] and start<info['duration'],f'{place} 起点超出视频')
            if info['duration']-start < length-.09:
                warnings.append(f'{place} 片段不足 {length:.2f} 秒，末帧将停留')
        else:
            require(not start, f'{place} 图片无需截取起点')
        return dict(path=f,focus=focus,start=start)

    def length(obj,minimum,where):
        return round(FPS * number(obj['seconds'],where,minimum))

    # Cover, note, chapter and sign-off have distinct authorship.
    def stage(k, minimum, max_lines):
        raw = data[k]
        n = length(raw,minimum,k)
        txt = split_lines(raw.get('lines',[]),max_lines,k)
        return dict(kind=k, frames=n, lines=txt,
                    plate=media(raw['media'],n/FPS,k,still=k=='cover'),
                    printed=raw.get('printed') is True)

    first = [stage('cover',1,1)]
    if data.get('letter'):
        first.append(stage('letter',1.25,3))
    last = stage('closing',2.25,3)
    if not last['printed']:
        require(last['lines'], '请填写片尾祝福，或确认 plate 已带字')
    if data.get('letter') and not first[-1]['printed']:
        require(first[-1]['lines'], '信笺还没有文字。如不需要信笺，请移除 letter')
    for block in first+[last]:
        require(not(block['printed'] and block['lines']), '已带字画面不应再填字幕')
    pages = []
    strict=data.get('quotes_only',True)
    require(type(strict) is bool, 'quotes_only 必须是布尔值')
    for i,page in enumerate(data['pages'],1):
        label = page['label']
        require(isinstance(label,str) and label.strip() and len(label)<=32, f'第 {i} 页章节名过长或为空')
        pos=f'第 {i} 页 {label}'
        n = length(page,1.5,pos)
        lines = split_lines(page.get('lines',[]),2,pos)
        txt = ''.join(lines)
        role = page.get('role','quote' if lines else 'silent')
        require(role in ('quote','sender','silent'), f'{pos} 文字归属不明')
        require((role=='silent')==(not txt), f'{pos} silent 留空，其余角色请填词')
        require(role!='sender' or not strict, f'{pos} 当前为原文模式，赠言请移至信笺或片尾')
        rec={}
        if role=='quote':
            key=page.get('source')
            require(key in sources, f'{pos} 未找到原文编号 {key}')
            rec=sources[key]
            require(rec.get('kind')=='body' and rec.get('checked') is True and
                    isinstance(rec.get('body'),str) and isinstance(rec.get('locator'),str) and rec['locator'].strip(),
                    f'{pos} 必须有已人工核对的正文与出处，标题或摘要不够')
            require(txt in rec['body'], f'{pos} 并非正文的连续原文，请核对字词、标点、空格和断句')
            require(not re.search(r'(?i)(xsec_token|access_token|signature|authorization)=',rec['locator']),
                    f'{pos} 请移除链接中的访问令牌')
        else:
            require(not page.get('source'),f'{pos} 仅原句标来源')
        reverse=page.get('reverse',False)
        require(isinstance(reverse,bool) and not (i==1 and reverse), f'{pos} 回翻只能从第二页开始')
        shots=page['media']
        require(isinstance(shots,list) and 1<=len(shots)<=2, f'{pos} 需要 1 或 2 个镜头')
        if len(txt)/(n/FPS-.52) > (14 if txt.isascii() else 8):
            warnings.append(f'{pos} 朗读偏快，建议延长或缩短原文节选')
        footer=page.get('footer',data.get('footer',''))
        require(isinstance(footer,str) and len(footer)<=14, f'{pos} 页脚请用简短文字')
        pages.append(dict(kind='page',label=label,footer=footer,lines=lines,quote=role=='quote',
                          month=page.get('month'),note=page.get('note',''),
                          role=role, locator=rec.get('locator',''),frames=n,reverse=reverse,
                          media=[media(x,n/FPS/len(shots),pos) for x in shots]))
    require(pages,'至少需要一个回忆章节')
    for flag in ('annual','require_quotes'):
        require(type(data.get(flag,False)) is bool, f'{flag} 必须是布尔值')
    if data.get('annual'):
        months = [p['month'] for p in pages]
        require(all(type(m) is int and 1<=m<=12 for m in months), '年历模式要为每页填写整数 month')
        require(months==sorted(months), '请按月份排序。镜头的回翻方向由 reverse 控制')
        missing = sorted(set(range(1,13))-set(months))
        require(not missing, f'年历模式仍缺月份 {missing}，不可把空缺当作全年完整')
    if data.get('require_quotes'):
        require(all(p['quote'] for p in pages), '已指定每一页都要原文，请补齐原句和出处')
    sections=first+pages+[last]
    count=0
    for b in sections:
        b['start']=count
        count+=b['frames']
    require(count/FPS < limit, f'含封面共 {count/FPS:.3f} 秒。需短于 {limit} 秒，请删减镜头或重新分配秒数')
    audio=None
    if data.get('music'):
        audio=local(base,data['music'],AUDIO)
        sound=probe(audio)
        require(sound['audio'] and sound['duration'] and sound['duration']>=count/FPS-.025,
                '音乐缺少音轨或短于成片，请另选合适的已授权音频')
    return dict(recipient=data['recipient'],sender=data['sender'],occasion=data['occasion'],
                theme=theme,first=first,pages=pages,last=last,total=count,audio=audio,warnings=warnings)


def index_text(plan):
    rows = ['# 私人剪辑索引','',
            f"{plan['recipient']} · {plan['occasion']} · {plan['total']/FPS:.3f} 秒",'']
    roles={'quote':'正文','sender':'赠言','silent':'留白'}
    for b in plan['first']+plan['pages']+[plan['last']]:
        m,sec=divmod(b['start']/FPS,60)
        tag = b.get('label') or {'cover':'封面','letter':'信笺','closing':'落款'}[b['kind']]
        role=roles.get(b.get('role'),'定制')
        note=''.join(b['lines'])
        if b.get('reverse'): tag+=' · 回翻'
        rows.append(f"- {m:02.0f}:{sec:05.2f}　**{tag}**　{role}　{note}")
        if b.get('locator'): rows.append('  · 出处 '+b['locator'])
        files = b['media'] if b['kind']=='page' else [b['plate']]
        rows.append('  · 镜头 '+' / '.join(Path(x['path']).name for x in files))
        if b.get('note'): rows.append('  · 画面说明 '+b['note'])
    if plan['warnings']: rows.extend(['','## 需目检',*['- '+x for x in plan['warnings']]])
    return '\n'.join(rows)+'\n'
