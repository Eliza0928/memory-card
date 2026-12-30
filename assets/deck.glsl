#version 330
in vec2 uv;
uniform vec3 ground,giltColor;
uniform sampler2D grain;
uniform float tm;
out vec4 color;
float rd(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(0.,max(q.x,q.y))-r;}
void main(){
    vec2 pp=uv-.5;
    vec2 tex=uv*vec2(1.35,2.4);
    float fleck=texture(grain,tex).r-.5;
    float fold=sin(3.*uv.x+9.*uv.y+.17*tm)*.34+.45*sin(17.*uv.x-7.*uv.y+cos(7.*uv.y))+.2;
    vec3 c=ground*(.81+.28*fold+.48*fleck)+vec3(.108,.056,.045)*pow(max(fold,0.),2.);
    float a=.013*sin(tm*1.21)+.006*sin(tm*.63);
    vec2 p=(pp-vec2(.014,.004*cos(tm*1.31)))/(1.+.009*sin(.935*tm));
    p=mat2(cos(a),-sin(a),sin(a),cos(a))*(p*vec2(.5625,1.));
    float velvet=rd(p+vec2(.006,.013),vec2(.268,.465),.011);
    c*=.99-.66*exp(-max(0.,velvet)/.013);
    if(velvet<0.){
        c=ground*(.57-.3*fleck+.46*exp(-abs(velvet+.002)*530.));
        float gilt=rd(p+vec2(.003,.010),vec2(.262,.453),.01);
        if(gilt<0.) {
            float striae=.8+.08*sin(gilt*2240.)+.08*sin(gilt*930.)+.045*fleck;
            c=giltColor*striae*(.76+.26*sin(10.*p.x+10.*p.y+.53*tm));
            c*=.70+.28*exp(-abs(gilt+.005)*440.);
        }
        if(p.x<-.252)c*=.27+.73*smoothstep(.252,.263,-p.x);
    }
    color=vec4(c,1.);
}
