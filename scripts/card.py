"""Private portrait film workflow. Paths are local. All outputs are new."""
from __future__ import annotations
import argparse
from contextlib import closing
from pathlib import Path
import json
import math
import os
import shutil
import subprocess
import sys

from plan import FPS, PHOTOS, inventory, read_plan, index_text, require

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'


def fresh(raw):
    path=Path(raw).resolve()
    require(not path.is_relative_to(ROOT),'客户项目与成品请放在技能目录之外')
    require(not path.exists(),f'保留已有目录，请另选新的版本路径 {path}')
    path.mkdir(parents=True,exist_ok=False)
    return path


def write_json(file, obj):
    with file.open('x',encoding='utf-8') as fp:
        json.dump(obj,fp,ensure_ascii=False,indent=2)
        fp.write('\n')


def init(args):
    folder=fresh(args.dest)
    (folder/'media').mkdir()
    shutil.copyfile(ASSETS/'brief.md',folder/'brief.md')
    config=dict(version=1,recipient=args.recipient,sender=args.sender,occasion=args.occasion,
                limit=60,footer='',quotes_only=True,music=None,
                cover=dict(media='media/cover.jpg',seconds=1.5,lines=[]),
                letter=dict(media='media/paper.jpg',seconds=3.5,lines=[]),
                sources=[],pages=[dict(label='',seconds=3,media=['media/01.jpg'],lines=[],role='silent')],
                closing=dict(media='media/finale.jpg',seconds=6,lines=[]))
    write_json(folder/'card.json',config)
    print(folder/'card.json')


def blend(t):
    return .5-.5*math.cos(math.pi*min(1.,max(0.,t)))


def backgrounds(media,count,w,h):
    """Cover-fit a still or moving vertical plate with a chosen visual focus."""
    from PIL import Image,ImageOps
    src=media['path']
    x,y=media['focus']
    if Path(src).suffix.lower() in PHOTOS:
        with Image.open(src) as im:
            still=ImageOps.fit(ImageOps.exif_transpose(im).convert('RGB'),(w,h),
                               Image.Resampling.LANCZOS,centering=(x,y))
        for _ in range(count):
            yield still
        return
    cmd=['ffmpeg','-loglevel','error','-nostdin','-ss',str(media['start']),'-i',src,'-an',
         '-map','0:v:0','-vf',f'fps={FPS},scale={w}:{h}:force_original_aspect_ratio=increase,'
         f'crop={w}:{h}:(iw-ow)*{x}:(ih-oh)*{y},tpad=stop_mode=clone:stop={count}',
         '-frames:v',str(count),'-f','rawvideo','-pix_fmt','rgb24','pipe:1']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        try:
            for i in range(count):
                data=proc.stdout.read(w*h*3)
                require(len(data)==w*h*3,'信笺或片尾素材无法完整解码')
                yield Image.frombytes('RGB',(w,h),data)
        finally:
            if proc.poll() is None:
                proc.terminate()


def type_layers(block,plan,w,h):
    """Paint type separately from the plate, at fixed baselines."""
    from PIL import Image,ImageFont,ImageDraw
    from album import SCRIPT, SERIF, ROMAN
    if block.get('printed'):
        return []
    kind=block['kind']
    lines=block['lines']
    gold=plan['theme']['gold']
    warm='#FFF4DC'
    entries=[]
    def add(text,x,y,size,face,delay=0.,fill=warm,span=.82):
        if text:
            if not text.isascii():
                face=SERIF
            entries.append((text,x,y,size,face,delay,fill,span))
    if kind=='cover':
        add(plan['recipient'],.40,.442,165,SCRIPT,0,gold,.60)
        if lines:
            add(lines[0],.40,.527,53,ROMAN,0,gold,.57)
    if kind=='letter':
        add(plan['recipient'],.50,.333,144,SCRIPT,0,gold)
        for i,line in enumerate(lines):
            add(line,.50,.483+.065*i,58,SERIF,.095+i*.08)
    if kind=='closing':
        for i,line in enumerate(lines):
            add(line,.50,.525+.065*i,63,SERIF,.10+i*.07)
        add(plan['sender'],.50,.777,123,SCRIPT,.39,gold)
    layers=[]
    for text,px,py,sz,face,delay,color,span in entries:
        size=sz*2
        while True:
            font=ImageFont.truetype(str(face),size)
            left,top,right,bottom=font.getbbox(text,anchor='ls')
            if right-left<=span*2160 and bottom-top<=(.126 if sz>100 else .060)*3840:
                break
            size-=2
            require(size>=64, f'请缩短信笺或落款文字 {text}')
        x=round(px*2160-(left+right)/2)
        y=round(py*3840-(top+bottom)/2)
        # Render only the type strip. Even the signature remains an independent cue.
        strip=Image.new('RGBA',(2160,bottom-top+24))
        draw=ImageDraw.Draw(strip)
        draw.text((x+2,14-top),text,fill=(18,14,13,170),font=font,anchor='ls',stroke_width=1)
        draw.text((x,12-top),text,fill=color,font=font,anchor='ls')
        strip=strip.resize((w,round(strip.height*w/2160)),Image.Resampling.LANCZOS)
        layers.append((strip,round((y+top-12)*h/3840),delay))
    return layers


