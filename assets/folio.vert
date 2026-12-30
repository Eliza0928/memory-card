#version 330
in vec2 anchor;
uniform float tm,flip,hand;
out vec2 pin;
out float bend;
void main(){
    pin=anchor;
    float k=sin(3.14159265*flip);
    // The trailing section is straight, the turning section wraps a cylinder.
    // Arc length is conserved on the roll. A changing normal picks up the lower corner first.
    float axis=hand<0.?1.-anchor.x:anchor.x;
    vec2 s=vec2(axis,(anchor.y-.5)*1.782);
    float tilt=.121*(1.-flip)-.032*k;
    vec2 n=vec2(cos(tilt),-sin(tilt));
    float reach=1.122-1.420*flip;
    float R=.142+.057*k+.012*s.y;
    float len=max(0.,dot(s,n)-reach);
    float ang=min(3.14159265,len/R);
    float curl=R*sin(ang)-max(0.,len-3.14159265*R);
    float z=R*(1.-cos(ang));
    s+=n*(curl-len);
    s.y+=z*((s.y+.16)*.152+.013);
    s.x-=.052*z;
    vec2 xy=vec2(hand<0.?1.-s.x:s.x,s.y/1.782+.5);
    xy=(xy-.5)*vec2(.899,.9);
    xy.y+=.006*exp(-pin.x*13.)-.004*cos(pin.x*3.1415);
    float a=.013*sin(tm*1.21)+.006*sin(tm*.63);
    xy=mat2(cos(a),sin(a),-sin(a),cos(a))*(xy*vec2(.5625,1.))/vec2(.5625,1.);
    xy*=1.+.009*sin(.935*tm);
    xy+=vec2(.014,.004*cos(tm*1.31));
    bend=ang;
    gl_Position=vec4(2.*xy,.30-1.32*z-.027*k,1.);
}
