"""Reusable gilded folio. The public generator yields top-down RGB bytes."""
from contextlib import ExitStack
from functools import lru_cache
import math
from pathlib import Path
import os
import subprocess

import moderngl as gl
import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageFont, ImageOps

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
FONTS = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
SERIF = next((FONTS / name for name in ('NotoSerifSC-VF.ttf', 'simsun.ttc', 'simfang.ttf')
              if (FONTS / name).exists()), 'DejaVuSerif.ttf')
ROMAN = FONTS / 'GARA.TTF' if (FONTS / 'GARA.TTF').exists() else SERIF
SCRIPT = ASSETS / 'Allura-Regular.ttf'


def _face(text, role):
    if not text.isascii():
        return SERIF
    return SCRIPT if role == 'label' and any(c.isalpha() for c in text) else ROMAN


@lru_cache(64)
def _font(path, size):
    font = ImageFont.truetype(str(path), size)
    if str(path).endswith('-VF.ttf'):
        font.set_variation_by_axes([405])
    return font


def _lettering(page, scale):
    image = Image.new('RGB', (1080*scale, 1920*scale))
    d = ImageDraw.Draw(image)
    red, green, blue = (255, 0, 0), (0, 255, 0), (0, 0, 255)

    def point(x, y):
        return round(x * scale), round(y * scale)

    def line(xy, color=blue, weight=1.8):
        d.line([point(x, y) for x, y in xy], fill=color, width=round(weight*scale))

    def title(text, role, center, limit):
        if not text:
            return
        face = _face(text, role)
        size = (132 if face == SCRIPT else 80) if role == 'label' else 39
        font = _font(face, size*scale)
        l, t, r, b = font.getbbox(text, anchor='ls')
        factor = min(1., limit*scale/(r-l+1), (155 if role=='label' else 50)*scale/(b-t+1))
        font = _font(face, max(1, round(size*scale*factor)))
        l, t, r, b = font.getbbox(text, anchor='ls')
        y = 1433*scale if face == SCRIPT and factor == 1. else center*scale-(b+t)/2
        d.text((round(540*scale-(l+r)/2), round(y)), text, font=font, anchor='ls', fill=red)

    title(page.get('label', ''), 'label', 1397, 870)
    lines = page.get('lines', [])
    if lines:
        face = _face(''.join(lines), 'body')
        size = 54 if face == SERIF else 60
        pitch = 6 if face == SERIF else 0
        def measure(txt):
            return font.getlength(txt)+max(0,len(txt)-1)*pitch*scale
        while size >= 29:
            font = _font(face, size*scale)
            if max(measure(x) for x in lines) <= 866*scale:
                break
            size -= 1
            pitch = max(0, pitch-1)
        else:
            raise ValueError('Caption exceeds the page width. Select a shorter excerpt.')
        for i, txt in enumerate(lines):
            center = 1586 + (i-(len(lines)-1)/2)*81
            left = 540*scale - measure(txt)/2
            baseline = round((center+size*.36)*scale)
            x = left
            if pitch:
                for c in txt:
                    d.text((round(x),baseline), c, font=font, anchor='ls', fill=green)
                    x += font.getlength(c)+pitch*scale
            else:
                d.text((round(x),baseline), txt, font=font, anchor='ls', fill=green)
            if page.get('quote'):
                for sign in (-1, 1):
                    if i != (0 if sign < 0 else len(lines)-1):
                        continue
                    x = 540 + sign*(540-left/scale+17)
                    y = center+sign*26
                    line([(x, y-sign*15), (x, y), (x-sign*15, y)], red, 2.5)
    title(page.get('footer',''), 'footer', 1809, 238)
    for sign in (-1, 1):
        def stem(t):
            return (540+sign*(139+t*191), 1809+7*math.sin(t*3.65)-6*t)
        line([stem(u/48) for u in range(49)])
        for j in range(6):
            x, y = stem(.062+j*.144)
            v = -1 if j%2 == 0 else 1
            tip = 28+3*(j%2)
            coords = []
            for side in (1, -1):
                for k in range(13):
                    b = k/12 if side==1 else 1-k/12
                    w = math.sin(b*math.pi)*side*6.3
                    coords.append((x+sign*(tip*b+w*.62), y+v*(19*b-5*b*b-w-4*b*j/6)))
            line(coords)
            line([(x,y), (x+sign*tip*.63, y+v*(10.-2.5*j/6))], weight=1.25)
        x,y = stem(1.)
        d.polygon([point(x-5,y), point(x,y-8), point(x+5,y), point(x,y+8)], fill=blue)
    return image


