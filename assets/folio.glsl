#version 330
uniform sampler2D firstPic,secondPic,paperType,grain;
uniform vec3 stockColor,giltColor,inkColor;
uniform float tm,span,flow,reveal,stageShadow,incoming,flip,hand;
uniform vec4 shot0,shot1;
in vec2 pin;
in float bend;
out vec4 color;
float gau(float t){return exp(-t*t);}
float fine(vec2 p){return texture(grain,p/1024.).r;}
float rim(float d,float w){float aa=max(.00032,fwidth(d)*.53);return 1.-smoothstep(max(0.,w-aa),w+aa,abs(d));}
float rounded(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(0.,max(q.x,q.y))-r;}
void main(){
    vec2 p=vec2(pin.x,1.-pin.y);
    vec2 sz=vec2(.569,1.);
    float outside=rounded((p-.5)*sz,.5*sz,.009);
    if (outside>0.)discard;
    float n=fine(p*vec2(827.,1520.));
    float fiber=fine(p*395.);
    float wave=sin(p.x*5.21-p.y*1.3+tm*.95)+.25*sin(9.*p.y+tm*.5);
    float wash=.935+.029*wave+.042*(n-.5)+.028*(fiber-.5);
    vec3 stock=stockColor*(wash+.035);

    float inside=rounded((p-.5)*sz,vec2(.2659,.48),.012);
    float goldcut=max(rim(inside,.00091),rim(inside+.0034,.00033)*.85);
    float line=sin(-tm*1.22+7.3*p.x+3.*p.y);
    float shine=gau((p.x-.31*p.y-.5-.69*cos(tm*1.3))/.117);
    vec3 gold=mix(giltColor*vec3(.66,.52,.42),mix(giltColor,vec3(1.),.31),.48+.39*line+.11*n)+shine*vec3(.35,.32,.24);
    vec3 c=mix(stock,gold,goldcut);
    c=mix(c,gold*.84,rim(outside+.0017,.001));
    if(gl_FrontFacing){
        // A rolled ogee mat. The print, ruling, and lettering all deform with the leaf.
        vec2 ctr=vec2(.5,.360);
        vec2 wh=vec2(.438,.307);
        vec2 rel=(p-ctr)*sz;
        float dr=rounded(rel,wh*sz,rel.y<0.?.092:.009);
        float d2=rounded(rel,(wh+vec2(.009,.005))*sz,rel.y<0.?.098:.012);
        if(dr<.005){
            vec2 a=(p-ctr)/(2.*wh)+.5;
            float tt=clamp(span,0.,1.);
            vec2 mv=vec2(.003*sin(tm*1.1),.004*cos(tm*.93));
            // Reflected light crossing the inset print briefly takes focus.
            // A short handover avoids two faces hanging in the same place.
            float axis=flow-.50-.18*(a.y-.5)-.095*(a.x-.5)+.022*sin(a.x*4.3+tm*1.9);
            float easeFlow=smoothstep(-.145,.145,axis);
            float soft=gau(axis*6.65);
            vec2 q=a-.5;
            vec2 uv0=shot0.xy+(q*(1.008-.084*tt)+mv+vec2(.022*tt,.006*tt))*shot0.zw;
            vec2 uv1=shot1.xy+(q*(.934+.054*(1.-tt))-mv+vec2(-.016*(1.-tt),.006))*shot1.zw;
            vec3 x=texture(firstPic,uv0).rgb, y=texture(secondPic,uv1).rgb;
            vec3 film=mix(x,y,easeFlow);
            if(soft>.02) {
                vec3 defocus=mix(textureLod(firstPic,uv0,4.85).rgb,
                                 textureLod(secondPic,uv1,4.85).rgb,easeFlow);
                film=mix(film,defocus,soft*soft*.96);
            }
            float ambient=1.024-.24*dot(q,q)+.012*wave;
            film=film*vec3(1.009,.982,.973)*ambient+vec3(.011,.002,.009)+.034*(n-.5);
            film+=.077*soft*vec3(1.,.81,.64);
            film*=1.-.21*exp(-abs(dr)*208.);
            film*=1.-.075*exp(-abs(dr)*92.)*clamp(.91-.79*a.y-.35*a.x,0.,1.);
            c=mix(c,film,1.-smoothstep(-.001,.0003,dr));
        }
        float inset=rim(dr-.0017,.00064);
        c+=vec3(.066,.060,.048)*inset*(1.-.3*wave);
        c*=1.-.103*rim(d2-.00092,.00076);
        c=mix(c,gold,max(rim(dr,.00102),rim(d2,.00055)));
        vec3 type=texture(paperType,p).rgb;
        vec3 ink=inkColor*(.944+.11*fiber);
        float fade=smoothstep(.0,.67,reveal+.12-.09*p.x);
        // Gold leaf catches a travelling thread of light. A narrow bevel
        // supplies a pressed edge without making the lettering glitter.
        vec2 bite=vec2(.71/1080.,.84/1920.);
        vec3 high=texture(paperType,p-bite).rgb;
        vec3 low=texture(paperType,p+bite).rgb;
        float press=high.r-low.r;
        vec3 foil=giltColor*mix(vec3(.46,.37,.30),vec3(.84,.74,.59),.43+.27*line+.18*n+.13*shine);
        foil+=vec3(.125,.106,.072)*(press+.61*shine);
        c+=.079*max(press,0.)*fade;
        c-=.045*max(-press,0.)*fade;
        c=mix(c,foil,smoothstep(.005,.83,type.r)*fade);
        c=mix(c,ink,smoothstep(.00,.81,type.g)*fade);
        c=mix(c,mix(foil,gold,.12),smoothstep(.025,.87,type.b));
        if(p.y>.914){
            float opal=smoothstep(.015,.82,min(type.r,type.b));
            vec3 enamel=mix(inkColor,mix(inkColor,giltColor,.64),.5+.35*sin(.8*tm+33.*p.x)+shine*.15);
            c=mix(c,enamel,opal);
        }
    }else{
        c*=vec3(.993,.961,.919);
        float edge=rounded((p-vec2(.5,.36))*sz,vec2(.249,.307),.024);
        c*=1.-.037*(1.-smoothstep(-.007,.01,edge));
        // Embossed cameo on the reverse of each leaf.
        vec2 rev=(p-.5)*sz;
        float r=length(rev*vec2(1.,.82));
        float monogram=rim(r-.068,.0006)+.55*rim(r-.063,.00035);
        float theta=atan(rev.y,rev.x);
        float rose=length(rev)-(.012+.046*pow(.5+.5*cos(8.*theta),2.));
        monogram+=rim(rose,.0008)+rim(r-.007,.0007);
        c=mix(c,gold*.87,min(monogram,1.));
    }
    float shade=1.-.38*exp(-p.x*48.)-.086*exp(-p.x*9.)+.04*gau((p.x-.053)*41.);
    float curlLight=.73+.27*abs(cos(bend));
    shade*=curlLight;
    shade+=.14*gau((bend-.67)*2.46)-.11*gau((bend-2.24)*1.97);
    c+=vec3(.051,.024,.006)*gau((bend-1.43)*14.);
    if(incoming>.01){
        float e=hand<0.?1.-p.x:p.x;
        float k=sin(stageShadow*3.14159265);
        float tilt=.121*(1.-stageShadow)-.032*k;
        float fx=1.122-1.42*stageShadow+.142+.057*k+(tilt+.012)*(.5-p.y)*1.782;
        shade*=1.-.39*gau((e-fx+.025)/(.051+.069*k))*smoothstep(.04,.29,stageShadow);
        shade*=.89+.11*smoothstep(.0,.43,e-fx);
    }
    color=vec4(c*shade,1.);
}