def stage(block,plan,w,h):
    from PIL import Image
    count=block['frames']
    layers=type_layers(block,plan,w,h)
    is_cover=block['kind']=='cover'
    shade=None
    if layers and block['kind']=='closing':
        # Hold the horizon bright, lower highlights beneath the closing note.
        alpha=bytes(round(138*blend((y/h-.32)/.19)*(1-.45*blend((y/h-.8)/.2))) for y in range(h))
        shade=Image.frombytes('L',(1,h),alpha).resize((w,h))
        blue=Image.new('RGB',(w,h),(7,12,20))
    with closing(backgrounds(block['plate'],count,w,h)) as plates:
        for i,plate in enumerate(plates):
            if is_cover and i>0:
                yield raw
                continue
            canvas=Image.composite(blue,plate,shade) if shade is not None else plate.copy()
            for strip,y,delay in layers:
                opacity=1. if is_cover else blend((i/count-delay)/min(.19,.6*FPS/count))
                mask=strip.getchannel('A')
                if opacity<1:
                    mask=mask.point(lambda a:a*opacity)
                canvas.paste(strip,(0,y),mask)
            raw=canvas.tobytes()
            yield raw


def film(plan,w,h):
    """Blend into the next shot without moving the frame boundaries."""
    import album
    from PIL import Image
    segments=[(stage(b,plan,w,h),b['frames']) for b in plan['first']]
    segments.append((album.frames(plan['pages'],w,h,plan['theme'],FPS),
                     sum(p['frames'] for p in plan['pages'])))
    end=plan['last']
    segments.append((stage(end,plan,w,h),end['frames']))
    previous=None
    for idx,(seq,n) in enumerate(segments):
        with closing(seq):
            for k,frame in enumerate(seq):
                require(k<n and len(frame)==w*h*3, '帧尺寸或时长不符')
                if previous is not None and k<10:
                    pic=Image.frombytes('RGB',(w,h),frame)
                    frame=Image.blend(previous,pic,blend((k+1)/10)).tobytes()
                yield frame
                if k==n-1:
                    previous=Image.frombytes('RGB',(w,h),frame)


def render(plan,output,height):
    from PIL import Image
    import album
    import verify_card
    w,h=height*9//16,height
    total=plan['total']
    require(shutil.which('ffmpeg') and shutil.which('ffprobe'),'需安装 FFmpeg 与 ffprobe')
    # Check type fitting before opening the encoder.
    for b in plan['first']+[plan['last']]:
        type_layers(b,plan,w,h)
    for p in plan['pages']:
        album._lettering(p,1)
    dest=fresh(output)
    minimum=int((total/FPS)*5_000_000+32_000_000)
    require(shutil.disk_usage(dest).free>=minimum,'请换到空间充足的磁盘')
    (dest/'private-index.md').write_text(index_text(plan),encoding='utf-8')
    movie=dest/'card.mp4'
    cover=dest/'cover.jpg'
    cmd=['ffmpeg','-n','-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24',
         '-video_size',f'{w}x{h}','-framerate',str(FPS),'-i','pipe:0']
    seconds=total/FPS
    if plan['audio']:
        cmd+=['-i',plan['audio'],'-map','0:v:0','-map','1:a:0','-c:a','aac','-b:a','256k',
              '-ac','2','-ar','48000','-af',f'apad,atrim=duration={seconds},afade=t=out:st={seconds-.75}:d=0.75']
    else:
        cmd+=['-an']
    cmd+=['-map_metadata','-1','-vf','scale=out_color_matrix=bt709,format=yuv420p',
          '-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
          '-c:v','libx264','-preset','fast','-crf','15' if h==1920 else '18',
          '-movflags','+faststart','-t',str(seconds),str(movie)]
    written=0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc, closing(film(plan,w,h)) as frames:
        try:
            for image in frames:
                if written==0:
                    Image.frombytes('RGB',(w,h),image).save(cover,quality=98,subsampling=0)
                proc.stdin.write(image)
                written+=1
            proc.stdin.close()
            require(proc.wait()==0 and written==total,'编码未正常结束')
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
            raise
    samples=[0]
    for b in plan['first'][1:]+plan['pages']+[plan['last']]:
        sub=[.32,.72] if len(b.get('media',[]))==2 else [.60]
        samples.extend(b['start']+int(f*b['frames']) for f in sub)
    samples.append(total-1)
    if len(samples)>32:
        samples=[samples[round(i*(len(samples)-1)/31)] for i in range(32)]
    result=verify_card.verify(movie,cover,total,samples,dest/'proof.jpg',bool(plan['audio']),w,h,FPS)
    result['sheet']='proof.jpg'
    result['warnings']=plan['warnings']
    write_json(dest/'checks.json',result)
    print(movie)
    print(f"{w} × {h} | {total} frames | {seconds:.3f} s | cover MAE {result['cover_mae']}")


def main():
    parser=argparse.ArgumentParser(description='私人影像贺卡，素材留在本机')
    cmd=parser.add_subparsers(dest='command',required=True)
    new=cmd.add_parser('init')
    new.add_argument('dest')
    for key in ('recipient','sender','occasion'):
        new.add_argument('--'+key,default='')
    inv=cmd.add_parser('inventory')
    inv.add_argument('folder')
    for name in ('audit','render','demo'):
        sub=cmd.add_parser(name)
        if name!='demo':
            sub.add_argument('plan')
        if name!='audit':
            sub.add_argument('output')
            sub.add_argument('--height',type=int,choices=[960,1920],default=960 if name=='demo' else 1920)
    args=parser.parse_args()
    if args.command=='init':
        return init(args)
    if args.command=='inventory':
        print(json.dumps(inventory(args.folder),ensure_ascii=False,indent=2))
        return
    file=ASSETS/'example'/'card.json' if args.command=='demo' else Path(args.plan)
    data=read_plan(file)
    if args.command=='audit':
        print(index_text(data))
        return
    render(data,args.output,args.height)


if __name__=='__main__':
    try:
        main()
    except (ValueError, RuntimeError, KeyError, TypeError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f'未完成，请核对 {error}')