def _texture(ctx, im, repeat=False):
    tex = ctx.texture(im.size, len(im.getbands()), im.tobytes())
    tex.repeat_x = tex.repeat_y = repeat
    tex.build_mipmaps()
    tex.filter = gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR
    return tex


class _Shot:
    def __init__(self, ctx, media, fps, width, height):
        self.ctx, self.fps, self.path = ctx, fps, Path(media['path'])
        self.focus = media.get('focus', (.5, .5))
        self.tex = self.proc = None
        self.frame = -1
        edge = max(width, height)
        if self.path.suffix.lower() in ('.jpg','.jpeg','.png','.webp','.tiff','.tif','.bmp'):
            with Image.open(self.path) as pic:
                pic = ImageOps.exif_transpose(pic).convert('RGB')
                pic.thumbnail((edge*2,edge*2), Image.Resampling.LANCZOS)
                self.tex = _texture(ctx, pic)
        else:
            # Decode already rotated; no sidecar files. A PPM header supplies dimensions.
            cmd = ['ffmpeg','-v','error','-nostdin','-ss',str(media.get('start',0)),
                   '-i',str(self.path),'-map','0:v:0','-an','-sn','-vf',
                   f"fps={fps},scale='min({edge},iw)':'min({edge},ih)':force_original_aspect_ratio=decrease",
                   '-pix_fmt','rgb24','-c:v','ppm','-f','image2pipe','pipe:1']
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)

    def use(self, unit, sec):
        target = max(0, round(sec*self.fps))
        while self.proc and self.frame < target:
            stream = self.proc.stdout
            magic = stream.readline()
            if not magic and self.tex:
                self.stop()
                break
            if magic.strip() != b'P6':
                raise ValueError(f'No decodable frame at the requested start in {self.path}')
            w,h = map(int, stream.readline().split())
            if stream.readline().strip() != b'255':
                raise ValueError('Unexpected PPM header')
            payload = stream.read(w*h*3)
            if len(payload) != w*h*3:
                raise ValueError(f'Incomplete frame in {self.path}')
            if self.tex is None:
                self.tex = self.ctx.texture((w,h),3)
                self.tex.repeat_x = self.tex.repeat_y = False
            self.tex.write(payload)
            self.tex.build_mipmaps()
            self.frame += 1
        self.tex.use(unit)
        w,h = self.tex.size
        ratio = .899*.5625*.438/(.90*.307)*h/w
        dx, dy = .97*min(ratio,1.), .97*min(1./ratio,1.)
        x,y = self.focus
        return (max(dx/2,min(x,1-dx/2)),max(dy/2,min(y,1-dy/2)),dx,dy)

    def stop(self):
        if self.proc:
            if self.proc.poll() is None:
                self.proc.terminate()
            self.proc.stdout.close()
            self.proc.wait()
            self.proc = None

    def close(self):
        self.stop()
        if self.tex:
            self.tex.release()


def _ease(a, b, value):
    x = max(0.,min(1.,(value-a)/(b-a)))
    return x*x*(3.-2.*x)


def frames(pages, width, height, theme, fps=24):
    """Consume in order. Call close if abandoning a render before its last frame."""
    if not pages:
        return
    with ExitStack() as stack:
        ctx = gl.create_standalone_context(require=330)
        stack.callback(ctx.release)

        def own(obj):
            stack.callback(obj.release)
            return obj

        def source(name):
            return (ASSETS / name).read_text(encoding='utf-8')

        # Grid triangles wrap onto a cylinder, with normal-dependent shade.
        deck = own(ctx.program(vertex_shader="""#version 330
        out vec2 uv;
        void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*uv-1.,0,1);}
        """,fragment_shader=source('deck.glsl')))
        sheet = own(ctx.program(vertex_shader=source('folio.vert'),fragment_shader=source('folio.glsl')))
        bg = own(ctx.vertex_array(deck, []))
        p,q = np.mgrid[0:1:37j,0:1:123j]
        grid = np.stack([q,p],-1).astype('f4')
        j = np.arange(p.size).reshape(p.shape)[:-1,:-1].reshape(-1)
        ix = np.column_stack([j,j+1,j+124,j,j+124,j+123]).astype('i4')
        plane = own(ctx.vertex_array(sheet, [(own(ctx.buffer(grid)), '2f', 'anchor')], own(ctx.buffer(ix))))
        stock = dict(ground='#321833', gold='#d6ad67', ink='#512f3d', paper='#f9eedc')
        stock.update(theme or {})
        def color(key):
            return tuple(v/255. for v in ImageColor.getrgb(stock[key])[:3])
        sheet['stockColor'] = color('paper')
        sheet['inkColor'] = color('ink')
        sheet['giltColor'] = deck['giltColor'] = color('gold')
        deck['ground'] = color('ground')
        grain = own(_texture(ctx,Image.fromarray(np.random.default_rng(113).integers(0,256,(1024,1024),dtype='uint8')),True))
        deck['grain'] = sheet['grain'] = 0
        sheet['firstPic'],sheet['secondPic'],sheet['paperType'] = 1,2,3
        target = own(ctx.simple_framebuffer((width,height),components=4))
        target.use()
        ctx.depth_func = '<='
        starts = np.cumsum([0]+[int(page['frames']) for page in pages]).tolist()
        turn = max(1, round(.34*fps))
        cache = {}
        def release(i):
            matte, shots = cache.pop(i)
            matte.release()
            for shot in shots:
                shot.close()
        def finish():
            for i in list(cache):
                release(i)
        stack.callback(finish)

        def leaf(i, n, progress, hand, shadow=0.):
            page = pages[i]
            if i not in cache:
                matte = _texture(ctx, _lettering(page, 1 if height < 1200 else 2))
                shots = []
                cache[i] = (matte, shots)
                for entry in page['media']:
                    shots.append(_Shot(ctx,entry,fps,width,height))
            matte,shots = cache[i]
            dt = (n-starts[i])/fps
            length = page['frames']/fps
            half = length*.50
            sheet['shot0'].value = shots[0].use(1,min(dt, half+.40) if len(shots)>1 else dt)
            if len(shots)>1:
                sheet['flow'] = _ease(half-.33,half+.33,dt)
                sheet['shot1'].value = shots[1].use(2,dt-half+.18)
            else:
                sheet['flow'] = 0.
                sheet['shot1'].value = shots[0].use(2,dt)
            matte.use(3)
            grain.use(0)
            sheet['span'] = dt/length
            sheet['flip'] = progress
            sheet['hand'] = hand
            sheet['reveal'] = min(1.,(dt+.16)*1.95)
            sheet['incoming'] = float(shadow>0)
            sheet['stageShadow'] = shadow
            plane.render()

        i = 0
        for n in range(starts[-1]):
            while i+1<len(pages) and n >= starts[i+1]-turn:
                i += 1
            ctx.disable(gl.DEPTH_TEST)
            target.clear(depth=1.)
            grain.use(0)
            deck['tm'] = sheet['tm'] = n/fps
            bg.render(vertices=3)
            ctx.enable(gl.DEPTH_TEST)
            if i and n < starts[i]+turn:
                u = (n-starts[i]+turn)/(2.*turn)
                t = .58*u+.42*u*u*(3.-2.*u)
                hand = -1. if pages[i].get('reverse') else 1.
                leaf(i,n,0.,hand,t)
                leaf(i-1,n,t,hand)
            else:
                leaf(i,n,0.,1.)
                if i-1 in cache:
                    release(i-1)
            raw = target.read(components=3, alignment=1)
            yield np.frombuffer(raw,np.uint8).reshape(height,width*3)[::-1].tobytes()
